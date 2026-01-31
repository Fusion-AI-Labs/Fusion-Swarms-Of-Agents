"""
Logs & Monitoring - Log aggregation and metrics collection.

Provides centralized logging, metrics dashboards, and alerting
for deployed applications and the Fusion Swarms system.
"""

import asyncio
import json
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionMonitoring")


@dataclass
class LogEntry:
    """A structured log entry."""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    level: str = "info"  # debug, info, warning, error, critical
    source: str = ""  # Component/service name
    message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricPoint:
    """A single metric data point."""
    name: str
    value: float
    timestamp: float = field(default_factory=time.time)
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class AlertRule:
    """An alerting rule."""
    name: str
    metric: str
    condition: str  # "gt", "lt", "eq"
    threshold: float
    window_seconds: int = 300  # 5 minutes
    enabled: bool = True
    last_triggered: Optional[str] = None


class MonitoringService:
    """
    Centralized monitoring with log aggregation, metrics, and alerting.

    Collects logs and metrics from all Fusion Swarms components,
    provides querying capabilities, and triggers alerts.
    """

    def __init__(self, max_logs: int = 10000, max_metrics: int = 50000):
        self._logs: List[LogEntry] = []
        self._metrics: Dict[str, List[MetricPoint]] = defaultdict(list)
        self._alerts: Dict[str, AlertRule] = {}
        self._max_logs = max_logs
        self._max_metrics = max_metrics
        self._alert_callbacks: List = []

    # --- Logging ---

    def log(self, level: str, source: str, message: str, metadata: Dict = None):
        """Add a structured log entry."""
        entry = LogEntry(level=level, source=source, message=message, metadata=metadata or {})
        self._logs.append(entry)
        if len(self._logs) > self._max_logs:
            self._logs = self._logs[-self._max_logs:]

    def get_logs(
        self,
        level: Optional[str] = None,
        source: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict]:
        """Query logs with optional filters."""
        logs = self._logs
        if level:
            logs = [l for l in logs if l.level == level]
        if source:
            logs = [l for l in logs if l.source == source]
        if search:
            search_lower = search.lower()
            logs = [l for l in logs if search_lower in l.message.lower()]
        return [
            {
                "timestamp": l.timestamp, "level": l.level,
                "source": l.source, "message": l.message,
                "metadata": l.metadata,
            }
            for l in logs[-limit:]
        ]

    # --- Metrics ---

    def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a metric data point."""
        point = MetricPoint(name=name, value=value, tags=tags or {})
        self._metrics[name].append(point)
        if len(self._metrics[name]) > self._max_metrics:
            self._metrics[name] = self._metrics[name][-self._max_metrics:]

    def get_metrics(
        self,
        name: str,
        window_seconds: int = 300,
        aggregation: str = "avg",  # avg, sum, min, max, count
    ) -> Dict[str, Any]:
        """Query metrics with aggregation."""
        cutoff = time.time() - window_seconds
        points = [p for p in self._metrics.get(name, []) if p.timestamp >= cutoff]

        if not points:
            return {"name": name, "value": None, "count": 0}

        values = [p.value for p in points]
        if aggregation == "avg":
            result = sum(values) / len(values)
        elif aggregation == "sum":
            result = sum(values)
        elif aggregation == "min":
            result = min(values)
        elif aggregation == "max":
            result = max(values)
        elif aggregation == "count":
            result = len(values)
        else:
            result = sum(values) / len(values)

        return {
            "name": name,
            "value": round(result, 4),
            "count": len(values),
            "aggregation": aggregation,
            "window_seconds": window_seconds,
        }

    def list_metrics(self) -> List[str]:
        """List all recorded metric names."""
        return list(self._metrics.keys())

    # --- Alerting ---

    def add_alert(self, rule: AlertRule):
        """Add an alerting rule."""
        self._alerts[rule.name] = rule

    def remove_alert(self, name: str) -> bool:
        return self._alerts.pop(name, None) is not None

    async def check_alerts(self) -> List[Dict]:
        """Check all alert rules and return triggered alerts."""
        triggered = []
        for name, rule in self._alerts.items():
            if not rule.enabled:
                continue
            metric = self.get_metrics(rule.metric, rule.window_seconds)
            value = metric.get("value")
            if value is None:
                continue

            fired = False
            if rule.condition == "gt" and value > rule.threshold:
                fired = True
            elif rule.condition == "lt" and value < rule.threshold:
                fired = True
            elif rule.condition == "eq" and abs(value - rule.threshold) < 0.001:
                fired = True

            if fired:
                rule.last_triggered = datetime.now(timezone.utc).isoformat()
                alert_info = {
                    "rule": rule.name,
                    "metric": rule.metric,
                    "value": value,
                    "threshold": rule.threshold,
                    "condition": rule.condition,
                }
                triggered.append(alert_info)

                # Notify via callbacks
                for cb in self._alert_callbacks:
                    try:
                        await cb(alert_info)
                    except Exception:
                        pass

        return triggered

    def on_alert(self, callback):
        """Register an alert callback."""
        self._alert_callbacks.append(callback)

    def list_alerts(self) -> List[Dict]:
        return [
            {
                "name": r.name, "metric": r.metric,
                "condition": r.condition, "threshold": r.threshold,
                "enabled": r.enabled, "last_triggered": r.last_triggered,
            }
            for r in self._alerts.values()
        ]

    # --- Dashboard data ---

    def get_dashboard(self) -> Dict[str, Any]:
        """Get a summary dashboard of system health."""
        recent_errors = len([l for l in self._logs[-100:] if l.level in ("error", "critical")])
        return {
            "log_count": len(self._logs),
            "metric_names": len(self._metrics),
            "alert_rules": len(self._alerts),
            "recent_errors": recent_errors,
            "sources": list({l.source for l in self._logs[-100:]}),
        }


# Singleton
_monitoring: Optional[MonitoringService] = None


def get_monitoring_service() -> MonitoringService:
    global _monitoring
    if _monitoring is None:
        _monitoring = MonitoringService()
    return _monitoring
