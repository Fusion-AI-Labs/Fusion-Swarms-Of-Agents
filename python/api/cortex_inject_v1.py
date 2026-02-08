"""
Cortex External Trigger API — REST endpoints for injecting tool calls from
outside the agent loop, and for querying cortex registry/stats.

Auto-discovered via register_cortex_inject_routes(app) pattern.

Endpoints:
  POST /v1/cortex/inject              — Queue a tool call for an agent
  GET  /v1/cortex/registry            — View all model capability profiles
  GET  /v1/cortex/registry/<model>    — View profile for specific model
  GET  /v1/cortex/stats               — Aggregated cortex statistics
"""

import logging
from typing import Any, Dict, List

logger = logging.getLogger("CortexAPI")

# Module-level injection queue — accessible from both API routes and extensions
# without needing Flask app context.
cortex_injection_queue: Dict[str, List[dict]] = {}


def register_cortex_inject_routes(app: Any):
    """Register cortex API routes."""
    from flask import jsonify, request
    from python.helpers.cortex.registry import get_registry
    from python.helpers.cortex.monitor import get_monitor

    _injection_queue = cortex_injection_queue

    @app.route("/v1/cortex/inject", methods=["POST"])
    def cortex_inject():
        """Queue a tool call for injection into an agent's next iteration.

        Body: {
            "tool_name": "response",
            "tool_args": {"text": "Hello from external"},
            "context_id": "optional-agent-context-id"
        }
        """
        data = request.get_json(force=True, silent=True) or {}
        tool_name = data.get("tool_name")
        if not tool_name:
            return jsonify({"error": "tool_name is required"}), 400

        tool_args = data.get("tool_args", {})
        context_id = data.get("context_id", "_default")

        injection = {
            "tool_name": tool_name,
            "tool_args": tool_args,
            "source": "external_api",
        }

        if context_id not in _injection_queue:
            _injection_queue[context_id] = []
        _injection_queue[context_id].append(injection)

        logger.info(f"Cortex injection queued: {tool_name} for context {context_id}")
        return jsonify({
            "status": "queued",
            "tool_name": tool_name,
            "context_id": context_id,
            "queue_depth": len(_injection_queue[context_id]),
        })

    @app.route("/v1/cortex/inject/pending", methods=["GET"])
    def cortex_inject_pending():
        """View pending injections."""
        context_id = request.args.get("context_id", "_default")
        pending = _injection_queue.get(context_id, [])
        return jsonify({
            "context_id": context_id,
            "pending": pending,
            "count": len(pending),
        })

    @app.route("/v1/cortex/inject/consume", methods=["POST"])
    def cortex_inject_consume():
        """Consume (pop) the next pending injection for a context.
        Used internally by the _15_cortex_process_injection extension.
        """
        data = request.get_json(force=True, silent=True) or {}
        context_id = data.get("context_id", "_default")
        queue = _injection_queue.get(context_id, [])
        if not queue:
            return jsonify({"injection": None})
        injection = queue.pop(0)
        return jsonify({"injection": injection})

    # --- Registry endpoints ---

    @app.route("/v1/cortex/registry", methods=["GET"])
    def cortex_registry_all():
        """View all model capability profiles."""
        registry = get_registry()
        return jsonify(registry.all_profiles())

    @app.route("/v1/cortex/registry/<path:model_name>", methods=["GET"])
    def cortex_registry_model(model_name: str):
        """View profile for a specific model."""
        registry = get_registry()
        profile = registry.get_profile(model_name)
        return jsonify(profile.to_dict())

    # --- Stats endpoint ---

    @app.route("/v1/cortex/stats", methods=["GET"])
    def cortex_stats():
        """Aggregated cortex statistics."""
        monitor = get_monitor()
        return jsonify(monitor.get_full_stats())

    logger.info("Cortex API routes registered")
