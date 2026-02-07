"""
Comprehensive Health Check API — Unified system health endpoint.

Aggregates health data from all subsystems into a single snapshot:
- System resources (CPU, RAM, disk)
- GPU status
- CLI Monitor daemon
- GOD Agents supervisor
- Self-awareness engine
- Performance journal
- Meter/budget
- Server guard
- Speech providers
- Rust memory system
- MCP servers

Auto-discovered via register_comprehensive_health_routes(app).
"""

import logging
import os
import time
from typing import Any, Dict

logger = logging.getLogger("FusionHealthAPI")


def register_comprehensive_health_routes(app: Any):
    """Register comprehensive health API routes."""
    from flask import jsonify, request

    @app.route("/api/health/comprehensive", methods=["GET"])
    async def health_comprehensive():
        """Full system snapshot — aggregates ALL subsystem health."""
        t0 = time.time()
        result = {
            "ok": True,
            "timestamp": time.time(),
            "services": {},
            "resources": {},
            "agents": {},
            "errors": [],
        }

        # 1. System resources (CPU, RAM, disk)
        result["resources"]["system"] = _get_system_resources()

        # 2. GPU
        result["resources"]["gpu"] = _get_gpu_status()

        # 3. CLI Monitor daemon
        result["services"]["cli_monitor"] = _get_cli_monitor_status()

        # 4. GOD Agents supervisor
        result["agents"]["god_agents"] = _get_god_agents_status()

        # 5. Self-awareness engine
        result["services"]["self_awareness"] = _get_self_awareness_status()

        # 6. Performance journal summary
        result["services"]["performance"] = _get_performance_summary()

        # 7. Meter / budget
        result["services"]["meter"] = _get_meter_status()

        # 8. Server guard
        result["services"]["server_guard"] = _get_server_guard_status()

        # 9. Speech providers
        result["services"]["speech"] = _get_speech_status()

        # 10. Rust memory system
        result["services"]["rust_memory"] = _get_rust_memory_status()

        # 11. MCP servers
        result["services"]["mcp"] = _get_mcp_status()

        # 12. Notification system
        result["services"]["notifications"] = _get_notification_status()

        # Compute overall health score (0-100)
        result["health_score"] = _compute_health_score(result)
        result["ok"] = result["health_score"] >= 50
        result["latency_ms"] = round((time.time() - t0) * 1000, 1)

        return jsonify(result)

    @app.route("/api/health/services", methods=["GET"])
    async def health_services():
        """Quick service-level health check."""
        checks = {}
        checks["cli_monitor"] = _get_cli_monitor_status()
        checks["self_awareness"] = _get_self_awareness_status()
        checks["server_guard"] = _get_server_guard_status()
        checks["mcp"] = _get_mcp_status()
        checks["speech"] = _get_speech_status()
        return jsonify(checks)

    @app.route("/api/health/resources", methods=["GET"])
    async def health_resources():
        """System resource metrics."""
        return jsonify({
            "system": _get_system_resources(),
            "gpu": _get_gpu_status(),
        })

    @app.route("/api/health/metrics", methods=["GET"])
    async def health_metrics():
        """Quick metric summary for dashboards."""
        perf = _get_performance_summary()
        meter = _get_meter_status()
        gpu = _get_gpu_status()
        god = _get_god_agents_status()
        return jsonify({
            "performance": perf,
            "budget": meter,
            "gpu": gpu,
            "agents": god,
        })

    logger.info("Comprehensive health routes registered")


# ── Data Collectors ────────────────────────────────────────────────

