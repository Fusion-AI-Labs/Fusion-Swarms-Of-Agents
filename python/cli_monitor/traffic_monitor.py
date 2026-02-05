"""
Traffic Monitor — monitors message traffic in/out of the agent.
Ring buffer of recent events with aggregated stats and anomaly detection.
"""

import time
from collections import deque
from dataclasses import dataclass, field


@dataclass
class TrafficEvent:
    event_type: str
    data: str
    direction: str  # "in" or "out"
    timestamp: float = field(default_factory=time.time)
    tool_name: str = ""


class TrafficMonitor:
    def __init__(self, buffer_size: int = 1000):
        self.events: deque[TrafficEvent] = deque(maxlen=buffer_size)
        self._error_count_window: deque[float] = deque(maxlen=200)
        self._message_count_window: deque[float] = deque(maxlen=200)

    def record_event(self, event_type: str, data: str = "",
                     direction: str = "out", tool_name: str = ""):
        """Record a traffic event."""
        now = time.time()
        event = TrafficEvent(
            event_type=event_type,
            data=data[:2000],  # Truncate to prevent memory bloat
            direction=direction,
            timestamp=now,
            tool_name=tool_name,
        )
        self.events.append(event)
        self._message_count_window.append(now)

        # Track errors separately
        if event_type == "error" or "error" in data.lower()[:200]:
            self._error_count_window.append(now)

    def get_stats(self) -> dict:
        """Aggregated stats: messages/min, errors/min, tools/min."""
        now = time.time()
        one_min_ago = now - 60

        msgs_per_min = sum(1 for t in self._message_count_window if t > one_min_ago)
        errors_per_min = sum(1 for t in self._error_count_window if t > one_min_ago)

        tool_events = [e for e in self.events if e.timestamp > one_min_ago and e.tool_name]
        tools_per_min = len(tool_events)

        # Direction breakdown
        inbound = sum(1 for e in self.events if e.timestamp > one_min_ago and e.direction == "in")
        outbound = sum(1 for e in self.events if e.timestamp > one_min_ago and e.direction == "out")

        return {
            "messages_per_min": msgs_per_min,
            "errors_per_min": errors_per_min,
            "tools_per_min": tools_per_min,
            "inbound_per_min": inbound,
            "outbound_per_min": outbound,
            "total_events": len(self.events),
            "buffer_capacity": self.events.maxlen,
        }

    def detect_anomalies(self) -> list[dict]:
        """Spike detection, error rate thresholds."""
        anomalies = []
        stats = self.get_stats()

        # High error rate: more than 10 errors/min
        if stats["errors_per_min"] > 10:
            anomalies.append({
                "type": "high_error_rate",
                "severity": "high",
                "message": f"Error rate spike: {stats['errors_per_min']} errors/min",
                "value": stats["errors_per_min"],
                "timestamp": time.time(),
            })

        # No activity for 2+ minutes (agent may be stuck)
        if self.events:
            last_event = self.events[-1]
            idle_seconds = time.time() - last_event.timestamp
            if idle_seconds > 120:
                anomalies.append({
                    "type": "idle_agent",
                    "severity": "medium",
                    "message": f"Agent idle for {int(idle_seconds)}s",
                    "value": idle_seconds,
                    "timestamp": time.time(),
                })

        # Tool call flood: more than 30 tool calls/min
        if stats["tools_per_min"] > 30:
            anomalies.append({
                "type": "tool_flood",
                "severity": "medium",
                "message": f"Tool call flood: {stats['tools_per_min']} calls/min",
                "value": stats["tools_per_min"],
                "timestamp": time.time(),
            })

        return anomalies

    def get_recent(self, limit: int = 50) -> list[dict]:
        """Returns recent events as dicts for the UI."""
        recent = list(self.events)[-limit:]
        return [
            {
                "event_type": e.event_type,
                "data": e.data[:500],
                "direction": e.direction,
                "timestamp": e.timestamp,
                "tool_name": e.tool_name,
            }
            for e in reversed(recent)
        ]
