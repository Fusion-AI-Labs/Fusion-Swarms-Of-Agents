"""
Meter Aggregator — Core engine for cost/usage metering.

Reads performance_journal.jsonl and aggregates into time-bucketed metrics.
Manages budget tracking and alert rules via data/meter_state.json.
"""

import json
import logging
import os
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

from python.helpers.performance_log import get_performance_log, PerformanceLog
from python.helpers.cost_tracker import estimate_cost

logger = logging.getLogger("FusionMeterAggregator")

STATE_PATH = Path("data/meter_state.json")
CACHE_TTL = 120  # 2 minutes


def _parse_range(range_str: str) -> int:
    """Parse range string like '1h', '24h', '7d', '30d' into hours."""
    range_str = range_str.strip().lower()
    if range_str.endswith("d"):
        return int(range_str[:-1]) * 24
    if range_str.endswith("h"):
        return int(range_str[:-1])
    try:
        return int(range_str)
    except ValueError:
        return 24


def _bucket_key(ts_iso: str, granularity: str) -> str:
    """Truncate an ISO timestamp to a bucket boundary."""
    try:
        dt = datetime.fromisoformat(ts_iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        dt = datetime.now(timezone.utc)

    if granularity == "daily":
        return dt.strftime("%Y-%m-%dT00:00:00")
    if granularity == "weekly":
        # Truncate to Monday
        monday = dt - timedelta(days=dt.weekday())
        return monday.strftime("%Y-%m-%dT00:00:00")
    # Default: hourly
    return dt.strftime("%Y-%m-%dT%H:00:00")


class MeterAggregator:
    """Reads performance journal and produces time-bucketed cost/usage metrics."""

    def __init__(self, perf_log: Optional[PerformanceLog] = None):
        self._perf_log = perf_log or get_performance_log()
        self._lock = Lock()
        self._cache: Dict[str, Any] = {}
        self._cache_ts: Dict[str, float] = {}
        self._state: Optional[Dict] = None

    # ---- State persistence ----

    def _load_state(self) -> Dict:
        if self._state is not None:
            return self._state
        try:
            if STATE_PATH.exists():
                with open(STATE_PATH, "r", encoding="utf-8") as f:
                    self._state = json.load(f)
            else:
                self._state = {
                    "budget": {"daily_limit": 50.0, "monthly_limit": 500.0, "per_provider_limits": {}},
                    "alert_rules": [],
                    "last_updated": 0.0,
                }
        except Exception as e:
            logger.error(f"Failed to load meter state: {e}")
            self._state = {
                "budget": {"daily_limit": 50.0, "monthly_limit": 500.0, "per_provider_limits": {}},
                "alert_rules": [],
                "last_updated": 0.0,
            }
        return self._state

    def _save_state(self):
        state = self._load_state()
        state["last_updated"] = time.time()
        try:
            STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save meter state: {e}")

    # ---- Cached data fetching ----

    def _get_entries(self, range_hours: int) -> List[Dict]:
        """Get perf log entries for the given range, with cache."""
        cache_key = f"entries_{range_hours}"
        now = time.time()
        if cache_key in self._cache and now - self._cache_ts.get(cache_key, 0) < CACHE_TTL:
            return self._cache[cache_key]

        cutoff = datetime.now(timezone.utc) - timedelta(hours=range_hours)
        cutoff_iso = cutoff.isoformat()
        # Use a large last_n to capture the range; perf_log.query filters by since
        entries = self._perf_log.query(last_n=50000, since=cutoff_iso)

        self._cache[cache_key] = entries
        self._cache_ts[cache_key] = now
        return entries

    def _ensure_cost(self, entry: Dict) -> float:
        """Get cost from entry, or estimate it."""
        cost = entry.get("cost_estimate", 0)
        if not cost:
            cost = estimate_cost(
                entry.get("model", "unknown"),
                entry.get("tokens_in", 0),
                entry.get("tokens_out", 0),
            )
        return cost

    # ---- Core aggregation ----

    def get_summary(self, range_hours: int = 24) -> Dict:
        """Overall summary: total_cost, total_calls, total_tokens, by_provider, by_model."""
        entries = self._get_entries(range_hours)
        if not entries:
            return {
                "range_hours": range_hours,
                "total_cost": 0, "total_calls": 0,
                "total_tokens_in": 0, "total_tokens_out": 0,
                "success_rate": 0, "avg_latency_ms": 0,
                "by_provider": {}, "by_model": {},
                "error_count": 0,
            }

        total_cost = 0.0
        total_tokens_in = 0
        total_tokens_out = 0
        total_latency = 0.0
        successes = 0
        errors = 0
        by_provider: Dict[str, Dict] = defaultdict(lambda: {
            "cost": 0.0, "calls": 0, "tokens_in": 0, "tokens_out": 0
        })
        by_model: Dict[str, Dict] = defaultdict(lambda: {
            "cost": 0.0, "calls": 0, "tokens_in": 0, "tokens_out": 0
        })

        for e in entries:
            cost = self._ensure_cost(e)
            tin = e.get("tokens_in", 0)
            tout = e.get("tokens_out", 0)
            lat = e.get("latency_ms", 0)
            provider = e.get("provider", "unknown")
            model = e.get("model", "unknown")

            total_cost += cost
            total_tokens_in += tin
            total_tokens_out += tout
            total_latency += lat
            if e.get("success", True):
                successes += 1
            else:
                errors += 1

            bp = by_provider[provider]
            bp["cost"] = bp.get("cost", 0) + cost
            bp["calls"] = bp.get("calls", 0) + 1
            bp["tokens_in"] = bp.get("tokens_in", 0) + tin
            bp["tokens_out"] = bp.get("tokens_out", 0) + tout

            bm = by_model[model]
            bm["cost"] = bm.get("cost", 0) + cost
            bm["calls"] = bm.get("calls", 0) + 1
            bm["tokens_in"] = bm.get("tokens_in", 0) + tin
            bm["tokens_out"] = bm.get("tokens_out", 0) + tout

        total = len(entries)
        return {
            "range_hours": range_hours,
            "total_cost": round(total_cost, 4),
            "total_calls": total,
            "total_tokens_in": total_tokens_in,
            "total_tokens_out": total_tokens_out,
            "success_rate": round(successes / total, 4) if total else 0,
            "avg_latency_ms": round(total_latency / total, 1) if total else 0,
            "error_count": errors,
            "by_provider": {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in by_provider.items()},
            "by_model": {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in by_model.items()},
        }

    def get_timeseries(self, range_hours: int = 24, granularity: str = "hourly",
                       group_by: str = "provider", provider: Optional[str] = None,
                       model: Optional[str] = None) -> List[Dict]:
        """Time-bucketed series for charts."""
        entries = self._get_entries(range_hours)

        # Apply filters
        if provider:
            entries = [e for e in entries if e.get("provider", "") == provider]
        if model:
            entries = [e for e in entries if e.get("model", "") == model]

        # Bucket: (bucket_key, group_value) -> aggregated stats
        buckets: Dict[str, Dict[str, Dict]] = defaultdict(lambda: defaultdict(lambda: {
            "calls": 0, "tokens_in": 0, "tokens_out": 0,
            "cost_usd": 0.0, "errors": 0, "total_latency": 0.0,
        }))

        for e in entries:
            ts = e.get("timestamp", "")
            bk = _bucket_key(ts, granularity)
            group_val = e.get(group_by, "unknown") if group_by in ("provider", "model", "task_type") else e.get("provider", "unknown")

            b = buckets[bk][group_val]
            b["calls"] += 1
            b["tokens_in"] += e.get("tokens_in", 0)
            b["tokens_out"] += e.get("tokens_out", 0)
            b["cost_usd"] += self._ensure_cost(e)
            if not e.get("success", True):
                b["errors"] += 1
            b["total_latency"] += e.get("latency_ms", 0)

        result = []
        for bk in sorted(buckets.keys()):
            for group_val, stats in buckets[bk].items():
                calls = stats["calls"]
                result.append({
                    "bucket": bk,
                    group_by: group_val,
                    "calls": calls,
                    "tokens_in": stats["tokens_in"],
                    "tokens_out": stats["tokens_out"],
                    "cost_usd": round(stats["cost_usd"], 4),
                    "errors": stats["errors"],
                    "avg_latency_ms": round(stats["total_latency"] / calls, 1) if calls else 0,
                })

        return result

    def get_breakdown(self, range_hours: int = 24, dimension: str = "provider") -> List[Dict]:
        """Cost breakdown by dimension (provider or model)."""
        entries = self._get_entries(range_hours)
        if not entries:
            return []

        agg: Dict[str, Dict] = defaultdict(lambda: {
            "cost_usd": 0.0, "calls": 0, "tokens_total": 0,
        })
        total_cost = 0.0

        for e in entries:
            cost = self._ensure_cost(e)
            total_cost += cost
            key = e.get(dimension, "unknown") if dimension in ("provider", "model", "task_type") else e.get("provider", "unknown")
            a = agg[key]
            a["cost_usd"] += cost
            a["calls"] += 1
            a["tokens_total"] += e.get("tokens_in", 0) + e.get("tokens_out", 0)

        result = []
        for name, stats in agg.items():
            result.append({
                "name": name,
                "cost_usd": round(stats["cost_usd"], 4),
                "calls": stats["calls"],
                "tokens_total": stats["tokens_total"],
                "pct": round((stats["cost_usd"] / total_cost) * 100, 1) if total_cost else 0,
            })

        result.sort(key=lambda x: x["cost_usd"], reverse=True)
        return result

    # ---- Budget tracking ----

    def get_budget_status(self) -> Dict:
        """Returns budget status with % used for daily and monthly windows."""
        state = self._load_state()
        budget = state.get("budget", {})
        daily_limit = budget.get("daily_limit", 50.0)
        monthly_limit = budget.get("monthly_limit", 500.0)

        now = datetime.now(timezone.utc)
        # Daily: since midnight UTC
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        daily_since = midnight.isoformat()
        daily_entries = self._perf_log.query(last_n=50000, since=daily_since)
        daily_spent = sum(self._ensure_cost(e) for e in daily_entries)

        # Monthly: since 1st of month UTC
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_since = month_start.isoformat()
        monthly_entries = self._perf_log.query(last_n=50000, since=monthly_since)
        monthly_spent = sum(self._ensure_cost(e) for e in monthly_entries)

        # By provider for today
        by_provider: Dict[str, float] = defaultdict(float)
        for e in daily_entries:
            by_provider[e.get("provider", "unknown")] += self._ensure_cost(e)

        return {
            "daily_limit": daily_limit,
            "monthly_limit": monthly_limit,
            "daily_spent": round(daily_spent, 4),
            "monthly_spent": round(monthly_spent, 4),
            "daily_pct": round((daily_spent / daily_limit) * 100, 1) if daily_limit else 0,
            "monthly_pct": round((monthly_spent / monthly_limit) * 100, 1) if monthly_limit else 0,
            "by_provider": {k: round(v, 4) for k, v in sorted(by_provider.items(), key=lambda x: -x[1])},
            "per_provider_limits": budget.get("per_provider_limits", {}),
        }

    def update_budget_limits(self, daily_limit: Optional[float] = None,
                             monthly_limit: Optional[float] = None,
                             per_provider_limits: Optional[Dict[str, float]] = None) -> Dict:
        """Persist new budget limits."""
        with self._lock:
            state = self._load_state()
            budget = state.setdefault("budget", {})
            if daily_limit is not None:
                budget["daily_limit"] = daily_limit
            if monthly_limit is not None:
                budget["monthly_limit"] = monthly_limit
            if per_provider_limits is not None:
                budget["per_provider_limits"] = per_provider_limits
            self._save_state()
        return self.get_budget_status()

    # ---- Alert rules ----

    def get_alert_rules(self) -> List[Dict]:
        state = self._load_state()
        return state.get("alert_rules", [])

    def save_alert_rule(self, rule: Dict) -> Dict:
        """Add or update an alert rule."""
        with self._lock:
            state = self._load_state()
            rules = state.setdefault("alert_rules", [])

            rule_id = rule.get("id")
            if not rule_id:
                rule["id"] = f"alert_{uuid.uuid4().hex[:8]}"

            # Update existing or append new
            found = False
            for i, existing in enumerate(rules):
                if existing.get("id") == rule.get("id"):
                    rules[i] = rule
                    found = True
                    break
            if not found:
                rules.append(rule)

            self._save_state()
        return rule

    def delete_alert_rule(self, rule_id: str) -> bool:
        with self._lock:
            state = self._load_state()
            rules = state.get("alert_rules", [])
            before = len(rules)
            state["alert_rules"] = [r for r in rules if r.get("id") != rule_id]
            self._save_state()
            return len(state["alert_rules"]) < before

    def check_alerts(self) -> List[Dict]:
        """Evaluate all enabled rules against current data.
        Returns list of triggered alerts (respecting cooldown)."""
        state = self._load_state()
        rules = state.get("alert_rules", [])
        triggered = []
        now = time.time()

        budget = self.get_budget_status()

        for rule in rules:
            if not rule.get("enabled", True):
                continue

            # Check cooldown
            last_triggered = rule.get("last_triggered")
            cooldown = rule.get("cooldown_minutes", 60) * 60
            if last_triggered and (now - last_triggered) < cooldown:
                continue

            # Determine current value based on window
            window = rule.get("window", "daily")
            metric = rule.get("metric", "cost_usd")

            if metric == "cost_usd":
                if window == "daily":
                    current_value = budget["daily_spent"]
                elif window == "monthly":
                    current_value = budget["monthly_spent"]
                else:
                    # Hourly: get last hour summary
                    summary = self.get_summary(range_hours=1)
                    current_value = summary["total_cost"]
            elif metric == "calls":
                summary = self.get_summary(range_hours={"hourly": 1, "daily": 24, "monthly": 720}.get(window, 24))
                current_value = summary["total_calls"]
            elif metric == "tokens":
                summary = self.get_summary(range_hours={"hourly": 1, "daily": 24, "monthly": 720}.get(window, 24))
                current_value = summary["total_tokens_in"] + summary["total_tokens_out"]
            else:
                continue

            # Optional dimension filter
            dimension = rule.get("dimension")
            dim_value = rule.get("dimension_value")
            if dimension and dim_value:
                breakdown = self.get_breakdown(
                    range_hours={"hourly": 1, "daily": 24, "monthly": 720}.get(window, 24),
                    dimension=dimension,
                )
                match = next((b for b in breakdown if b["name"] == dim_value), None)
                if match:
                    if metric == "cost_usd":
                        current_value = match["cost_usd"]
                    elif metric == "calls":
                        current_value = match["calls"]
                    elif metric == "tokens":
                        current_value = match["tokens_total"]
                else:
                    continue

            threshold = rule.get("threshold", 0)
            condition = rule.get("condition", ">=")

            tripped = False
            if condition == ">=" and current_value >= threshold:
                tripped = True
            elif condition == ">" and current_value > threshold:
                tripped = True
            elif condition == "==" and current_value == threshold:
                tripped = True

            if tripped:
                # Mark as triggered
                rule["last_triggered"] = now
                triggered.append({
                    "rule_id": rule["id"],
                    "rule_name": rule.get("name", rule["id"]),
                    "metric": metric,
                    "threshold": threshold,
                    "current_value": round(current_value, 4) if isinstance(current_value, float) else current_value,
                    "window": window,
                    "condition": condition,
                    "triggered_at": now,
                })

        # Save updated trigger timestamps
        if triggered:
            self._save_state()

        return triggered

    # ---- Export ----

    def export_data(self, range_hours: int = 168, fmt: str = "json",
                    group_by: str = "provider") -> Any:
        """Export aggregated data as JSON list or CSV string."""
        ts = self.get_timeseries(range_hours=range_hours, granularity="hourly", group_by=group_by)

        if fmt == "csv":
            if not ts:
                return "bucket,group,calls,tokens_in,tokens_out,cost_usd,errors,avg_latency_ms\n"
            lines = ["bucket,group,calls,tokens_in,tokens_out,cost_usd,errors,avg_latency_ms"]
            for row in ts:
                group_val = row.get(group_by, row.get("provider", ""))
                lines.append(
                    f"{row['bucket']},{group_val},{row['calls']},"
                    f"{row['tokens_in']},{row['tokens_out']},"
                    f"{row['cost_usd']},{row['errors']},{row['avg_latency_ms']}"
                )
            return "\n".join(lines)

        return ts

    def invalidate_cache(self):
        """Clear cached entries."""
        self._cache.clear()
        self._cache_ts.clear()


# Singleton
_aggregator: Optional[MeterAggregator] = None


def get_meter_aggregator() -> MeterAggregator:
    global _aggregator
    if _aggregator is None:
        _aggregator = MeterAggregator()
    return _aggregator