def _get_system_resources() -> Dict[str, Any]:
    """CPU, RAM, disk usage."""
    try:
        import psutil
        cpu_pct = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        return {
            "ok": True,
            "cpu_percent": cpu_pct,
            "ram_total_gb": round(mem.total / (1024**3), 1),
            "ram_used_gb": round(mem.used / (1024**3), 1),
            "ram_percent": mem.percent,
            "disk_total_gb": round(disk.total / (1024**3), 1),
            "disk_used_gb": round(disk.used / (1024**3), 1),
            "disk_percent": disk.percent,
            "load_avg": list(os.getloadavg()) if hasattr(os, "getloadavg") else [],
        }
    except ImportError:
        return {"ok": False, "error": "psutil not installed"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_gpu_status() -> Dict[str, Any]:
    """GPU status from nvidia-smi cache."""
    try:
        from python.api.gpu_status_v1 import _query_gpu
        data = _query_gpu()
        if data:
            return {"ok": True, **data}
        return {"ok": False, "error": "nvidia-smi unavailable"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_cli_monitor_status() -> Dict[str, Any]:
    """CLI Monitor daemon status."""
    try:
        from python.cli_monitor.daemon import CLIMonitorDaemon
        inst = CLIMonitorDaemon.get_instance()
        if inst and inst.running:
            return {"ok": True, **inst.get_status()}
        return {"ok": False, "running": False}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_god_agents_status() -> Dict[str, Any]:
    """GOD Agents swarm supervisor status."""
    try:
        from agent import AgentContext
        ctx = AgentContext.first()
        if not ctx or not getattr(ctx, "root_agent", None):
            return {"ok": False, "error": "no agent context"}
        god_sup = ctx.root_agent.get_data("_god_agents_supervisor")
        if god_sup:
            status = god_sup.get_status()
            return {"ok": True, **status}
        return {"ok": False, "error": "supervisor not started"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_self_awareness_status() -> Dict[str, Any]:
    """Self-awareness engine insights."""
    try:
        from python.helpers.self_awareness import get_self_awareness_engine
        engine = get_self_awareness_engine()
        insights = engine.get_insights()
        brief = engine.generate_brief_context()
        return {
            "ok": True,
            "brief": brief,
            "alerts_count": len(insights.get("alerts", [])),
            "recommendations_count": len(insights.get("recommendations", [])),
            "auto_tune_count": len(insights.get("auto_tune_history", [])),
            "last_analysis": insights.get("last_analysis", 0),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_performance_summary() -> Dict[str, Any]:
    """Last 24h performance journal summary."""
    try:
        from python.helpers.performance_log import get_performance_log
        plog = get_performance_log()
        summary = plog.get_summary(hours=24)
        return {"ok": True, **summary}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_meter_status() -> Dict[str, Any]:
    """Budget and cost meter status."""
    try:
        from python.helpers.meter_aggregator import get_meter_aggregator
        agg = get_meter_aggregator()
        budget = agg.get_budget_status()
        return {"ok": True, **budget}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_server_guard_status() -> Dict[str, Any]:
    """Server guard permission token status."""
    try:
        from python.cli_monitor.server_guard import ServerGuard
        guard = ServerGuard.get()
        return {"ok": True, **guard.get_status()}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_speech_status() -> Dict[str, Any]:
    """Speech provider registration status."""
    try:
        from python.voice.providers import (
            ensure_discovered, list_tts_providers, list_stt_providers,
        )
        ensure_discovered()
        tts = list_tts_providers()
        stt = list_stt_providers()
        return {
            "ok": True,
            "tts_count": len(tts),
            "stt_count": len(stt),
            "tts_providers": list(tts.keys()),
            "stt_providers": list(stt.keys()),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_rust_memory_status() -> Dict[str, Any]:
    """Rust memory system health (port 37778)."""
    try:
        import urllib.request
        req = urllib.request.Request("http://127.0.0.1:37778/api/memory/health", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            import json
            data = json.loads(resp.read())
            return {"ok": True, **data}
    except Exception:
        return {"ok": False, "error": "rust memory API unreachable (port 37778)"}


def _get_mcp_status() -> Dict[str, Any]:
    """MCP server connection status."""
    try:
        from python.helpers import mcp_server
        proxy = mcp_server.DynamicMcpProxy.get_instance()
        return {"ok": True, "running": True}
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _get_notification_status() -> Dict[str, Any]:
    """Notification system status."""
    try:
        from python.helpers.notification import NotificationManager
        mgr = NotificationManager.get()
        recent = mgr.get_recent_notifications(seconds=3600)
        return {
            "ok": True,
            "recent_count": len(recent),
            "unread_count": sum(1 for n in recent if not n.get("read", False)),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)[:200]}


def _compute_health_score(result: Dict) -> int:
    """Compute overall health score 0-100 from subsystem statuses."""
    score = 100
    penalties = {
        # Critical services: -20 each if down
        "cli_monitor": 20,
        "self_awareness": 10,
        "performance": 15,
        "meter": 10,
        "server_guard": 5,
        "mcp": 10,
        # Resources
        "gpu": 5,
    }

    # Service penalties
    services = result.get("services", {})
    for svc, penalty in penalties.items():
        status = services.get(svc, {})
        if not status.get("ok", False):
            score -= penalty

    # Resource penalties
    sys_res = result.get("resources", {}).get("system", {})
    if sys_res.get("ok"):
        if sys_res.get("ram_percent", 0) > 90:
            score -= 15
        elif sys_res.get("ram_percent", 0) > 80:
            score -= 5
        if sys_res.get("disk_percent", 0) > 95:
            score -= 20
        elif sys_res.get("disk_percent", 0) > 85:
            score -= 5
        if sys_res.get("cpu_percent", 0) > 95:
            score -= 10

    # GOD agents health
    god = result.get("agents", {}).get("god_agents", {})
    if god.get("ok"):
        metrics = god.get("metrics", {})
        swarm_health = metrics.get("health_score", 100)
        if swarm_health < 50:
            score -= 15
        elif swarm_health < 70:
            score -= 5

    return max(0, min(100, score))
