"""
OpenClaw Gateway V1 API -- REST endpoints for the OpenClaw WebSocket gateway.

Wires the OpenClaw gateway to the dashboard with routes for channels, nodes,
sessions, routing, agents, DM policy, and event log.

Uses the register_openclaw_gateway_routes(app) pattern consistent with
other Fusion Swarms route modules (e.g. workflows_v1.py).
"""

import json
import logging
from typing import Dict

logger = logging.getLogger("FusionOpenClawGatewayV1")


def register_openclaw_gateway_routes(app):
    """Register all OpenClaw gateway API routes on the Flask app."""

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/status", methods=["GET"])
    async def openclaw_gw_status():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        return gw.get_status()

    @app.route("/api/openclaw-gateway/events", methods=["GET"])
    async def openclaw_gw_events():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        limit = int(request.args.get("limit", "50"))
        return {"ok": True, "events": gw.get_event_log(limit)}

    # ------------------------------------------------------------------
    # Channels
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/channels", methods=["GET"])
    async def openclaw_gw_list_channels():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        channels = gw.list_channels()
        return {"ok": True, "channels": channels, "count": len(channels)}

    @app.route("/api/openclaw-gateway/channels/<channel_name>/status", methods=["GET"])
    async def openclaw_gw_channel_status(channel_name):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        status = gw.get_channel_status(channel_name)
        if status is None:
            return {"ok": False, "error": f"Unknown channel: {channel_name}"}, 404
        return {"ok": True, "channel": status}

    @app.route("/api/openclaw-gateway/channels/<channel_name>/connect", methods=["POST"])
    async def openclaw_gw_connect_channel(channel_name):
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        config = data.get("config", {})
        result = gw.connect_channel(channel_name, config)
        return {"ok": True, "channel": result}

    @app.route("/api/openclaw-gateway/channels/<channel_name>/disconnect", methods=["POST"])
    async def openclaw_gw_disconnect_channel(channel_name):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.disconnect_channel(channel_name)
        if result.get("error"):
            return {"ok": False, "error": result["error"]}, 404
        return {"ok": True, "channel": result}

    # ------------------------------------------------------------------
    # Nodes
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/nodes", methods=["GET"])
    async def openclaw_gw_list_nodes():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        nodes = gw.list_nodes()
        return {"ok": True, "nodes": nodes, "count": len(nodes)}

    @app.route("/api/openclaw-gateway/nodes", methods=["POST"])
    async def openclaw_gw_register_node():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        import uuid

        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        node_id = data.get("id", str(uuid.uuid4()))
        name = data.get("name", "")
        if not name:
            return {"ok": False, "error": "Missing required field: name"}, 400

        role = data.get("role", "node")
        capabilities = data.get("capabilities", [])
        result = gw.register_node(node_id, name, role, capabilities)
        return {"ok": True, "node": result}, 201

    @app.route("/api/openclaw-gateway/nodes/<node_id>", methods=["DELETE"])
    async def openclaw_gw_remove_node(node_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.remove_node(node_id)
        if not result.get("ok"):
            return result, 404
        return result

    @app.route("/api/openclaw-gateway/nodes/<node_id>/status", methods=["POST"])
    async def openclaw_gw_update_node_status(node_id):
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        status = data.get("status", "")
        if not status:
            return {"ok": False, "error": "Missing required field: status"}, 400
        result = gw.update_node_status(node_id, status)
        if not result.get("ok"):
            return result, 404
        return result

    @app.route("/api/openclaw-gateway/nodes/<node_id>/pairing-code", methods=["POST"])
    async def openclaw_gw_generate_pairing_code(node_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.generate_pairing_code(node_id)
        if not result.get("ok"):
            return result, 404
        return result

    @app.route("/api/openclaw-gateway/pair", methods=["POST"])
    async def openclaw_gw_pair_node():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        code = data.get("code", "")
        if not code:
            return {"ok": False, "error": "Missing required field: code"}, 400
        result = gw.pair_node(code)
        if not result.get("ok"):
            return result, 400
        return result

    # ------------------------------------------------------------------
    # Agents
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/agents", methods=["GET"])
    async def openclaw_gw_list_agents():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        agents = gw.list_agents()
        return {"ok": True, "agents": agents, "count": len(agents)}

    @app.route("/api/openclaw-gateway/agents", methods=["POST"])
    async def openclaw_gw_register_agent():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        import uuid

        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        agent_id = data.get("id", str(uuid.uuid4()))
        name = data.get("name", "")
        if not name:
            return {"ok": False, "error": "Missing required field: name"}, 400

        channels = data.get("channels", [])
        identity = data.get("identity", "")
        capabilities = data.get("capabilities", [])
        result = gw.register_agent(agent_id, name, channels, identity, capabilities)
        return {"ok": True, "agent": result}, 201

    @app.route("/api/openclaw-gateway/agents/<agent_id>", methods=["GET"])
    async def openclaw_gw_get_agent(agent_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        agent = gw.get_agent(agent_id)
        if agent is None:
            return {"ok": False, "error": f"Agent {agent_id} not found"}, 404
        return {"ok": True, "agent": agent}

    @app.route("/api/openclaw-gateway/agents/<agent_id>", methods=["DELETE"])
    async def openclaw_gw_unregister_agent(agent_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.unregister_agent(agent_id)
        if not result.get("ok"):
            return result, 404
        return result

    # ------------------------------------------------------------------
    # Sessions
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/sessions", methods=["GET"])
    async def openclaw_gw_list_sessions():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        channel = request.args.get("channel")
        agent_id = request.args.get("agent_id")
        sessions = gw.list_sessions(channel, agent_id)
        return {"ok": True, "sessions": sessions, "count": len(sessions)}

    @app.route("/api/openclaw-gateway/sessions", methods=["POST"])
    async def openclaw_gw_create_session():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        agent_id = data.get("agent_id", "")
        channel = data.get("channel", "")
        peer = data.get("peer", "")
        if not agent_id or not channel or not peer:
            return {"ok": False, "error": "Missing required fields: agent_id, channel, peer"}, 400
        metadata = data.get("metadata", {})
        result = gw.create_session(agent_id, channel, peer, metadata)
        if not result.get("ok"):
            return result, 400
        return result, 201

    @app.route("/api/openclaw-gateway/sessions/<session_id>", methods=["GET"])
    async def openclaw_gw_get_session(session_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        session = gw.get_session(session_id)
        if session is None:
            return {"ok": False, "error": f"Session {session_id} not found"}, 404
        return {"ok": True, "session": session}

    @app.route("/api/openclaw-gateway/sessions/<session_id>", methods=["DELETE"])
    async def openclaw_gw_close_session(session_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.close_session(session_id)
        if not result.get("ok"):
            return result, 404
        return result

    # ------------------------------------------------------------------
    # Routing
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/routing", methods=["GET"])
    async def openclaw_gw_list_routing():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        rules = gw.list_routing_rules()
        return {"ok": True, "rules": rules, "count": len(rules)}

    @app.route("/api/openclaw-gateway/routing", methods=["POST"])
    async def openclaw_gw_add_routing_rule():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        channel = data.get("channel", "")
        msg_type = data.get("type", "dm")
        agent_id = data.get("agent_id", "")
        if not channel or not agent_id:
            return {"ok": False, "error": "Missing required fields: channel, agent_id"}, 400
        priority = data.get("priority", 0)
        filter_pattern = data.get("filter_pattern")
        result = gw.add_routing_rule(channel, msg_type, agent_id, priority, filter_pattern)
        return result, 201

    @app.route("/api/openclaw-gateway/routing/bulk", methods=["PUT"])
    async def openclaw_gw_set_routing_rules():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        rules = data.get("rules", [])
        if not isinstance(rules, list):
            return {"ok": False, "error": "rules must be a list"}, 400
        result = gw.set_routing_rules(rules)
        return result

    @app.route("/api/openclaw-gateway/routing/<rule_id>", methods=["DELETE"])
    async def openclaw_gw_remove_routing_rule(rule_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.remove_routing_rule(rule_id)
        if not result.get("ok"):
            return result, 404
        return result

    # ------------------------------------------------------------------
    # Message routing
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/route", methods=["POST"])
    async def openclaw_gw_route_message():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        channel = data.get("channel", "")
        peer = data.get("peer", "")
        text = data.get("text", "")
        msg_type = data.get("type", "dm")
        if not channel or not peer or not text:
            return {"ok": False, "error": "Missing required fields: channel, peer, text"}, 400
        attachments = data.get("attachments", [])
        metadata = data.get("metadata", {})
        result = await gw.route_message(channel, peer, text, msg_type, attachments, metadata)
        if not result.get("ok"):
            status = 403 if "policy" in result else 404
            return result, status
        return result

    # ------------------------------------------------------------------
    # DM Policy
    # ------------------------------------------------------------------

    @app.route("/api/openclaw-gateway/dm-policy", methods=["GET"])
    async def openclaw_gw_get_dm_policy():
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        return {
            "ok": True,
            "policy": gw.dm_policy,
            "allowlist": gw.get_allowlist(),
            "allowlist_size": len(gw.dm_allowlist),
        }

    @app.route("/api/openclaw-gateway/dm-policy", methods=["POST"])
    async def openclaw_gw_set_dm_policy():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        policy = data.get("policy", "")
        if not policy:
            return {"ok": False, "error": "Missing required field: policy"}, 400
        result = gw.set_dm_policy(policy)
        if not result.get("ok"):
            return result, 400
        return result

    @app.route("/api/openclaw-gateway/dm-policy/allowlist", methods=["POST"])
    async def openclaw_gw_add_allowlist():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        peer_id = data.get("peer_id", "")
        if not peer_id:
            return {"ok": False, "error": "Missing required field: peer_id"}, 400
        result = gw.add_to_allowlist(peer_id)
        return result

    @app.route("/api/openclaw-gateway/dm-policy/allowlist/<peer_id>", methods=["DELETE"])
    async def openclaw_gw_remove_allowlist(peer_id):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        result = gw.remove_from_allowlist(peer_id)
        return result

    # ------------------------------------------------------------------
    # Alias Routes for /api/gateway/ (WebUI compatibility)
    # ------------------------------------------------------------------

    @app.route("/api/gateway/channels", methods=["GET"])
    async def gateway_alias_list_channels():
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        channels = gw.list_channels()
        return {"ok": True, "channels": channels, "count": len(channels)}

    @app.route("/api/gateway/channels/<channel_name>/test", methods=["POST"])
    async def gateway_alias_test_channel(channel_name):
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        status = gw.get_channel_status(channel_name)
        if status is None:
            return {"ok": False, "error": f"Unknown channel: {channel_name}"}, 404
        return {"ok": True, "channel": status}

    @app.route("/api/gateway/channels/<channel_name>/config", methods=["POST"])
    async def gateway_alias_config_channel(channel_name):
        from flask import request
        from python.openclaw import get_openclaw_gateway
        gw = get_openclaw_gateway()
        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        config = data.get("config", {})
        result = gw.connect_channel(channel_name, config)
        return {"ok": True, "channel": result}
