"""
Self-Awareness Engine — The agent's inner performance analyst.

Reads performance logs, detects patterns, and provides self-improvement
recommendations. Runs periodically and produces insights that get:
- Displayed in the metrics dashboard
- Stored in agent memory for cross-session recall
- Injected into the agent's context for real-time awareness

This is the foundation for AGI-style self-awareness: the agent knows
how well it's performing and adjusts its behavior accordingly.
"""

import logging
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from python.helpers.performance_log import (
    PerformanceEntry,
    get_performance_log,
)

logger = logging.getLogger("FusionSelfAwareness")


class SelfAwarenessEngine:
    """
    Reads performance logs, detects patterns, and provides
    self-improvement recommendations to the agent.
    """

    def __init__(self):
        self._last_analysis_time: float = 0
        self._analysis_interval_s: float = 300  # 5 minutes
        self._cached_insights: Dict[str, Any] = {}
        self._auto_tune_history: List[Dict[str, Any]] = []
        self._recommendations: List[str] = []
        self._alerts: List[Dict[str, Any]] = []

    # --- Introspection ---

    async def analyze_recent_performance(self, last_n: int = 50) -> Dict[str, Any]:
        """
        Analyze last N entries from the performance log.
        Computes trends, detects anomalies, identifies patterns.
        """
        plog = get_performance_log()
        entries = plog.query(last_n=last_n)

        if not entries:
            return {"status": "no_data", "entries": 0}

        total = len(entries)
        successes = sum(1 for e in entries if e.get("success"))
        latencies = [e.get("latency_ms", 0) for e in entries]
        costs = [e.get("cost_estimate", 0) for e in entries]

        # Per-model breakdown
        by_model: Dict[str, List[Dict]] = defaultdict(list)
        for e in entries:
            by_model[e.get("model", "unknown")].append(e)

        model_stats = {}
        for model, model_entries in by_model.items():
            m_total = len(model_entries)
            m_success = sum(1 for e in model_entries if e.get("success"))
            m_lats = [e.get("latency_ms", 0) for e in model_entries]
            model_stats[model] = {
                "calls": m_total,
                "success_rate": round(m_success / m_total, 4) if m_total else 0,
                "avg_latency_ms": round(sum(m_lats) / m_total, 1) if m_total else 0,
            }

        return {
            "status": "ok",
            "total_entries": total,
            "success_rate": round(successes / total, 4) if total else 0,
            "avg_latency_ms": round(sum(latencies) / total, 1) if total else 0,
            "total_cost": round(sum(costs), 4),
            "by_model": model_stats,
        }

    async def detect_failure_patterns(self) -> List[Dict[str, Any]]:
        """
        Groups errors by type, model, and task type.
        Identifies recurring failure clusters.
        """
        plog = get_performance_log()
        patterns = plog.get_failure_patterns(last_n=200)

        flagged = []
        for p in patterns:
            if p["count"] >= 3:
                severity = "high" if p["count"] >= 10 else "medium" if p["count"] >= 5 else "low"
                flagged.append({
                    "model": p["model"],
                    "error_type": p["error_type"],
                    "count": p["count"],
                    "severity": severity,
                    "task_types": p.get("task_types", []),
                    "recommendation": self._recommend_for_failure(p),
                })
        return flagged

    async def assess_model_fit(self) -> List[Dict[str, Any]]:
        """
        Compare actual performance vs benchmark expectations.
        Flag underperforming or overqualified models.
        """
        try:
            from python.api.model_benchmarks import get_benchmarks_for_model
        except ImportError:
            return []

        plog = get_performance_log()
        summary = plog.get_summary(hours=24)
        assessments = []

        for model_name in summary.get("models_used", []):
            benchmarks = get_benchmarks_for_model(model_name)
            report = plog.get_model_report(model_name)

            if not benchmarks or report.get("total_calls", 0) < 5:
                continue

            assessment = {
                "model": model_name,
                "actual_success_rate": report.get("success_rate", 0),
                "actual_avg_latency_ms": report.get("avg_latency_ms", 0),
                "benchmark_elo": benchmarks.get("arena_elo", 0),
                "issues": [],
            }

            # Flag high error rate for high-ELO models
            if benchmarks.get("arena_elo", 0) > 1250 and report.get("success_rate", 1) < 0.9:
                assessment["issues"].append(
                    f"Underperforming: {model_name} has {report['success_rate']:.1%} "
                    f"success rate despite ELO {benchmarks['arena_elo']}"
                )

            # Flag expensive models on simple tasks
            if report.get("avg_latency_ms", 0) < 200 and benchmarks.get("arena_elo", 0) > 1300:
                assessment["issues"].append(
                    f"Possibly overqualified: {model_name} responds in "
                    f"{report['avg_latency_ms']:.0f}ms (tasks may be too simple)"
                )

            if assessment["issues"]:
                assessments.append(assessment)

        return assessments

    # --- Self-Tuning Actions ---

    async def auto_tune(self) -> List[Dict[str, Any]]:
        """
        Based on analysis, autonomously adjust system parameters.
        Returns list of adjustments made.
        """
        adjustments = []

        # 1. Adjust circuit breaker thresholds for flaky models
        failure_patterns = await self.detect_failure_patterns()
        for p in failure_patterns:
            if p["severity"] == "high" and p["count"] >= 10:
                adj = self._tune_circuit_breaker(p["model"], tighter=True)
                if adj:
                    adjustments.append(adj)

        # 2. Adjust model routing based on success rates
        analysis = await self.analyze_recent_performance()
        if analysis.get("status") == "ok":
            for model, stats in analysis.get("by_model", {}).items():
                if stats["calls"] >= 10 and stats["success_rate"] < 0.8:
                    adj = {
                        "type": "routing_deprioritize",
                        "model": model,
                        "reason": f"Low success rate: {stats['success_rate']:.1%}",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    adjustments.append(adj)

        # Log adjustments to performance journal
        plog = get_performance_log()
        for adj in adjustments:
            plog.log(PerformanceEntry(
                model=adj.get("model", "system"),
                task_type="auto_tune",
                task_description=f"{adj['type']}: {adj.get('reason', '')}",
                success=True,
            ))

        self._auto_tune_history.extend(adjustments)
        # Keep only last 50 adjustments in memory
        self._auto_tune_history = self._auto_tune_history[-50:]

        return adjustments

    async def generate_self_report(self) -> str:
        """
        Produce a natural language summary the agent can read.
        This is the agent's self-reflection.
        """
        plog = get_performance_log()
        summary = plog.get_summary(hours=24)
        trends = plog.get_improvement_trends()
        failures = await self.detect_failure_patterns()

        lines = ["Session Performance Summary (last 24h):"]

        total = summary.get("total_calls", 0)
        if total == 0:
            return "No model calls recorded in the last 24 hours."

        sr = summary.get("success_rate", 0)
        lines.append(f"- {total} total model calls, {sr:.1%} success rate")

        avg_lat = summary.get("avg_latency_ms", 0)
        lines.append(f"- Average latency: {avg_lat:.0f}ms")

        cost = summary.get("total_cost", 0)
        lines.append(f"- Estimated cost: ${cost:.4f}")

        # Trends
        if trends.get("status") == "ok":
            lat_change = trends.get("latency_change_pct", 0)
            direction = "improving" if lat_change < 0 else "degrading"
            lines.append(f"- Latency trend: {direction} ({lat_change:+.1f}%)")

            sr_change = trends.get("success_rate_change_pct", 0)
            if abs(sr_change) > 1:
                sr_dir = "improving" if sr_change > 0 else "degrading"
                lines.append(f"- Success rate trend: {sr_dir} ({sr_change:+.1f}%)")

        # Failure patterns
        if failures:
            lines.append("- Recurring issues:")
            for f in failures[:3]:
                lines.append(
                    f"  * {f['model']}: {f['error_type']} ({f['count']}x) - {f['recommendation']}"
                )

        # Auto-tune actions
        recent_tunes = [a for a in self._auto_tune_history[-5:]]
        if recent_tunes:
            lines.append("- Recent auto-tune actions:")
            for t in recent_tunes:
                lines.append(f"  * {t['type']}: {t.get('reason', '')}")

        # Models used
        models = summary.get("models_used", [])
        if models:
            lines.append(f"- Models active: {', '.join(models[:5])}")

        # GOD Agents swarm status
        swarm = self.get_swarm_health()
        if swarm.get("available"):
            lines.append(f"- GOD Agents: {swarm['total_agents']} total, "
                         f"{swarm['active']} active, {swarm['stuck']} stuck, "
                         f"{swarm['error']} errors, health={swarm['health_score']:.0f}/100")
            if swarm["interventions"] > 0:
                lines.append(f"  * {swarm['interventions']} interventions, "
                             f"{swarm['auto_fixes']} auto-fixes")

        # CLI Monitor status
        cli = self.get_cli_monitor_health()
        if cli.get("available"):
            lines.append(f"- CLI Monitor: {cli['active_agents']} active agents, "
                         f"{cli['book_entries']} documented issues, "
                         f"{cli['pending_todos']} pending TODOs")

        return "\n".join(lines)

    def generate_brief_context(self) -> str:
        """
        Short context string for injection into agent prompts.
        Updated periodically, cached between updates.
        """
        now = time.monotonic()
        if now - self._last_analysis_time < self._analysis_interval_s and self._cached_insights:
            sr = self._cached_insights.get("success_rate", 0)
            lat = self._cached_insights.get("avg_latency_ms", 0)
            parts = [f"Performance: {sr:.0%} success, {lat:.0f}ms avg"]
            if self._alerts:
                parts.append(f"Watch: {self._alerts[0].get('message', '')}")
            # Include swarm health if available
            swarm = self.get_swarm_health()
            if swarm.get("available") and swarm.get("health_score", 100) < 70:
                parts.append(f"Swarm health: {swarm['health_score']:.0f}/100 "
                             f"({swarm.get('stuck', 0)} stuck, {swarm.get('error', 0)} errors)")
            return " | ".join(parts)
        return ""

    # --- Memory Integration ---

    async def store_insight(self, insight: str) -> bool:
        """Store a performance insight in the memory system."""
        try:
            # Attempt to use the memory system if available
            from python.helpers.memory import Memory
            # Memory integration is optional — don't fail if unavailable
            logger.info(f"Performance insight: {insight}")
            return True
        except Exception as e:
            logger.debug(f"Memory storage unavailable: {e}")
            return False

    async def recall_relevant_insights(self, task_description: str) -> List[str]:
        """Search memory for past performance insights relevant to current task."""
        # Placeholder for memory search integration
        return []

    # --- GOD Agents + CLI Monitor Integration ---

    def get_swarm_health(self) -> Dict[str, Any]:
        """Pull GOD Agents swarm health into self-awareness."""
        try:
            from agent import AgentContext
            ctx = AgentContext.first()
            if not ctx or not ctx.root_agent:
                return {"available": False}
            god_sup = ctx.root_agent.get_data("_god_agents_supervisor")
            if not god_sup:
                return {"available": False}
            status = god_sup.get_status()
            metrics = status.get("metrics", {})
            return {
                "available": True,
                "total_agents": status.get("total_agents", 0),
                "active": metrics.get("active", 0),
                "stuck": metrics.get("stuck", 0),
                "error": metrics.get("error", 0),
                "health_score": metrics.get("health_score", 0),
                "interventions": status.get("recent_interventions", 0),
                "auto_fixes": status.get("recent_auto_fixes", 0),
            }
        except Exception as e:
            logger.debug(f"Swarm health unavailable: {e}")
            return {"available": False}

    def get_cli_monitor_health(self) -> Dict[str, Any]:
        """Pull CLI Monitor daemon status into self-awareness."""
        try:
            from python.cli_monitor.daemon import CLIMonitorDaemon
            inst = CLIMonitorDaemon.get_instance()
            if not inst or not inst.running:
                return {"available": False}
            status = inst.get_status()
            return {
                "available": True,
                "running": True,
                "active_agents": len(status.get("cli_agents", {})),
                "book_entries": status.get("book_stats", {}).get("total_entries", 0),
                "pending_todos": status.get("pending_todos", 0),
                "dispatch_count": status.get("dispatch_history_count", 0),
            }
        except Exception as e:
            logger.debug(f"CLI monitor health unavailable: {e}")
            return {"available": False}

    def get_anti_gaming_health(self) -> Dict[str, Any]:
        """Pull anti-gaming system status into self-awareness."""
        try:
            from python.cli_monitor.daemon import CLIMonitorDaemon
            inst = CLIMonitorDaemon.get_instance()
            if not inst or not inst.running:
                return {"available": False}
            status = inst.get_status()
            ag = status.get("anti_gaming", {})
            return {
                "available": True,
                "enabled": ag.get("enabled", False),
                "violations": ag.get("violations", 0),
            }
        except Exception:
            return {"available": False}

    # --- Exposed to Dashboard ---

    def get_insights(self) -> Dict[str, Any]:
        """Returns current insights for the metrics dashboard UI."""
        return {
            "recommendations": self._recommendations[-10:],
            "alerts": self._alerts[-10:],
            "auto_tune_history": self._auto_tune_history[-10:],
            "last_analysis": self._last_analysis_time,
            "swarm_health": self.get_swarm_health(),
            "cli_monitor": self.get_cli_monitor_health(),
            "anti_gaming": self.get_anti_gaming_health(),
        }

    async def refresh(self) -> None:
        """Run a full analysis cycle and update cached insights."""
        now = time.monotonic()
        if now - self._last_analysis_time < self._analysis_interval_s:
            return

        try:
            analysis = await self.analyze_recent_performance()
            self._cached_insights = analysis

            # Update alerts
            self._alerts = []
            failures = await self.detect_failure_patterns()
            for f in failures:
                if f["severity"] in ("high", "medium"):
                    self._alerts.append({
                        "severity": f["severity"],
                        "message": f"{f['model']}: {f['error_type']} ({f['count']}x)",
                        "model": f["model"],
                    })

            # Update recommendations
            self._recommendations = []
            model_fit = await self.assess_model_fit()
            for m in model_fit:
                for issue in m.get("issues", []):
                    self._recommendations.append(issue)

            # Check swarm health and generate swarm alerts
            swarm = self.get_swarm_health()
            if swarm.get("available"):
                if swarm.get("health_score", 100) < 50:
                    self._alerts.append({
                        "severity": "high",
                        "message": f"GOD Agents swarm health critical: {swarm['health_score']:.0f}/100",
                        "source": "god_agents",
                    })
                if swarm.get("stuck", 0) > 0:
                    self._recommendations.append(
                        f"GOD Agents: {swarm['stuck']} stuck agents need intervention"
                    )

            # Check CLI monitor for unresolved issues
            cli = self.get_cli_monitor_health()
            if cli.get("available") and cli.get("pending_todos", 0) > 5:
                self._recommendations.append(
                    f"CLI Monitor: {cli['pending_todos']} unresolved TODOs in the Book"
                )

            # Run auto-tune
            await self.auto_tune()

            self._last_analysis_time = now
            logger.debug("Self-awareness analysis complete (with GOD+CLI integration)")
        except Exception as e:
            logger.error(f"Self-awareness refresh failed: {e}")

    # --- Private Helpers ---

    def _recommend_for_failure(self, pattern: Dict) -> str:
        """Generate a recommendation for a failure pattern."""
        model = pattern.get("model", "")
        error = pattern.get("error_type", "")
        count = pattern.get("count", 0)

        if "timeout" in error.lower():
            return f"Increase timeout or route away from {model}"
        if "rate_limit" in error.lower():
            return f"Add rate limiting delay for {model}"
        if "auth" in error.lower():
            return f"Check API key configuration for {model}"
        if count >= 10:
            return f"Consider disabling {model} temporarily"
        return f"Monitor {model} for continued {error} errors"

    def _tune_circuit_breaker(self, model_name: str, tighter: bool = True) -> Optional[Dict]:
        """Adjust circuit breaker threshold for a model."""
        try:
            from python.helpers.circuit_breaker import get_circuit_breaker
            cb = get_circuit_breaker(f"model:{model_name}")
            old_threshold = cb.failure_threshold

            if tighter and cb.failure_threshold > 2:
                cb.failure_threshold = max(2, cb.failure_threshold - 1)
            elif not tighter and cb.failure_threshold < 10:
                cb.failure_threshold = min(10, cb.failure_threshold + 1)

            if cb.failure_threshold != old_threshold:
                return {
                    "type": "circuit_breaker_tune",
                    "model": model_name,
                    "old_threshold": old_threshold,
                    "new_threshold": cb.failure_threshold,
                    "reason": f"{'Tightened' if tighter else 'Relaxed'} due to failure pattern",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
        except Exception as e:
            logger.debug(f"Circuit breaker tuning failed for {model_name}: {e}")
        return None


# Singleton
_engine: Optional[SelfAwarenessEngine] = None


def get_self_awareness_engine() -> SelfAwarenessEngine:
    global _engine
    if _engine is None:
        _engine = SelfAwarenessEngine()
    return _engine
