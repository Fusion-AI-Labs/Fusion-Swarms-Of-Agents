"""
Cortex Dashboard API v1.

Provides REST endpoints for Cortex monitoring dashboards:
- GET /v1/cortex/dashboard - Overall health, cost, performance
- GET /v1/cortex/pyramids - Per-pyramid statistics
- GET /v1/cortex/models - Model performance leaderboard
- GET /v1/cortex/costs - Cost breakdown with time ranges

Phase 1: Core Cortex Hardening
Implementation Book Reference: Chapter 5
"""

from flask import jsonify, request, session
from datetime import datetime, timedelta, UTC
from functools import wraps
from collections import defaultdict
import logging
import os

from python.helpers.cortex.registry import ModelCapabilityRegistry as CapabilityRegistry
from python.helpers.cortex.cost_tracker import CostTracker
from python.helpers import login

# Optional provider health import
try:
    from python.helpers.cortex.provider_health import ProviderHealthMonitor
except ImportError:
    ProviderHealthMonitor = None

logger = logging.getLogger(__name__)


# ============================================================================
# AUTHORIZATION (API-002 Requirement)
# ============================================================================

def _get_api_keys() -> set[str]:
    raw = os.environ.get("CORTEX_API_KEYS", "")
    return {key.strip() for key in raw.split(",") if key.strip()}


