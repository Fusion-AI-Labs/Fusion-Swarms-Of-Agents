"""
Companion Node API — REST endpoints for node pairing, management, and command relay.

Provides HTTP endpoints for pairing companion nodes, querying their capabilities,
sending commands, and monitoring health status.
"""

import logging
from typing import Any, Dict

logger = logging.getLogger("FusionNodeAPI")


def register_node_routes(app):
    """Register companion-node API routes."""

    from nodes.node_manager import NodeManager

    @app.route("/api/nodes", methods=["GET"])
    async def nodes_list():
        """List all registered companion nodes."""
        from flask import request
        include_offline = request.args.get("include_offline", "true").lower() == "true"
        nodes = NodeManager.list_nodes(include_offline=include_offline)
        return {"nodes": nodes, "count": len(nodes)}

    @app.route("/api/nodes/pair", methods=["POST"])
    async def nodes_pair():
        """Generate a pairing code for a new companion node."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        node_type = data.get("type", "headless")
        label = data.get("label", "")
        if node_type not in ("headless", "companion"):
            return {"error": "Invalid node type; must be 'headless' or 'companion'"}, 400
        result = NodeManager.generate_pairing_code(node_type=node_type, label=label)
        return result, 201

    @app.route("/api/nodes/pair/confirm", methods=["POST"])
    async def nodes_pair_confirm():
        """Confirm a pairing code and register the node."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        code = data.get("code", "")
        if not code:
            return {"error": "Missing 'code' field"}, 400
        capabilities = data.get("capabilities", [])
        metadata = data.get("metadata", {})
        result = NodeManager.confirm_pairing(
            code=code,
            capabilities=capabilities,
            metadata=metadata,
        )
        if "error" in result:
            return result, 400
        return result, 201

    @app.route("/api/nodes/<node_id>", methods=["GET"])
    async def nodes_get(node_id: str):
        """Get details for a specific companion node."""
        node = NodeManager.get_node(node_id)
        if node is None:
            return {"error": f"Node '{node_id}' not found"}, 404
        return {"node": node}

    @app.route("/api/nodes/<node_id>", methods=["DELETE"])
    async def nodes_delete(node_id: str):
        """Remove a companion node from the registry."""
        removed = NodeManager.remove_node(node_id)
        if not removed:
            return {"error": f"Node '{node_id}' not found"}, 404
        return {"status": "removed", "node_id": node_id}

    @app.route("/api/nodes/<node_id>/command", methods=["POST"])
    async def nodes_command(node_id: str):
        """Send a command to a companion node."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        capability = data.get("capability", "")
        if not capability:
            return {"error": "Missing 'capability' field"}, 400
        params = data.get("params", {})
        result = NodeManager.send_command(
            node_id=node_id,
            capability=capability,
            params=params,
        )
        if "error" in result:
            return result, 400
        return result

    @app.route("/api/nodes/<node_id>/capabilities", methods=["GET"])
    async def nodes_capabilities(node_id: str):
        """List capabilities for a specific companion node."""
        caps = NodeManager.get_capabilities(node_id)
        if caps is None:
            return {"error": f"Node '{node_id}' not found"}, 404
        return {"node_id": node_id, "capabilities": caps, "count": len(caps)}

    @app.route("/api/nodes/<node_id>/status", methods=["GET"])
    async def nodes_status(node_id: str):
        """Get health status for a specific companion node."""
        status = NodeManager.get_status(node_id)
        if status is None:
            return {"error": f"Node '{node_id}' not found"}, 404
        return status

    logger.info("Companion node API routes registered")
