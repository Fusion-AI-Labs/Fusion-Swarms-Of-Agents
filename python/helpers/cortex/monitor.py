"""
Cortex Self-Awareness Monitor — tracks per-model success/failure rates in
real time and feeds outcomes back to the Registry.

Session stats are in-memory only. The Registry handles persistence.
"""

import time
import logging
import threading
from collections import deque
from typing import Dict, Optional, TYPE_CHECKING

from python.helpers.cortex.registry import get_registry

if TYPE_CHECKING:
    from agent import Agent

logger = logging.getLogger("ModelCortex")


class CortexMonitor:
    """Singleton monitor that tracks cortex outcomes per session."""

    _instance: Optional["CortexMonitor"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._session_stats = {
                        "total_calls": 0,
                        "native_successes": 0,
                        "translated_successes": 0,
                        "failures": 0,
                    }
                    inst._per_model: Dict[str, dict] = {}
                    inst._recent_events: deque = deque(maxlen=50)
                    inst._session_start = time.time()
                    cls._instance = inst
        return cls._instance

    def record(self, model_name: str, outcome: str):
        """Record an outcome and update both session stats and the registry.

        outcome: 'success', 'translated', or 'failure'
        """
        # Update session totals
        self._session_stats["total_calls"] += 1
        if outcome == "success":
            self._session_stats["native_successes"] += 1
        elif outcome == "translated":
            self._session_stats["translated_successes"] += 1
        else:
            self._session_stats["failures"] += 1

        # Update per-model stats
        if model_name not in self._per_model:
            self._per_model[model_name] = {
                "total": 0, "successes": 0,
                "translated": 0, "failures": 0,
            }
        ms = self._per_model[model_name]
        ms["total"] += 1
        if outcome == "success":
            ms["successes"] += 1
        elif outcome == "translated":
            ms["translated"] += 1
        else:
            ms["failures"] += 1

        # Recent events log
        self._recent_events.append({
            "model": model_name,
            "outcome": outcome,
            "time": time.time(),
        })

        # Feed to the persistent registry
        try:
            get_registry().record_outcome(model_name, outcome)
        except Exception as e:
            logger.debug(f"Monitor registry update error: {e}")

    def get_session_stats(self) -> dict:
        total = self._session_stats["total_calls"]
        translated = self._session_stats["translated_successes"]
        return {
            **self._session_stats,
            "translation_save_rate": (translated / total) if total else 0,
            "session_uptime_seconds": time.time() - self._session_start,
        }

    def get_per_model_stats(self) -> Dict[str, dict]:
        return dict(self._per_model)

    def get_recent_events(self) -> list:
        return list(self._recent_events)

    def get_full_stats(self) -> dict:
        """Combined stats for the /v1/cortex/stats endpoint."""
        registry = get_registry()
        return {
            "session": self.get_session_stats(),
            "per_model": self.get_per_model_stats(),
            "registry": registry.stats(),
            "recent_events": self.get_recent_events()[-10:],
        }


def get_monitor() -> CortexMonitor:
    """Module-level accessor for the singleton."""
    return CortexMonitor()
