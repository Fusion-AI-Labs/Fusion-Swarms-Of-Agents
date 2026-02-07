"""
GenUI API routes — /api/genui/*
Proxies to Rust GenUI engine and manages dashboard state.
"""

import time
import json
from flask import Flask, jsonify, request


def register_genui_routes(app: Flask):
    """Register all /api/genui/* routes."""

    @app.route("/api/genui/dashboards", methods=["GET"])
    def genui_dashboards():
        """List all active dashboards across agent contexts."""
        from agent import AgentContext
        dashboards = []
        for ctx in AgentContext.all():
            dash = ctx.root_agent.get_data("_genui_active_dashboard")
            if dash:
                dashboards.append({
                    "id": dash.get("id", ""),
                    "title": dash.get("title", "Untitled"),
                    "layout_strategy": dash.get("layout_strategy", ""),
                    "surface_count": len(dash.get("surfaces", [])),
                    "context_id": ctx.id,
                })
        return jsonify({"dashboards": dashboards, "timestamp": time.time()})

    @app.route("/api/genui/generate", methods=["POST"])
    def genui_generate():
        """Trigger dashboard generation (delegates to agent tool)."""
        data = request.get_json(silent=True) or {}
        content = data.get("content", "")
        if not content:
            return jsonify({"error": "content is required"}), 400

        # Proxy to Rust engine for analysis
        import aiohttp
        import asyncio

        async def _analyze():
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "http://127.0.0.1:37779/api/genui/analyze",
                    json={"content": content},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    return await resp.json()

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(_analyze())
            loop.close()
            return jsonify(result)
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/genui/components", methods=["GET"])
    def genui_components():
        """Return the component catalog from Rust engine."""
        import aiohttp
        import asyncio

        async def _fetch():
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "http://127.0.0.1:37779/api/genui/components",
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    return await resp.json()

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(_fetch())
            loop.close()
            return jsonify(result)
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/genui/surfaces/<dashboard_id>", methods=["GET"])
    def genui_surfaces(dashboard_id):
        """Get surfaces for a specific dashboard."""
        from agent import AgentContext
        for ctx in AgentContext.all():
            dash = ctx.root_agent.get_data("_genui_active_dashboard")
            if dash and dash.get("id") == dashboard_id:
                return jsonify({"surfaces": dash.get("surfaces", []), "zones": dash.get("zones", [])})
        return jsonify({"error": "Dashboard not found"}), 404

    @app.route("/api/genui/export/<dashboard_id>", methods=["GET"])
    def genui_export(dashboard_id):
        """Export full dashboard spec as JSON."""
        from agent import AgentContext
        for ctx in AgentContext.all():
            dash = ctx.root_agent.get_data("_genui_active_dashboard")
            if dash and dash.get("id") == dashboard_id:
                return jsonify(dash)
        return jsonify({"error": "Dashboard not found"}), 404
