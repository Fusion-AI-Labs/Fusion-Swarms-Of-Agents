from __future__ import annotations

"""
Cortex Self-Awareness Monitor — tracks per-model success/failure rates in
real time and feeds outcomes back to the Registry.

Session stats are in-memory only. The Registry handles persistence.

This module implements Phase 1 (Core Cortex Hardening) of the Cortex
system. It provides real-time tracking of tool call outcomes, updating
the persistent registry and cost tracker with each model call.

Attributes
----------
CortexMonitor : class
    Singleton monitor that tracks cortex outcomes per session.
"""

import time
import logging
import threading
from collections import deque
from typing import Dict, Optional, TYPE_CHECKING

from python.helpers.cortex.registry import get_registry
from python.helpers.cortex.cost_tracker import CostTracker

if TYPE_CHECKING:
    from agent import Agent

logger = logging.getLogger("ModelCortex")


class CortexMonitor:
    """
    Singleton monitor that tracks cortex outcomes per session.

    Tracks success/failure rates, translation assists, and costs in
    real-time during agent operations. Feeds outcomes back to the
    ModelCapabilityRegistry for persistent learning.

    Attributes
    ----------
    _instance : Optional[CortexMonitor]
        Singleton instance reference.
    _lock : threading.Lock
        Thread synchronization lock.
    _session_stats : dict
        In-memory session statistics.
    _per_model : Dict[str, dict]
        Per-model outcome tracking.
    _recent_events : deque
        Rolling window of recent events.
    _session_start : float
        Unix timestamp of session start.
    """

    _instance: Optional["CortexMonitor"] = None
    _lock = threading.Lock()

    def __new__(cls):
        """
        Create or return the singleton instance.

        Returns
        -------
        CortexMonitor
            Singleton monitor instance.
        """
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

    def record(self, model_name: str, outcome: str, agent: "Agent" | None = None):
        """
        Record an outcome and update both session stats and the registry.

        Parameters
        ----------
        model_name : str
            Model identifier.
        outcome : str
            One of 'success', 'translated', or 'failure'.
        agent : Agent | None
            Optional agent instance for cost tracking.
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

        # Track cost if usage data is available
        if agent is not None:
            usage = agent.get_data("last_llm_usage")
            if usage:
                try:
                    cost_tracker = CostTracker.get_instance()
                    cost_tracker.record_call(
                        model_name=model_name,
                        agent_number=agent.number,
                        agent_rank=agent.get_data("god_agent_rank", 0),
                        input_tokens=usage.get("input_tokens", 0),
                        output_tokens=usage.get("output_tokens", 0),
                        call_duration_ms=usage.get("duration_ms", 0),
                        success=(outcome == "success"),
                        pyramid_id=agent.get_data("pyramid_id"),
                    )
                except Exception as exc:
                    logger.warning(f"Cost tracking failed: {exc}")

    def get_session_stats(self) -> dict:
        """
        Get session statistics.

        Returns
        -------
        dict
            Session statistics including totals, translation save rate, and uptime.
        """
        total = self._session_stats["total_calls"]
        translated = self._session_stats["translated_successes"]
        return {
            **self._session_stats,
            "translation_save_rate": (translated / total) if total else 0,
            "session_uptime_seconds": time.time() - self._session_start,
        }

    def get_per_model_stats(self) -> Dict[str, dict]:
        """
        Get per-model statistics.

        Returns
        -------
        Dict[str, dict]
            Mapping of model names to their statistics.
        """
        return dict(self._per_model)

    def get_recent_events(self) -> list:
        """
        Get recent events.

        Returns
        -------
        list
            List of recent event dictionaries.
        """
        return list(self._recent_events)

    def get_full_stats(self) -> dict:
        """
        Get combined statistics for the /v1/cortex/stats endpoint.

        Returns
        -------
        dict
            Combined session, per-model, registry, and recent events data.
        """
        registry = get_registry()
        return {
            "session": self.get_session_stats(),
            "per_model": self.get_per_model_stats(),
            "registry": registry.stats(),
            "recent_events": self.get_recent_events()[-10:],
        }


def get_monitor() -> CortexMonitor:
    """
    Get the global CortexMonitor instance.

    Returns
    -------
    CortexMonitor
        Singleton instance.
    """
    return CortexMonitor()
