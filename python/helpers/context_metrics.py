"""Per-context (conversation-level) performance metrics."""
import time, threading
from collections import defaultdict

class ContextMetrics:
    """Track metrics per conversation context."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._contexts = {}
                    cls._instance._data_lock = threading.Lock()
        return cls._instance

    def record(self, context_id: str, model: str, latency_ms: float,
               tokens_in: int, tokens_out: int, success: bool, cost: float = 0):
        """Record a metric for a specific context."""
        with self._data_lock:
            if context_id not in self._contexts:
                self._contexts[context_id] = {
                    "created": time.time(),
                    "requests": 0,
                    "successes": 0,
                    "failures": 0,
                    "total_latency_ms": 0,
                    "total_tokens_in": 0,
                    "total_tokens_out": 0,
                    "total_cost": 0,
                    "models_used": set(),
                    "last_activity": 0,
                }

            ctx = self._contexts[context_id]
            ctx["requests"] += 1
            ctx["total_latency_ms"] += latency_ms
            ctx["total_tokens_in"] += tokens_in
            ctx["total_tokens_out"] += tokens_out
            ctx["total_cost"] += cost
            ctx["models_used"].add(model)
            ctx["last_activity"] = time.time()
            if success:
                ctx["successes"] += 1
            else:
                ctx["failures"] += 1

    def get_context_stats(self, context_id: str) -> dict:
        """Get stats for a specific context."""
        with self._data_lock:
            ctx = self._contexts.get(context_id)
            if not ctx:
                return {}
            return {
                "context_id": context_id,
                "requests": ctx["requests"],
                "success_rate": ctx["successes"] / max(ctx["requests"], 1),
                "avg_latency_ms": ctx["total_latency_ms"] / max(ctx["requests"], 1),
                "total_tokens": ctx["total_tokens_in"] + ctx["total_tokens_out"],
                "total_cost": round(ctx["total_cost"], 4),
                "models_used": list(ctx["models_used"]),
                "duration_s": round(time.time() - ctx["created"], 1),
                "last_activity": ctx["last_activity"],
            }

    def get_all_stats(self) -> list:
        """Get stats for all contexts."""
        with self._data_lock:
            return [self.get_context_stats(cid) for cid in self._contexts]

    def cleanup(self, max_age_hours: int = 24):
        """Remove old contexts."""
        cutoff = time.time() - (max_age_hours * 3600)
        with self._data_lock:
            self._contexts = {
                k: v for k, v in self._contexts.items()
                if v["last_activity"] > cutoff
            }

def get_context_metrics() -> ContextMetrics:
    """Get the singleton ContextMetrics instance."""
    return ContextMetrics()
