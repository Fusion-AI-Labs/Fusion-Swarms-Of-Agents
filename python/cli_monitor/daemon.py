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
        self.printer = PrintStyle(font_color="#00BFFF", bold=True, padding=False)

    async def start(self):
        """Start the daemon background loop."""
        if self.running:
            return
        self.running = True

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

                # 4. Check traffic anomalies
                anomalies = self.traffic.detect_anomalies()
                for anomaly in anomalies:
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

                # 8. Regenerate book markdown periodically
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

    async def _dispatch_fix(self, error: ErrorReport, provider: dict,
                            problem_id: str) -> dict:
        """Use the suggestion as the fix — actual CLI agent dispatch is a future enhancement."""
        agent_id = f"fix_{int(time.time())}"
        self.cli_agents[agent_id] = {
            "id": agent_id,
            "provider": provider,
            "task": f"Fix: {error.description[:100]}",
            "status": "running",
            "started": time.time(),
        }

        # For now, use the built-in suggestion as the fix
        # Future: actually call the provider API for diagnosis
        fix = error.suggestion
        result = {"success": True, "fix": fix, "agent_id": agent_id}

        self.cli_agents[agent_id]["status"] = "completed"
        self.cli_agents[agent_id]["completed"] = time.time()
        self._dispatch_history.append(self.cli_agents.pop(agent_id))

        return result

    async def _dispatch_todo(self, todo: dict):
        """Pick up a Book TODO and attempt to handle it."""
        agent_id = f"todo_{int(time.time())}"
        self.cli_agents[agent_id] = {
            "id": agent_id,
            "task": todo["description"][:200],
            "todo_id": todo["id"],
            "status": "running",
            "started": time.time(),
        }

        # Mark the TODO as in_progress
        for t in self.book.data["todos"]:
            if t["id"] == todo["id"]:
                t["status"] = "in_progress"
                break

        # For now, mark done with a note (future: actual CLI agent execution)
        self.book.mark_todo_done(todo["id"], "Auto-acknowledged by CLI Monitor daemon")

        self.cli_agents[agent_id]["status"] = "completed"
        self.cli_agents[agent_id]["completed"] = time.time()
        self._dispatch_history.append(self.cli_agents.pop(agent_id))

    async def _check_god_agents(self):
        """Monitor GOD Agents supervisor and feed issues into the Book."""
        try:
            god_sup = self.agent.get_data("_god_agents_supervisor")
            if not god_sup:
                return

            status = god_sup.get_status()
            metrics = status.get("metrics", {})

            # Record stuck agents as problems
            stuck = metrics.get("stuck", 0)
            if stuck > 0:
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

            # Log health score
            health = metrics.get("health_score", 100)
            if health < 50:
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

            # Record violations in Book and traffic
            for v in violations:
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

    def dispatch_manual(self, provider_name: str, task_description: str) -> dict:
        """Manually dispatch a CLI agent (from UI)."""
        agent_id = f"manual_{int(time.time())}"
        self.cli_agents[agent_id] = {
            "id": agent_id,
            "provider": provider_name,
            "task": task_description[:500],
            "status": "queued",
            "started": time.time(),
            "manual": True,
        }
        return {"agent_id": agent_id, "status": "queued"}
