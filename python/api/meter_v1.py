"""
Meter API — REST endpoints for cost/usage metering, budget tracking, and alerts.

Auto-discovered via register_meter_routes(app) pattern.
"""

import logging
from typing import Any

logger = logging.getLogger("FusionMeterAPI")


def register_meter_routes(app: Any):
    """Register meter API routes."""
    from flask import jsonify, request
    from python.helpers.meter_aggregator import get_meter_aggregator, _parse_range

    @app.route("/api/meter/summary", methods=["GET"])
    def meter_summary():
        """Overall cost/usage summary."""
        range_str = request.args.get("range", "24h")
        range_hours = _parse_range(range_str)
        agg = get_meter_aggregator()
        return jsonify(agg.get_summary(range_hours))

    @app.route("/api/meter/timeseries", methods=["GET"])
    def meter_timeseries():
        """Time-bucketed data for charts."""
        range_str = request.args.get("range", "24h")
        granularity = request.args.get("granularity", "hourly")
        group_by = request.args.get("group_by", "provider")
        provider = request.args.get("provider", "") or None
        model = request.args.get("model", "") or None
        range_hours = _parse_range(range_str)
        agg = get_meter_aggregator()
        data = agg.get_timeseries(range_hours, granularity, group_by, provider, model)
        return jsonify({"timeseries": data, "range_hours": range_hours,
                        "granularity": granularity, "group_by": group_by})

    @app.route("/api/meter/breakdown", methods=["GET"])
    def meter_breakdown():
        """Cost breakdown by dimension."""
        range_str = request.args.get("range", "24h")
        dimension = request.args.get("dimension", "provider")
        range_hours = _parse_range(range_str)
        agg = get_meter_aggregator()
        data = agg.get_breakdown(range_hours, dimension)
        return jsonify({"breakdown": data, "dimension": dimension, "range_hours": range_hours})

    @app.route("/api/meter/budget", methods=["GET"])
    def meter_budget_get():
        """Get budget status."""
        agg = get_meter_aggregator()
        return jsonify(agg.get_budget_status())

    @app.route("/api/meter/budget", methods=["POST"])
    def meter_budget_update():
        """Update budget limits."""
        data = request.json or {}
        agg = get_meter_aggregator()
        result = agg.update_budget_limits(
            daily_limit=data.get("daily_limit"),
            monthly_limit=data.get("monthly_limit"),
            per_provider_limits=data.get("per_provider_limits"),
        )
        return jsonify(result)

    @app.route("/api/meter/alerts", methods=["GET"])
    def meter_alerts_list():
        """List alert rules."""
        agg = get_meter_aggregator()
        return jsonify({"alert_rules": agg.get_alert_rules()})

    @app.route("/api/meter/alerts", methods=["POST"])
    def meter_alerts_save():
        """Create or update an alert rule."""
        data = request.json or {}
        agg = get_meter_aggregator()
        rule = agg.save_alert_rule(data)
        return jsonify({"status": "saved", "rule": rule})

    @app.route("/api/meter/alerts/<rule_id>", methods=["DELETE"])
    def meter_alerts_delete(rule_id):
        """Delete an alert rule."""
        agg = get_meter_aggregator()
        deleted = agg.delete_alert_rule(rule_id)
        if deleted:
            return jsonify({"status": "deleted", "id": rule_id})
        return jsonify({"error": f"Rule {rule_id} not found"}), 404

    @app.route("/api/meter/alerts/check", methods=["GET"])
    def meter_alerts_check():
        """Check which alerts are currently triggered."""
        agg = get_meter_aggregator()
        triggered = agg.check_alerts()
        return jsonify({"triggered": triggered, "count": len(triggered)})

    @app.route("/api/meter/export", methods=["GET"])
    def meter_export():
        """Export aggregated data as JSON or CSV."""
        range_str = request.args.get("range", "7d")
        fmt = request.args.get("format", "json")
        group_by = request.args.get("group_by", "provider")
        range_hours = _parse_range(range_str)
        agg = get_meter_aggregator()
        data = agg.export_data(range_hours, fmt, group_by)

        if fmt == "csv":
            from flask import Response
            return Response(
                data,
                mimetype="text/csv",
                headers={"Content-Disposition": "attachment; filename=meter_export.csv"},
            )

        return jsonify({"data": data, "range_hours": range_hours, "format": fmt})

    logger.info("Meter API routes registered")
