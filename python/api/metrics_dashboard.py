"""
Metrics Dashboard API — Unified GET endpoint aggregating all system metrics.

Auto-registered via the ApiHandler mechanism. Provides a single endpoint
that the frontend dashboard polls for live model stats, benchmarks,
circuit breaker states, system health, and self-awareness insights.
"""

import logging
from flask import Request, Response
from python.helpers.api import ApiHandler, Input, Output

logger = logging.getLogger("FusionMetricsDashboard")


class MetricsDashboard(ApiHandler):
    """GET /metrics_dashboard — aggregated system metrics."""

    @classmethod
    def get_methods(cls) -> list[str]:
        return ["GET"]

    @classmethod
    def requires_auth(cls) -> bool:
        return True

    async def process(self, input: Input, request: Request) -> Output:
        result = {}

        # 1. Live model stats from ModelRouter
        try:
            from python.helpers.model_router import get_model_router
            router = get_model_router()
            result["models"] = router.list_models(available_only=False)
            result["route_cache"] = router.get_cache_stats()
        except Exception as e:
            logger.debug(f"ModelRouter unavailable: {e}")
            result["models"] = []
            result["route_cache"] = {}

        # 2. Circuit breaker states
        try:
            from python.helpers.circuit_breaker import get_cb_registry
            result["circuit_breakers"] = get_cb_registry().get_all_stats()
        except Exception as e:
            logger.debug(f"CircuitBreaker registry unavailable: {e}")
            result["circuit_breakers"] = []

        # 3. Agent bus stats
        try:
            from python.helpers.agent_bus import get_agent_bus
            result["agent_bus"] = get_agent_bus().get_stats()
        except Exception as e:
            logger.debug(f"AgentBus unavailable: {e}")
            result["agent_bus"] = {}

        # 4. Agent router cache stats
        try:
            from python.helpers.agent_router import get_agent_router
            result["agent_router"] = get_agent_router().get_cache_stats()
        except Exception as e:
            logger.debug(f"AgentRouter unavailable: {e}")
            result["agent_router"] = {}

        # 5. Static benchmark scores
        try:
            from python.api.model_benchmarks import get_all_benchmarks
            result["benchmarks"] = get_all_benchmarks()
        except Exception as e:
            logger.debug(f"Benchmarks unavailable: {e}")
            result["benchmarks"] = {}

        # 6. Performance log summary
        try:
            from python.helpers.performance_log import get_performance_log
            plog = get_performance_log()
            result["performance_summary"] = plog.get_summary(hours=24)
            result["performance_trends"] = plog.get_improvement_trends()
            result["performance_entry_count"] = plog.get_entry_count()
        except Exception as e:
            logger.debug(f"PerformanceLog unavailable: {e}")
            result["performance_summary"] = {}
            result["performance_trends"] = {}
            result["performance_entry_count"] = 0

        # 7. Self-awareness insights
        try:
            from python.helpers.self_awareness import get_self_awareness_engine
            engine = get_self_awareness_engine()
            await engine.refresh()
            result["insights"] = engine.get_insights()
            result["self_report"] = await engine.generate_self_report()
        except Exception as e:
            logger.debug(f"SelfAwareness unavailable: {e}")
            result["insights"] = {}
            result["self_report"] = ""

        return result