def require_auth(f):
    """
    Authorization decorator for Cortex dashboard endpoints.

    Checks for valid authorization via:
    1. Session-based auth (WebUI)
    2. API key header (external clients)

    Returns 401 if not authorized.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_pass_hash = login.get_credentials_hash()
        if not user_pass_hash:
            return f(*args, **kwargs)

        # Session-based auth (WebUI users)
        if session.get("authentication") == user_pass_hash:
            return f(*args, **kwargs)

        # API key header (external clients)
        valid_keys = _get_api_keys()
        if valid_keys:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                api_key = auth_header[7:].strip()
                if api_key in valid_keys:
                    return f(*args, **kwargs)

            api_key = request.headers.get("X-API-Key", "").strip()
            if api_key and api_key in valid_keys:
                return f(*args, **kwargs)

        return jsonify({"error": "Unauthorized", "code": "AUTH_REQUIRED"}), 401

    return decorated_function


# ============================================================================
# TIME RANGE UTILITIES
# ============================================================================

def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        cleaned = value.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        if cleaned.isdigit():
            return datetime.fromtimestamp(int(cleaned), tz=UTC)
        parsed = datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    except Exception:
        return None


def _parse_period_args(default_days: int = 1) -> tuple[datetime, datetime, int]:
    days = request.args.get("days", type=int)
    start_raw = request.args.get("start")
    end_raw = request.args.get("end")

    now = datetime.now(UTC)
    end_dt = _parse_datetime(end_raw) or now
    start_dt = _parse_datetime(start_raw)

    if start_dt is None:
        days = days if days and days > 0 else default_days
        start_dt = end_dt - timedelta(days=days)

    delta_days = max(1, int((end_dt - start_dt).total_seconds() // 86400) or 1)
    return start_dt, end_dt, (days if days and days > 0 else delta_days)


def _filter_entries(cost_tracker: CostTracker, start_dt: datetime, end_dt: datetime):
    with cost_tracker.lock:
        return [
            entry for entry in cost_tracker.entries
            if start_dt <= entry.timestamp <= end_dt
        ]


def _average_latency_ms(entries) -> float:
    durations = [entry.call_duration_ms for entry in entries if entry.call_duration_ms]
    if not durations:
        return 0.0
    return sum(durations) / len(durations)

# ============================================================================
# ROUTE REGISTRATION
# ============================================================================

def register_cortex_dashboard_routes(app):
    """
    Register Cortex dashboard routes with Flask app.

    Parameters
    ----------
    app : flask.Flask
        Flask application instance.
    """

    # ========================================================================
    # API-002: Dashboard Overview Endpoint
    # ========================================================================
    
    @app.route("/v1/cortex/dashboard", methods=["GET"])
    @require_auth
    def cortex_dashboard_overview():
        """
        Get overall Cortex health and statistics.

        Returns
        -------
        flask.Response
            JSON response with:
            - overall_health: Health score 0-100
            - total_calls: Number of LLM calls today
            - total_calls_today: Number of LLM calls today
            - total_cost: Total cost in USD today
            - total_cost_today: Total cost in USD today
            - average_cost_per_call: Avg cost per call
            - avg_latency_ms: Average latency in milliseconds
            - success_rate: Success rate 0-1
            - timestamp: ISO timestamp
        """
        try:
            registry = CapabilityRegistry()
            cost_tracker = CostTracker.get_instance()
            start_dt, end_dt, days = _parse_period_args(default_days=1)

            # Get today's summary
            now = datetime.now(UTC)
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            summary = cost_tracker.get_summary(period_start=today_start, period_end=now)

            # Calculate success rate from registry (average compliance)
            registry_export = registry.export_registry()
            profiles_data = registry_export.get("profiles", {})

            if profiles_data:
                # Calculate average compliance from all profiles
                compliances = [p["format_compliance"] for p in profiles_data.values()]
                avg_compliance = sum(compliances) / len(compliances) if compliances else 1.0
            else:
                avg_compliance = 1.0

            # Calculate average latency from cost tracker entries (API-002 enhancement)
            today_entries = _filter_entries(cost_tracker, today_start, now)
            avg_latency_ms = _average_latency_ms(today_entries)

            return jsonify({
                "overall_health": avg_compliance * 100,
                "total_calls": summary.total_calls,
                "total_calls_today": summary.total_calls,
                "total_cost": summary.total_cost,
                "total_cost_today": summary.total_cost,
                "average_cost_per_call": summary.average_cost_per_call,
                "avg_latency_ms": round(avg_latency_ms, 2),
                "average_latency_ms": round(avg_latency_ms, 2),
                "success_rate": avg_compliance,
                "timestamp": now.isoformat(),
                "period_start": today_start.isoformat(),
                "period_end": now.isoformat(),
            })

        except Exception as e:
            logger.error(f"Dashboard API error: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    # ========================================================================
    # API-003: Pyramid Stats Endpoint
    # ========================================================================
    
    @app.route("/v1/cortex/pyramids", methods=["GET"])
    @require_auth
    def cortex_pyramids():
        """
        Get per-pyramid statistics.

        Query Parameters
        ----------------
        days : int
            Number of days to query (default: 1)
        start : str
            Optional ISO timestamp or epoch seconds (overrides days).
        end : str
            Optional ISO timestamp or epoch seconds (overrides days).
        page : int
            Page number (default: 1)
        per_page : int
            Items per page (default: 10)

        Returns
        -------
        flask.Response
            JSON response with:
            - pyramids: List of pyramid stats
            - total_pyramids: Total pyramid count
            - page: Current page
            - per_page: Items per page
            - period_days: Number of days in period
            - period_start: ISO timestamp
            - period_end: ISO timestamp
        """
        try:
            cost_tracker = CostTracker.get_instance()
            start_dt, end_dt, days = _parse_period_args(default_days=1)

            # Get pagination params
            page = int(request.args.get("page", 1))
            per_page = int(request.args.get("per_page", 10))

            entries = _filter_entries(cost_tracker, start_dt, end_dt)

            # Get unique pyramid IDs from cost tracker
            pyramid_ids = list(set(
                e.pyramid_id for e in entries if e.pyramid_id
            ))

            # Paginate
            start = (page - 1) * per_page
            end = start + per_page
            page_pyramid_ids = pyramid_ids[start:end]

            # Build response with model_usage (API-003 enhancement)
            pyramids = []
            for pid in page_pyramid_ids:
                # Count unique agents and model usage in pyramid
                pyramid_entries = [
                    e for e in entries
                    if e.pyramid_id == pid
                ]
                agent_numbers = set(e.agent_number for e in pyramid_entries)
                calls_today = len(pyramid_entries)

                # Model usage aggregation (API-003 enhancement)
                model_usage = defaultdict(int)
                total_cost = 0.0
                for e in pyramid_entries:
                    model_usage[e.model_name] += 1
                    total_cost += e.cost_usd

                # Calculate avg latency for this pyramid
                avg_latency = _average_latency_ms(pyramid_entries)

                pyramids.append({
                    "pyramid_id": pid,
                    "total_cost": total_cost,
                    "total_cost_today": total_cost,
                    "agent_count": len(agent_numbers),
                    "calls_today": calls_today,
                    "model_usage": dict(model_usage),
                    "avg_latency_ms": round(avg_latency, 2)
                })

            return jsonify({
                "pyramids": pyramids,
                "total_pyramids": len(pyramid_ids),
                "page": page,
                "per_page": per_page,
                "period_days": days,
                "period_start": start_dt.isoformat(),
                "period_end": end_dt.isoformat(),
            })

        except Exception as e:
            logger.error(f"Pyramids API error: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    # ========================================================================
    # API-004: Model Leaderboard Endpoint
    # ========================================================================
    
    @app.route("/v1/cortex/models", methods=["GET"])
    @require_auth
    def cortex_models():
        """
        Get model performance leaderboard.

        Query Parameters
        ----------------
        sort_by : str
            Sort field: "compliance", "cost", "cost_efficiency", "latency"

        Returns
        -------
        flask.Response
            JSON response with:
            - models: List of model performance data
        """
        try:
            registry = CapabilityRegistry()
            cost_tracker = CostTracker.get_instance()
            sort_by = request.args.get("sort_by", "compliance")

            # Build model list from registry export
            registry_export = registry.export_registry()
            profiles_data = registry_export.get("profiles", {})

            # Calculate latency stats from cost tracker (API-004 enhancement)
            model_latencies = defaultdict(list)
            with cost_tracker.lock:
                for entry in cost_tracker.entries:
                    model_latencies[entry.model_name].append(entry.call_duration_ms)

            models = []
            for model_key, profile_data in profiles_data.items():
                model_name = profile_data.get("model", model_key)
                
                # Get latency stats for this model
                latencies = model_latencies.get(model_name, [])
                if latencies:
                    avg_latency = sum(latencies) / len(latencies)
                    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) > 1 else avg_latency
                else:
                    avg_latency = 0.0
                    p95_latency = 0.0
                    if ProviderHealthMonitor is not None:
                        try:
                            monitor = ProviderHealthMonitor.get_instance()
                            provider = model_name.split("/", 1)[0]
                            avg_latency = monitor.get_average_latency(provider)
                            p95_latency = monitor.get_p99_latency(provider)
                        except Exception:
                            pass

                models.append({
                    "model_name": model_name,
                    "tier": profile_data.get("tier", "unknown"),
                    "compliance_rate": profile_data.get("format_compliance", 0.0),
                    "average_cost": profile_data.get("average_cost", 0.0),
                    "total_calls": profile_data.get("total_attempts", 0),
                    "avg_latency_ms": round(avg_latency, 2),
                    "p95_latency_ms": round(p95_latency, 2)
                })

            # Sort by requested field
            if sort_by in ("compliance", "format_compliance"):
                models.sort(key=lambda x: x["compliance_rate"], reverse=True)
            elif sort_by in ("cost", "cost_efficiency"):
                models.sort(key=lambda x: x["average_cost"])
            elif sort_by == "latency":
                models.sort(key=lambda x: x["avg_latency_ms"])

            return jsonify({"models": models})

        except Exception as e:
            logger.error(f"Models API error: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    # ========================================================================
    # API-005: Cost Breakdown Endpoint
    # ========================================================================
    
    @app.route("/v1/cortex/costs", methods=["GET"])
    @require_auth
    def cortex_costs():
        """
        Get cost breakdown by rank, model, or pyramid.

        Query Parameters
        ----------------
        days : int
            Number of days to query (default: 1)
        start : str
            Optional ISO timestamp or epoch seconds (overrides days).
        end : str
            Optional ISO timestamp or epoch seconds (overrides days).
        group_by : str
            Grouping: "rank", "model", "pyramid" (default: rank)

        Returns
        -------
        flask.Response
            JSON response with:
            - breakdown: Cost breakdown by group
            - total_cost: Total cost for period
            - period_days: Number of days queried
            - period_start: ISO timestamp
            - period_end: ISO timestamp
            - daily_totals: Cost per day (API-005 enhancement)
            - weekly_total: Last 7 days total
            - monthly_total: Last 30 days total
        """
        try:
            cost_tracker = CostTracker.get_instance()
            start_dt, end_dt, days = _parse_period_args(default_days=1)
            group_by = request.args.get("group_by", "rank")

            # Get summary for period
            summary = cost_tracker.get_summary(period_start=start_dt, period_end=end_dt)

            # Build breakdown based on group_by parameter
            breakdown = {}
            entries = _filter_entries(cost_tracker, start_dt, end_dt)

            if group_by == "rank":
                # Group by agent rank (R0-R5)
                for rank in range(6):
                    breakdown[f"R{rank}"] = sum(
                        entry.cost_usd for entry in entries if entry.agent_rank == rank
                    )

            elif group_by == "model":
                # Group by model name
                for entry in entries:
                    breakdown[entry.model_name] = breakdown.get(entry.model_name, 0.0) + entry.cost_usd

            elif group_by == "pyramid":
                # Group by pyramid ID
                for entry in entries:
                    if not entry.pyramid_id:
                        continue
                    breakdown[entry.pyramid_id] = breakdown.get(entry.pyramid_id, 0.0) + entry.cost_usd

            # API-005 Enhancement: Daily, weekly, monthly totals
            daily_totals = cost_tracker.get_daily_costs(days=max(days, 7))
            
            # Calculate weekly total (last 7 days)
            weekly_start = datetime.now(UTC) - timedelta(days=7)
            weekly_summary = cost_tracker.get_summary(period_start=weekly_start)
            weekly_total = weekly_summary.total_cost
            
            # Calculate monthly total (last 30 days)
            monthly_start = datetime.now(UTC) - timedelta(days=30)
            monthly_summary = cost_tracker.get_summary(period_start=monthly_start)
            monthly_total = monthly_summary.total_cost

            return jsonify({
                "breakdown": breakdown,
                "total_cost": float(summary.total_cost),
                "period_days": days,
                "period_start": start_dt.isoformat(),
                "period_end": end_dt.isoformat(),
                "daily_totals": daily_totals,
                "weekly_total": float(weekly_total),
                "monthly_total": float(monthly_total)
            })

        except Exception as e:
            logger.error(f"Costs API error: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500

    logger.info("Cortex dashboard routes registered")
