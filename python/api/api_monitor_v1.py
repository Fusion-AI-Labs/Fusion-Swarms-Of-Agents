"""
External API Monitor API — REST endpoints for SigNoz-style API call monitoring.

Auto-discovered via register_api_monitor_routes(app) pattern.
Provides: domain overview, endpoint details, stats, timeseries, top errors.
"""

import logging
from typing import Any

logger = logging.getLogger("FusionAPIMonitorAPI")


def register_api_monitor_routes(app: Any):
    """Register external API monitoring routes."""
    from flask import jsonify, request
    from python.helpers.api_call_tracker import get_api_call_tracker

    def _range_hours(range_str: str) -> int:
        r = range_str.strip().lower()
        if r.endswith("d"):
            return int(r[:-1]) * 24
        if r.endswith("h"):
            return int(r[:-1])
        try:
            return int(r)
        except ValueError:
            return 24

    @app.route("/api/apimon/domains", methods=["GET"])
    def apimon_domains():
        """Domain overview — list all external API domains being called."""
        range_str = request.args.get("range", "24h")
        search = request.args.get("search", "")
        show_local = request.args.get("show_local", "true").lower() == "true"
        tracker = get_api_call_tracker()
        domains = tracker.get_domains(
            range_hours=_range_hours(range_str),
            search=search,
            show_local=show_local,
        )
        return jsonify({"domains": domains, "count": len(domains)})

    @app.route("/api/apimon/domains/<path:domain>/endpoints", methods=["GET"])
    def apimon_endpoints(domain):
        """List all endpoints for a specific domain."""
        range_str = request.args.get("range", "24h")
        tracker = get_api_call_tracker()
        endpoints = tracker.get_endpoints(domain, range_hours=_range_hours(range_str))
        return jsonify({"domain": domain, "endpoints": endpoints, "count": len(endpoints)})

    @app.route("/api/apimon/domains/<path:domain>/stats", methods=["GET"])
    def apimon_domain_stats(domain):
        """Aggregated stats for a domain (or specific endpoint via query param)."""
        range_str = request.args.get("range", "24h")
        endpoint = request.args.get("endpoint", "") or None
        tracker = get_api_call_tracker()
        stats = tracker.get_endpoint_stats(
            domain, endpoint=endpoint, range_hours=_range_hours(range_str)
        )
        return jsonify({"domain": domain, "endpoint": endpoint, "stats": stats})

    @app.route("/api/apimon/domains/<path:domain>/timeseries", methods=["GET"])
    def apimon_timeseries(domain):
        """Rate or latency over time for a domain/endpoint."""
        range_str = request.args.get("range", "24h")
        metric = request.args.get("metric", "rate")
        granularity = request.args.get("granularity", "hourly")
        endpoint = request.args.get("endpoint", "") or None
        tracker = get_api_call_tracker()
        data = tracker.get_timeseries(
            domain, endpoint=endpoint, range_hours=_range_hours(range_str),
            metric=metric, granularity=granularity,
        )
        return jsonify({"domain": domain, "timeseries": data,
                        "metric": metric, "granularity": granularity})

    @app.route("/api/apimon/domains/<path:domain>/errors", methods=["GET"])
    def apimon_top_errors(domain):
        """Top errors for a domain."""
        range_str = request.args.get("range", "24h")
        limit = min(int(request.args.get("limit", "10")), 50)
        tracker = get_api_call_tracker()
        errors = tracker.get_top_errors(
            domain, range_hours=_range_hours(range_str), limit=limit
        )
        return jsonify({"domain": domain, "errors": errors, "count": len(errors)})

    @app.route("/api/apimon/domains/<path:domain>/status-codes", methods=["GET"])
    def apimon_status_codes(domain):
        """Status code distribution over time."""
        range_str = request.args.get("range", "24h")
        granularity = request.args.get("granularity", "hourly")
        endpoint = request.args.get("endpoint", "") or None
        tracker = get_api_call_tracker()
        data = tracker.get_status_timeseries(
            domain, endpoint=endpoint, range_hours=_range_hours(range_str),
            granularity=granularity,
        )
        return jsonify({"domain": domain, "timeseries": data, "granularity": granularity})

    @app.route("/api/apimon/summary", methods=["GET"])
    def apimon_summary():
        """Quick summary across all domains."""
        range_str = request.args.get("range", "24h")
        tracker = get_api_call_tracker()
        domains = tracker.get_domains(range_hours=_range_hours(range_str))
        total_calls = sum(d["total_calls"] for d in domains)
        total_errors = sum(d["total_calls"] * d["error_pct"] / 100 for d in domains)
        avg_latency = (
            sum(d["avg_latency_ms"] * d["total_calls"] for d in domains) / total_calls
            if total_calls else 0
        )
        return jsonify({
            "total_domains": len(domains),
            "total_calls": total_calls,
            "error_pct": round((total_errors / total_calls) * 100, 1) if total_calls else 0,
            "avg_latency_ms": round(avg_latency, 1),
            "domains": domains[:5],  # top 5
        })

    logger.info("External API Monitor routes registered")
