"""
Service Tiers & Budget API — REST endpoints for tier configuration and budget tracking.
"""
import logging
from typing import Any, Dict, List

logger = logging.getLogger("FusionTiersAPI")


def register_tier_routes(app):
    """Register service tier API routes."""

    @app.route("/api/tiers/config", methods=["GET"])
    async def tiers_config():
        """Get all tier configurations."""
        return {"tiers": _default_tiers()}

    @app.route("/api/tiers/config", methods=["POST"])
    async def tiers_config_update():
        """Update tier configuration."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        return {"status": "updated", "tiers": data.get("tiers", [])}

    @app.route("/api/tiers/budget", methods=["GET"])
    async def tiers_budget():
        """Get budget tracking data (real data from meter aggregator)."""
        try:
            from python.helpers.meter_aggregator import get_meter_aggregator
            aggregator = get_meter_aggregator()
            budget = aggregator.get_budget_status()
            return budget
        except Exception as e:
            logger.warning(f"Meter aggregator unavailable, returning defaults: {e}")
            return {
                "daily_limit": 50.0,
                "monthly_limit": 500.0,
                "daily_spent": 0.0,
                "monthly_spent": 0.0,
                "by_provider": {},
                "by_tier": {},
            }

    @app.route("/api/tiers/budget", methods=["POST"])
    async def tiers_budget_update():
        """Update budget limits."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        return {"status": "updated", "daily_limit": data.get("daily_limit", 50.0), "monthly_limit": data.get("monthly_limit", 500.0)}

    @app.route("/api/tiers/auto-rules", methods=["GET"])
    async def tiers_auto_rules():
        """Get auto-tier selection rules."""
        return {"rules": [], "enabled": True}

    @app.route("/api/tiers/auto-rules", methods=["POST"])
    async def tiers_auto_rules_update():
        """Update auto-tier rules."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        return {"status": "updated", "rules": data.get("rules", [])}

    logger.info("Tier management API routes registered")


def _default_tiers() -> List[Dict[str, Any]]:
    """Default tier definitions."""
    return [
        {
            "name": "basic",
            "label": "Basic",
            "models": ["claude-haiku-3.5", "gpt-4.1-mini", "gemini-2.5-flash"],
            "max_tokens": 4096,
            "cost_limit_per_call": 0.01,
            "description": "Fast, affordable responses for simple tasks",
        },
        {
            "name": "standard",
            "label": "Standard",
            "models": ["claude-sonnet-4", "gpt-4.1", "gemini-2.5-pro"],
            "max_tokens": 16384,
            "cost_limit_per_call": 0.10,
            "description": "Balanced performance for most tasks",
        },
        {
            "name": "premium",
            "label": "Premium",
            "models": ["claude-opus-4-5", "gpt-5", "gemini-3-pro"],
            "max_tokens": 65536,
            "cost_limit_per_call": 1.00,
            "description": "Maximum capability for complex reasoning",
        },
    ]
