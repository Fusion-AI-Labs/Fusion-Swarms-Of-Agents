"""
Performance Log — Persistent JSONL journal of every model interaction.

Records model calls with full context so the agent can read its own
history and learn. This is the episodic memory of the agent's performance.

Log location: logs/performance_journal.jsonl
"""

import json
import logging
import os
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionPerformanceLog")

LOG_DIR = Path("logs")
LOG_PATH = LOG_DIR / "performance_journal.jsonl"
MAX_SIZE_MB = 50
MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024


@dataclass
class PerformanceEntry:
    """A single logged model interaction."""
    timestamp: str = ""
    model: str = ""
    provider: str = ""
    task_type: str = ""             # "chat", "tool_call", "verification", "routing", "auto_tune"
    task_description: str = ""
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_estimate: float = 0.0
    success: bool = True
    error_type: str = ""
    quality_score: float = -1.0     # -1 = not assessed, 0-1 = assessed
    circuit_state: str = ""
    retry_count: int = 0
    fallback_used: bool = False
    context_id: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PerformanceLog:
    """Append-only JSONL performance journal with query capabilities."""

    def __init__(self, path: Optional[Path] = None):
        self._path = path or LOG_PATH
        self._lock = Lock()
        self._entry_count = 0
        self._ensure_dir()

    def _ensure_dir(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, entry: PerformanceEntry) -> None:
        """Append an entry to the journal."""
        with self._lock:
            try:
                self._rotate_if_needed()
                with open(self._path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry.to_dict(), separators=(",", ":")) + "\n")
                self._entry_count += 1
            except Exception as e:
                logger.error(f"Failed to write performance entry: {e}")

    def query(
        self,
        last_n: int = 100,
        model: Optional[str] = None,
        success: Optional[bool] = None,
        since: Optional[str] = None,
        task_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Read back entries with optional filters."""
        entries = self._read_tail(last_n * 3 if model or success is not None or since or task_type else last_n)
        filtered = []
        for entry in entries:
            if model and entry.get("model") != model:
                continue
            if success is not None and entry.get("success") != success:
                continue
            if since and entry.get("timestamp", "") < since:
                continue
            if task_type and entry.get("task_type") != task_type:
                continue
            filtered.append(entry)
        return filtered[-last_n:]

    def get_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Aggregate stats for the given time window."""
        cutoff = datetime.now(timezone.utc).timestamp() - (hours * 3600)
        cutoff_iso = datetime.fromtimestamp(cutoff, tz=timezone.utc).isoformat()

        entries = self.query(last_n=5000, since=cutoff_iso)
        if not entries:
            return {
                "period_hours": hours, "total_calls": 0, "success_rate": 0,
                "avg_latency_ms": 0, "total_cost": 0, "models_used": [],
                "error_types": {},
            }

        total = len(entries)
        successes = sum(1 for e in entries if e.get("success"))
        total_latency = sum(e.get("latency_ms", 0) for e in entries)
        total_cost = sum(e.get("cost_estimate", 0) for e in entries)
        models_used = list(set(e.get("model", "") for e in entries))

        error_types: Dict[str, int] = defaultdict(int)
        for e in entries:
            if not e.get("success") and e.get("error_type"):
                error_types[e["error_type"]] += 1

        return {
            "period_hours": hours,
            "total_calls": total,
            "success_rate": round(successes / total, 4) if total else 0,
            "avg_latency_ms": round(total_latency / total, 1) if total else 0,
            "total_cost": round(total_cost, 4),
            "models_used": models_used,
            "error_types": dict(error_types),
        }

    def get_model_report(self, model_name: str) -> Dict[str, Any]:
        """Deep per-model stats."""
        entries = self.query(last_n=500, model=model_name)
        if not entries:
            return {"model": model_name, "total_calls": 0}

        total = len(entries)
        successes = sum(1 for e in entries if e.get("success"))
        latencies = [e.get("latency_ms", 0) for e in entries]
        costs = [e.get("cost_estimate", 0) for e in entries]
        retries = sum(e.get("retry_count", 0) for e in entries)
        fallbacks = sum(1 for e in entries if e.get("fallback_used"))

        sorted_lat = sorted(latencies)
        p50_idx = int(len(sorted_lat) * 0.5)
        p95_idx = int(len(sorted_lat) * 0.95)

        return {
            "model": model_name,
            "total_calls": total,
            "success_rate": round(successes / total, 4) if total else 0,
            "avg_latency_ms": round(sum(latencies) / total, 1) if total else 0,
            "p50_latency_ms": round(sorted_lat[min(p50_idx, len(sorted_lat) - 1)], 1),
            "p95_latency_ms": round(sorted_lat[min(p95_idx, len(sorted_lat) - 1)], 1),
            "total_cost": round(sum(costs), 4),
            "total_retries": retries,
            "fallback_count": fallbacks,
        }

    def get_failure_patterns(self, last_n: int = 200) -> List[Dict[str, Any]]:
        """Detect recurring failure patterns."""
        entries = self.query(last_n=last_n, success=False)
        if not entries:
            return []

        # Group by (model, error_type)
        patterns: Dict[str, Dict[str, Any]] = {}
        for e in entries:
            key = f"{e.get('model', 'unknown')}:{e.get('error_type', 'unknown')}"
            if key not in patterns:
                patterns[key] = {
                    "model": e.get("model", ""),
                    "error_type": e.get("error_type", ""),
                    "count": 0,
                    "task_types": set(),
                    "first_seen": e.get("timestamp", ""),
                    "last_seen": e.get("timestamp", ""),
                }
            patterns[key]["count"] += 1
            patterns[key]["task_types"].add(e.get("task_type", ""))
            patterns[key]["last_seen"] = e.get("timestamp", "")

        result = []
        for p in patterns.values():
            p["task_types"] = list(p["task_types"])
            result.append(p)
        result.sort(key=lambda x: x["count"], reverse=True)
        return result

    def get_improvement_trends(self) -> Dict[str, Any]:
        """Compare recent performance vs older performance."""
        all_entries = self._read_tail(1000)
        if len(all_entries) < 20:
            return {"status": "insufficient_data", "entries_available": len(all_entries)}

        mid = len(all_entries) // 2
        older = all_entries[:mid]
        recent = all_entries[mid:]

        def compute_stats(entries):
            total = len(entries)
            if not total:
                return {"success_rate": 0, "avg_latency_ms": 0, "avg_cost": 0}
            successes = sum(1 for e in entries if e.get("success"))
            avg_lat = sum(e.get("latency_ms", 0) for e in entries) / total
            avg_cost = sum(e.get("cost_estimate", 0) for e in entries) / total
            return {
                "success_rate": round(successes / total, 4),
                "avg_latency_ms": round(avg_lat, 1),
                "avg_cost": round(avg_cost, 6),
            }

        older_stats = compute_stats(older)
        recent_stats = compute_stats(recent)

        return {
            "status": "ok",
            "older_period": older_stats,
            "recent_period": recent_stats,
            "latency_change_pct": round(
                ((recent_stats["avg_latency_ms"] - older_stats["avg_latency_ms"])
                 / max(older_stats["avg_latency_ms"], 1)) * 100, 1
            ),
            "success_rate_change_pct": round(
                ((recent_stats["success_rate"] - older_stats["success_rate"])
                 / max(older_stats["success_rate"], 0.01)) * 100, 1
            ),
        }

    def get_entry_count(self) -> int:
        """Approximate entry count."""
        if not self._path.exists():
            return 0
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                return sum(1 for _ in f)
        except Exception:
            return 0

    def rotate(self) -> None:
        """Size-based log rotation."""
        with self._lock:
            self._rotate_if_needed()

    def _rotate_if_needed(self):
        if not self._path.exists():
            return
        try:
            size = self._path.stat().st_size
            if size > MAX_SIZE_BYTES:
                rotated = self._path.with_suffix(
                    f".{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.jsonl"
                )
                self._path.rename(rotated)
                logger.info(f"Rotated performance log to {rotated}")
        except Exception as e:
            logger.error(f"Log rotation failed: {e}")

    def _read_tail(self, n: int) -> List[Dict[str, Any]]:
        """Read last N entries from the log."""
        if not self._path.exists():
            return []
        try:
            lines: List[str] = []
            with open(self._path, "r", encoding="utf-8") as f:
                for line in f:
                    lines.append(line)
                    if len(lines) > n:
                        lines.pop(0)
            entries = []
            for line in lines:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            return entries
        except Exception as e:
            logger.error(f"Failed to read performance log: {e}")
            return []


# Singleton
_log: Optional[PerformanceLog] = None


def get_performance_log() -> PerformanceLog:
    global _log
    if _log is None:
        _log = PerformanceLog()
    return _log
