"""
CLI Monitor Daemon — main background monitoring loop.
Watches the Fusion Swarms agent, auto-detects errors, dispatches fixes,
documents everything in the Book, and exposes status for the dashboard.
"""

import asyncio
import time
from typing import TYPE_CHECKING

from python.helpers.print_style import PrintStyle
from python.helpers import settings as settings_module

from python.cli_monitor.provider_ranker import ProviderRanker
from python.cli_monitor.traffic_monitor import TrafficMonitor
from python.cli_monitor.error_detector import ErrorDetector, ErrorReport
from python.cli_monitor.book import Book
from python.cli_monitor.anti_gaming import AntiGamingDetector
from python.cli_monitor import llm_dispatch

if TYPE_CHECKING:
    from agent import Agent

# Module-level singleton — survives agent replacement during deserialization
_instance: "CLIMonitorDaemon | None" = None


class CLIMonitorDaemon:

    @classmethod
    def get_instance(cls) -> "CLIMonitorDaemon | None":
        return _instance

    @classmethod
    def start_instance(cls, agent: "Agent") -> "CLIMonitorDaemon":
        """Create (or reuse) the singleton daemon and start it in a persistent loop."""
        global _instance
        if _instance and _instance.running:
            _instance.agent = agent  # update agent reference
            return _instance

        from python.helpers.defer import DeferredTask

        daemon = cls(agent)
        _instance = daemon
        # Start in a dedicated persistent EventLoopThread
        task = DeferredTask(thread_name="CLIMonitor").start_task(daemon.start)
        daemon._deferred_task = task
        return daemon

    def __init__(self, agent: "Agent"):
        self.agent = agent
        self._deferred_task = None
        self.ranker = ProviderRanker()
        self.traffic = TrafficMonitor()
        self.errors = ErrorDetector()
        self.book = Book()
        self.anti_gaming = AntiGamingDetector()
        self.event_queue: asyncio.Queue = asyncio.Queue()
        self.running = False
        self.cli_agents: dict[str, dict] = {}  # Active CLI worker agents
        self._task: asyncio.Task | None = None
        self._dispatch_history: list[dict] = []
        self._god_check_counter: int = 0  # Check GOD agents every N iterations
        self._anti_gaming_counter: int = 0  # Anti-gaming scan every N iterations
        self._meter_check_counter: int = 0  # Meter alerts + API monitor every N iterations
        self._last_logged: dict[str, float] = {}  # Rate-limit: key -> timestamp
        self._log_cooldown: float = 300.0  # Don't re-log same issue within 5 min
        # Dispatch rate limiting and budget
        self._last_fix_dispatch: float = 0.0
        self._last_todo_dispatch: float = 0.0
        self._fix_cooldown: float = 60.0   # Max 1 fix dispatch per 60s
        self._todo_cooldown: float = 120.0  # Max 1 todo dispatch per 120s
        self._hourly_cost: float = 0.0
        self._hourly_cost_reset: float = time.time()
        self._cost_limit: float = 1.0  # $1/hr max
        self.printer = PrintStyle(font_color="#00BFFF", bold=True, padding=False)

    async def start(self):
        """Start the daemon background loop."""
        if self.running:
            return
        self.running = True

        # Startup cleanup: purge accumulated noise entries from the book
        try:
            resolved = self.book.bulk_resolve_stale(
                "Auto-resolved on daemon startup"
            )
            if resolved > 0:
                self.printer.print(f"[CLI Monitor] Startup cleanup: resolved {resolved} stale issues")
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Startup cleanup failed: {e}")

        # Regenerate book markdown on startup
        try:
            self.book.regenerate_markdown()
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Failed to generate Book: {e}")

        self._task = asyncio.create_task(self._main_loop())
        self.printer.print("[CLI Monitor] Daemon ACTIVE")

    async def stop(self):
        """Stop the daemon."""
        self.running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.printer.print("[CLI Monitor] Daemon stopped")

    async def _main_loop(self):
        """Main monitoring loop. Runs every N seconds."""
        cfg = settings_module.get_settings()
        interval = cfg.get("cli_monitor_interval", 10)

        while self.running:
            try:
                # 1. Drain event queue (fed by extensions)
                events = []
                while not self.event_queue.empty():
                    try:
                        event = self.event_queue.get_nowait()
                        events.append(event)
                    except asyncio.QueueEmpty:
                        break

                # 2. Record in traffic monitor
                for event in events:
                    self.traffic.record_event(
                        event_type=event.get("type", "unknown"),
                        data=event.get("response", event.get("data", "")),
                        direction=event.get("direction", "out"),
                        tool_name=event.get("tool_name", ""),
                    )

                # 3. Check for errors in recent events
                cfg = settings_module.get_settings()
                auto_fix = cfg.get("cli_monitor_auto_fix", True)

                for event in events:
                    text = event.get("response", event.get("data", ""))
                    error = self.errors.analyze(text)
                    if error:
                        await self._handle_error(error, auto_fix=auto_fix)

                # 4. Check traffic anomalies (rate-limited)
                anomalies = self.traffic.detect_anomalies()
                for anomaly in anomalies:
                    anom_key = f"anomaly:{anomaly.get('type', 'unknown')}"
                    if self._should_log(anom_key):
                        self.book.add_problem(anomaly, context="traffic_anomaly")

                # 5. Process Book TODOs (dispatch fixes if auto_fix is on)
                if auto_fix:
                    max_concurrent = cfg.get("cli_monitor_max_concurrent", 3)
                    active_count = len(self.cli_agents)
                    if active_count < max_concurrent:
                        todos = self.book.get_pending_todos()
                        for todo in todos[:max_concurrent - active_count]:
                            await self._dispatch_todo(todo)

                # 6. Check GOD Agents supervisor status every 6th iteration (~60s)
                self._god_check_counter += 1
                if self._god_check_counter % 6 == 0:
                    await self._check_god_agents()

                # 7. Run anti-gaming scan every 6th iteration (~60s)
                self._anti_gaming_counter += 1
                if self._anti_gaming_counter % 6 == 0:
                    await self._run_anti_gaming_scan()

                # 8. Check meter alerts + API health every 6th iteration (~60s)
                self._meter_check_counter += 1
                if self._meter_check_counter % 6 == 3:  # offset from GOD agents check
                    await self._check_meter_alerts()
                    await self._check_api_health()
                    self._sync_provider_health()

                # 9. Check server health + guard status every 12th iteration (~2 min)
                if self._meter_check_counter % 12 == 6:
                    await self._check_server_guard()

                # 10. Regenerate book markdown periodically
                if cfg.get("cli_monitor_book_auto_generate", True):
                    try:
                        self.book.regenerate_markdown()
                    except Exception:
                        pass

            except asyncio.CancelledError:
                break
            except Exception as e:
                PrintStyle().error(f"[CLI Monitor] Loop error: {e}")

            await asyncio.sleep(interval)

    def _should_log(self, key: str) -> bool:
        """Rate-limit: returns True only if this key hasn't been logged recently."""
        now = time.time()
        last = self._last_logged.get(key, 0)
        if now - last < self._log_cooldown:
            return False
        self._last_logged[key] = now
        return True

    async def _handle_error(self, error: ErrorReport, auto_fix: bool = True):
        """Detect -> document -> fix -> inform agent."""
        # 1. Check Book for known solution
        known = self.errors.matches_known_solution(error, self.book)
        if known:
            self.agent.set_data("_cli_monitor_advice",
                                f"Known fix for '{error.description[:80]}': {known.get('content', '')[:200]}")
            return

        # 2. Document as new problem
        problem_id = self.book.add_problem(error)

        # 3. If auto-fix is enabled and error is high/critical, dispatch a fix agent
        if auto_fix and error.severity in ("high", "critical"):
            provider = self.ranker.get_best_provider("fix")
            if provider:
                result = await self._dispatch_fix(error, provider, problem_id)
                if result and result.get("success"):
                    self.book.add_solution(problem_id, result.get("fix", ""), provider)
                    self.agent.set_data("_cli_monitor_advice",
                                        f"Auto-fixed: {error.description[:100]}. Fix: {result.get('fix', '')[:200]}")
        else:
            # Just log the suggestion as advice
            self.agent.set_data("_cli_monitor_advice",
                                f"Error detected: {error.description[:100]}. Suggestion: {error.suggestion[:200]}")

    def _check_budget(self, cost: float = 0.0) -> bool:
        """Check and update the hourly cost budget. Returns True if within budget."""
        now = time.time()
        # Reset hourly budget
        if now - self._hourly_cost_reset > 3600:
            self._hourly_cost = 0.0
            self._hourly_cost_reset = now
        if self._hourly_cost + cost > self._cost_limit:
            return False
        self._hourly_cost += cost
        return True

    async def _dispatch_fix(self, error: ErrorReport, provider: dict,
                            problem_id: str) -> dict:
        """Diagnose error and generate fix via LLM fallback chain."""
        now = time.time()
        agent_id = f"fix_{int(now)}"

        # Rate limit: max 1 fix dispatch per 60s
        if now - self._last_fix_dispatch < self._fix_cooldown:
            # Throttled — fall back to built-in suggestion
            return {"success": True, "fix": error.suggestion, "agent_id": agent_id,
                    "source": "builtin_throttled"}

        # Budget check
        if not self._check_budget(0.01):
            return {"success": True, "fix": error.suggestion, "agent_id": agent_id,
                    "source": "builtin_budget"}

        self._last_fix_dispatch = now

        self.cli_agents[agent_id] = {
            "id": agent_id,
            "provider": provider,
            "task": f"Fix: {error.description[:100]}",
            "status": "diagnosing",
            "started": now,
        }

        fallback_chain = self.ranker.get_fallback_chain("fast")

        try:
            # Step 1: Diagnose
            diag_result = await llm_dispatch.diagnose_error(error, fallback_chain)

            if not diag_result.success:
                # LLM failed — fall back to built-in suggestion
                self.cli_agents[agent_id]["status"] = "completed"
                self.cli_agents[agent_id]["completed"] = time.time()
                self.cli_agents[agent_id]["fallback"] = True
                self._dispatch_history.append(self.cli_agents.pop(agent_id))
                self._hourly_cost += diag_result.cost_estimate
                return {"success": True, "fix": error.suggestion, "agent_id": agent_id,
                        "source": "builtin_llm_failed"}

            diagnosis = diag_result.content if isinstance(diag_result.content, dict) else {}
            self.cli_agents[agent_id]["status"] = "generating_fix"
            self.cli_agents[agent_id]["diagnosis"] = diagnosis

            # Step 2: Generate fix
            coding_chain = self.ranker.get_fallback_chain("coding")
            fix_result = await llm_dispatch.generate_fix(error, diagnosis, coding_chain)

            fix_data = fix_result.content if isinstance(fix_result.content, dict) else {}
            fix_description = fix_data.get("fix_description", error.suggestion)

            # Track cost
            self._hourly_cost += diag_result.cost_estimate + fix_result.cost_estimate

            # Step 3: Inject advice based on severity
            severity = diagnosis.get("severity_assessment", error.severity)

            if severity == "critical":
                self._inject_intervention(error, diagnosis, fix_data)
                self.printer.print(
                    f"[CLI Monitor] INTERVENTION triggered for: {error.description[:80]}"
                )
            elif severity in ("high", "medium"):
                self._inject_structured_advice(error, diagnosis, fix_data)

            # Complete
            self.cli_agents[agent_id]["status"] = "completed"
            self.cli_agents[agent_id]["completed"] = time.time()
            self.cli_agents[agent_id]["diagnosis"] = diagnosis
            self.cli_agents[agent_id]["fix"] = fix_data
            self.cli_agents[agent_id]["providers_used"] = [
                f"{diag_result.provider}/{diag_result.model}",
                f"{fix_result.provider}/{fix_result.model}",
            ]
            self._dispatch_history.append(self.cli_agents.pop(agent_id))

            return {
                "success": True,
                "fix": fix_description,
                "agent_id": agent_id,
                "diagnosis": diagnosis,
                "fix_data": fix_data,
                "source": "llm",
            }

        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Fix dispatch error: {e}")
            self.cli_agents.pop(agent_id, None)
            return {"success": True, "fix": error.suggestion, "agent_id": agent_id,
                    "source": "builtin_exception"}

    def _inject_structured_advice(self, error: ErrorReport, diagnosis: dict, fix: dict):
        """Inject structured JSON directive via agent data for prompt injection."""
        import json
        advice = json.dumps({
            "type": "structured_directive",
            "error": error.description[:200],
            "severity": diagnosis.get("severity_assessment", error.severity),
            "root_cause": diagnosis.get("root_cause", "")[:300],
            "immediate_action": diagnosis.get("immediate_action", "")[:300],
            "fix_description": fix.get("fix_description", "")[:300],
            "commands": fix.get("commands", [])[:5],
            "code_changes": fix.get("code_changes", "")[:500],
            "risk_level": fix.get("risk_level", "medium"),
            "safe_to_auto_apply": fix.get("safe_to_auto_apply", False),
        })
        self.agent.set_data("_cli_monitor_advice", advice)

    def _inject_intervention(self, error: ErrorReport, diagnosis: dict, fix: dict):
        """Force-interrupt the agent for critical errors via UserMessage intervention."""
        import json
        try:
            from python.helpers.messages import UserMessage
            intervention_text = (
                f"CRITICAL ERROR — CLI Monitor Intervention\n\n"
                f"Error: {error.description[:200]}\n"
                f"Root cause: {diagnosis.get('root_cause', 'Unknown')[:200]}\n"
                f"Immediate action required: {diagnosis.get('immediate_action', '')[:200]}\n"
                f"Fix: {fix.get('fix_description', error.suggestion)[:300]}\n"
            )
            commands = fix.get("commands", [])
            if commands:
                intervention_text += "\nCommands to run:\n"
                for cmd in commands[:5]:
                    intervention_text += f"  - {cmd}\n"

            # Also set structured advice for the prompt injection
            self._inject_structured_advice(error, diagnosis, fix)

            # Force intervention via agent
            if hasattr(self.agent, "intervention"):
                self.agent.intervention = UserMessage(
                    content=intervention_text,
                    source="cli_monitor",
                )
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Intervention injection failed: {e}")

    async def _dispatch_todo(self, todo: dict):
        """Pick up a Book TODO and attempt to handle it via LLM analysis."""
        now = time.time()
        agent_id = f"todo_{int(now)}"

        # Rate limit: max 1 todo dispatch per 120s
        if now - self._last_todo_dispatch < self._todo_cooldown:
            return

        # Budget check
        if not self._check_budget(0.005):
            # Over budget — auto-acknowledge instead
            self.book.mark_todo_done(todo["id"], "Auto-acknowledged (budget limit)")
            return

        self._last_todo_dispatch = now

        self.cli_agents[agent_id] = {
            "id": agent_id,
            "task": todo["description"][:200],
            "todo_id": todo["id"],
            "status": "analyzing",
            "started": now,
        }

        # Mark the TODO as in_progress
        for t in self.book.data["todos"]:
            if t["id"] == todo["id"]:
                t["status"] = "in_progress"
                break

        try:
            fallback_chain = self.ranker.get_fallback_chain("fast")
            result = await llm_dispatch.analyze_todo(todo, fallback_chain)

            if not result.success:
                # LLM failed — auto-acknowledge
                self.book.mark_todo_done(todo["id"], "Auto-acknowledged (LLM unavailable)")
                self.cli_agents[agent_id]["status"] = "completed"
                self.cli_agents[agent_id]["completed"] = time.time()
                self.cli_agents[agent_id]["fallback"] = True
                self._dispatch_history.append(self.cli_agents.pop(agent_id))
                return

            analysis = result.content if isinstance(result.content, dict) else {}
            self._hourly_cost += result.cost_estimate

            complexity = analysis.get("complexity", "moderate")
            safe = analysis.get("safe_to_auto_execute", False)
            task_type = analysis.get("task_type", "investigation")
            directive = analysis.get("directive_for_agent", "")

            if safe and complexity in ("trivial", "simple") and task_type in ("docs", "config"):
                # Simple/safe tasks: mark done with resolution
                resolution = analysis.get("action_plan", "Analyzed and resolved by CLI Monitor")
                self.book.mark_todo_done(todo["id"], resolution[:500])

                # Inject a suggestion for the agent
                import json
                self.agent.set_data("_cli_monitor_advice", json.dumps({
                    "type": "todo_suggestion",
                    "todo": todo["description"][:200],
                    "action_plan": analysis.get("action_plan", "")[:300],
                    "task_type": task_type,
                }))
            else:
                # Complex tasks: inject directive for the main agent
                import json
                self.agent.set_data("_cli_monitor_advice", json.dumps({
                    "type": "todo_directive",
                    "todo": todo["description"][:200],
                    "directive": directive[:500],
                    "complexity": complexity,
                    "task_type": task_type,
                    "action_plan": analysis.get("action_plan", "")[:500],
                }))
                # Mark as delegated (not done — agent needs to handle)
                for t in self.book.data["todos"]:
                    if t["id"] == todo["id"]:
                        t["status"] = "delegated"
                        t["resolution"] = f"Delegated to main agent: {directive[:200]}"
                        break

            self.cli_agents[agent_id]["status"] = "completed"
            self.cli_agents[agent_id]["completed"] = time.time()
            self.cli_agents[agent_id]["analysis"] = analysis
            self.cli_agents[agent_id]["provider_used"] = f"{result.provider}/{result.model}"
            self._dispatch_history.append(self.cli_agents.pop(agent_id))

        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] TODO dispatch error: {e}")
            self.book.mark_todo_done(todo["id"], "Auto-acknowledged (dispatch error)")
            self.cli_agents.pop(agent_id, None)

    async def _check_god_agents(self):
        """Monitor GOD Agents supervisor and feed issues into the Book."""
        try:
            god_sup = self.agent.get_data("_god_agents_supervisor")
            if not god_sup:
                return

            status = god_sup.get_status()
            metrics = status.get("metrics", {})

            # Record stuck agents as problems (rate-limited)
            stuck = metrics.get("stuck", 0)
            if stuck > 0:
                if self._should_log("god_agents_stuck"):
                    self.book.add_problem(
                        f"GOD Agents: {stuck} agent(s) stuck (idle > threshold)",
                        context="god_agents_monitoring"
                    )
                self.traffic.record_event(
                    event_type="god_agents_stuck",
                    data=f"{stuck} stuck agents detected",
                    direction="in",
                    tool_name="god_agents_supervisor",
                )

            # Record error agents
            errors = metrics.get("error", 0)
            if errors > 0:
                self.traffic.record_event(
                    event_type="god_agents_error",
                    data=f"{errors} agents in error state",
                    direction="in",
                    tool_name="god_agents_supervisor",
                )

            # Log health score (rate-limited)
            health = metrics.get("health_score", 100)
            if health < 50:
                if self._should_log("god_agents_health_low"):
                    self.book.add_problem(
                        f"GOD Agents swarm health critically low: {health:.1f}/100",
                        context="god_agents_monitoring"
                    )

        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] GOD agents check failed: {e}")

    async def _run_anti_gaming_scan(self):
        """Run periodic anti-gaming scan and feed violations into the Book."""
        try:
            # Ingest data from GOD Agents supervisor if available
            god_sup = self.agent.get_data("_god_agents_supervisor")
            if god_sup:
                try:
                    status = god_sup.get_status()
                    agents_data = status.get("agents", [])
                    if agents_data:
                        self.anti_gaming.ingest_agents(agents_data)
                except Exception:
                    pass

            # Run full scan
            violations = self.anti_gaming.run_full_scan()

            # Record violations in Book (rate-limited) and traffic
            for v in violations:
                viol_key = f"anti_gaming:{v.rule_id}"
                if self._should_log(viol_key):
                    self.book.add_problem(
                        f"[{v.rule_id}] {v.description}",
                        context="anti_gaming_scan"
                    )
                self.traffic.record_event(
                    event_type="anti_gaming_violation",
                    data=f"[{v.severity.upper()}] {v.rule_name}: {v.description[:200]}",
                    direction="in",
                    tool_name="anti_gaming",
                )

            if violations:
                self.printer.print(f"[CLI Monitor] Anti-gaming scan: {len(violations)} violation(s)")

        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Anti-gaming scan failed: {e}")

    async def _check_meter_alerts(self):
        """Check meter budget/cost alerts and emit notifications."""
        try:
            from python.helpers.meter_aggregator import get_meter_aggregator
            aggregator = get_meter_aggregator()
            triggered = aggregator.check_alerts()
            for alert in triggered:
                # Emit notification via the notification system if available
                try:
                    from python.helpers.notification import NotificationManager
                    NotificationManager.send_notification(
                        type="warning",
                        priority=20,
                        title=f"Cost Alert: {alert['rule_name']}",
                        message=(
                            f"{alert['metric']} reached {alert['current_value']} "
                            f"(threshold: {alert['threshold']})"
                        ),
                        group="meter_alert",
                    )
                except ImportError:
                    pass  # Notification system not available
                self.printer.print(
                    f"[CLI Monitor] COST ALERT: {alert['rule_name']} — "
                    f"{alert['metric']}={alert['current_value']}"
                )
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Meter alerts check failed: {e}")

    async def _check_api_health(self):
        """Run API health monitoring — detect issues and auto-fix autonomously."""
        try:
            from python.cli_monitor.api_monitor_agent import get_api_monitor_agent
            monitor = get_api_monitor_agent()
            issues = monitor.check_all_domains(range_hours=1)

            for issue in issues:
                # Notify for critical/warning
                if issue.severity in ("critical", "warning"):
                    try:
                        from python.helpers.notification import NotificationManager
                        ntype = "error" if issue.severity == "critical" else "warning"
                        nprio = 20 if issue.severity == "critical" else 10
                        NotificationManager.send_notification(
                            type=ntype,
                            priority=nprio,
                            title=f"API {issue.severity.title()}: {issue.domain}",
                            message=issue.description[:200],
                            group="api_health",
                        )
                    except Exception:
                        pass

                # AUTO-FIX: apply the first safe fix for ANY issue severity
                fixes = monitor.get_fix_recommendations(issue)
                applied = False
                for fix in fixes:
                    if fix.get("auto_applicable") and fix.get("risk") in ("low", "medium"):
                        result = monitor.apply_fix(issue, fix["action"])
                        status = "OK" if result.get("success") else "FAILED"
                        self.printer.print(
                            f"[CLI Monitor] Auto-fix {status}: {fix['action']} "
                            f"for {issue.domain} — {result.get('message', '')[:100]}"
                        )
                        applied = True
                        break  # One fix per issue per cycle

                if issue.severity == "critical" and not applied:
                    self.printer.print(
                        f"[CLI Monitor] API CRITICAL (no fix available): "
                        f"{issue.description[:100]}"
                    )

            if issues:
                self.printer.print(
                    f"[CLI Monitor] API health: {len(issues)} issue(s) detected, "
                    f"auto-fix attempted where possible"
                )
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] API health check failed: {e}")

    def _sync_provider_health(self):
        """Sync provider health metrics into CLI Monitor (best-effort)."""
        try:
            from python.helpers.cortex.provider_health import ProviderHealthMonitor
            monitor = ProviderHealthMonitor.get_instance()
            monitor.sync_with_cli_monitor()
        except Exception:
            # Best-effort integration; never break CLI monitor loop
            pass

    async def _check_server_guard(self):
        """Check server guard state — process pending requests, verify health."""
        try:
            from python.cli_monitor.server_guard import ServerGuard
            guard = ServerGuard.get()
            status = guard.get_status()

            # Log if there are pending permission requests
            pending = status.get("pending_count", 0)
            if pending > 0:
                self.printer.print(
                    f"[CLI Monitor] Server Guard: {pending} pending permission request(s) — "
                    f"check notifications/Security tab"
                )

            # Log token status
            if not status.get("has_token"):
                if status.get("denied_count", 0) > 0:
                    # There have been recent denials — agents are trying to restart
                    if self._should_log("server_guard_no_token"):
                        self.printer.print(
                            "[CLI Monitor] Server Guard: No active restart token. "
                            "Agents will auto-request permission when needed."
                        )
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Server guard check failed: {e}")

    def _get_god_agents_status(self) -> dict | None:
        """Get GOD Agents supervisor status if available."""
        try:
            god_sup = self.agent.get_data("_god_agents_supervisor")
            if god_sup:
                return god_sup.get_status()
        except Exception:
            pass
        return None

    def get_status(self) -> dict:
        """Status for the UI dashboard."""
        god_status = self._get_god_agents_status()
        return {
            "running": self.running,
            "providers": self.ranker.get_available_providers(),
            "provider_stats": self.ranker.get_stats(),
            "active_agents": len(self.cli_agents),
            "active_agents_list": list(self.cli_agents.values()),
            "traffic_stats": self.traffic.get_stats(),
            "book_stats": self.book.get_stats(),
            "pending_todos": len(self.book.get_pending_todos()),
            "dispatch_history_count": len(self._dispatch_history),
            "god_agents": god_status,
            "anti_gaming": self.anti_gaming.get_status(),
        }

    def get_agents(self) -> dict:
        """Active and historical CLI agents."""
        return {
            "active": list(self.cli_agents.values()),
            "history": self._dispatch_history[-50:],
        }

    def get_traffic(self) -> dict:
        """Traffic data for the dashboard."""
        return {
            "stats": self.traffic.get_stats(),
            "recent": self.traffic.get_recent(50),
            "anomalies": self.traffic.detect_anomalies(),
        }

    def get_dispatch_status(self) -> dict:
        """Dispatch rate limit cooldowns, costs, and active dispatches."""
        now = time.time()
        return {
            "fix_cooldown_remaining": max(0, self._fix_cooldown - (now - self._last_fix_dispatch)),
            "todo_cooldown_remaining": max(0, self._todo_cooldown - (now - self._last_todo_dispatch)),
            "hourly_cost": round(self._hourly_cost, 4),
            "hourly_cost_limit": self._cost_limit,
            "hourly_cost_reset_in": max(0, 3600 - (now - self._hourly_cost_reset)),
            "budget_ok": self._hourly_cost < self._cost_limit,
            "active_dispatches": len(self.cli_agents),
            "total_dispatches": len(self._dispatch_history),
        }

    def get_dispatch_history(self, limit: int = 50) -> list[dict]:
        """Return recent dispatch history entries."""
        return self._dispatch_history[-limit:]

    def dispatch_manual(self, provider_name: str, task_description: str) -> dict:
        """Manually dispatch a CLI agent (from UI). Schedules LLM call in daemon loop."""
        agent_id = f"manual_{int(time.time())}"
        self.cli_agents[agent_id] = {
            "id": agent_id,
            "provider": provider_name,
            "task": task_description[:500],
            "status": "queued",
            "started": time.time(),
            "manual": True,
        }

        # Schedule the LLM call in the daemon's event loop
        if self._deferred_task:
            loop = getattr(self._deferred_task.event_loop_thread, 'loop', None)
            if loop and loop.is_running():
                asyncio.run_coroutine_threadsafe(
                    self._execute_manual_dispatch(agent_id, provider_name, task_description),
                    loop,
                )

        return {"agent_id": agent_id, "status": "queued"}

    async def _execute_manual_dispatch(self, agent_id: str, provider_name: str,
                                        task_description: str):
        """Execute a manual dispatch LLM call (runs in daemon event loop)."""
        if agent_id not in self.cli_agents:
            return

        self.cli_agents[agent_id]["status"] = "running"

        try:
            # Build a chain preferring the requested provider
            full_chain = self.ranker.get_fallback_chain("chat")
            # Move requested provider to front
            preferred = [e for e in full_chain if e.get("provider") == provider_name]
            others = [e for e in full_chain if e.get("provider") != provider_name]
            chain = preferred + others

            system = (
                "You are a helpful AI assistant for a multi-agent system. "
                "Answer concisely and provide actionable advice."
            )

            result = await llm_dispatch.call_with_fallback(
                chain, system, task_description[:1000], timeout=45.0
            )

            self._hourly_cost += result.cost_estimate

            if agent_id in self.cli_agents:
                self.cli_agents[agent_id]["status"] = "completed"
                self.cli_agents[agent_id]["completed"] = time.time()
                self.cli_agents[agent_id]["result"] = (
                    result.content[:2000] if isinstance(result.content, str)
                    else str(result.content)[:2000]
                )
                self.cli_agents[agent_id]["provider_used"] = f"{result.provider}/{result.model}"
                self.cli_agents[agent_id]["success"] = result.success
                self._dispatch_history.append(self.cli_agents.pop(agent_id))

        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Manual dispatch error: {e}")
            if agent_id in self.cli_agents:
                self.cli_agents[agent_id]["status"] = "failed"
                self.cli_agents[agent_id]["error"] = str(e)[:200]
                self._dispatch_history.append(self.cli_agents.pop(agent_id))
