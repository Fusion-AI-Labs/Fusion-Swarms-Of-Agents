"""
n8n AI Agent Patterns — Chat triggers, tools agents, approval gates,
guardrails, multi-agent orchestration, and MCP tool exposure.

Provides HTTP endpoints for managing n8n AI agent configurations,
chat trigger interactions, human-in-the-loop approval workflows,
guardrail rules, multi-agent orchestration pipelines, and MCP tool toggles.
"""

import logging
import time
import uuid
from typing import Any, Dict, List

logger = logging.getLogger("FusionN8nAgentAPI")

# In-memory storage (would be persisted in production)
_agents: Dict[str, Dict[str, Any]] = {
    "agent-default": {
        "id": "agent-default",
        "name": "General Assistant",
        "description": "Default n8n AI agent with chat trigger",
        "model": "gpt-4o",
        "system_prompt": "You are a helpful assistant connected to n8n workflows.",
        "tools": ["http_request", "code_execution", "slack_send"],
        "chat_trigger_url": "http://localhost:5678/webhook/chat",
        "status": "active",
        "require_approval": False,
        "created_at": time.time(),
        "updated_at": time.time(),
    },
}

_approvals: Dict[str, Dict[str, Any]] = {}

_guardrails: List[Dict[str, Any]] = [
    {
        "id": "gr-no-delete",
        "name": "Block Destructive DB Ops",
        "type": "deny",
        "pattern": "DROP TABLE|DELETE FROM.*WHERE 1=1|TRUNCATE",
        "applies_to": ["sql_execute"],
        "enabled": True,
        "created_at": time.time(),
    },
    {
        "id": "gr-budget-cap",
        "name": "API Budget Cap",
        "type": "limit",
        "max_calls_per_hour": 100,
        "applies_to": ["http_request"],
        "enabled": True,
        "created_at": time.time(),
    },
]

_orchestrations: Dict[str, Dict[str, Any]] = {}

_mcp_tools: List[Dict[str, Any]] = [
    {
        "id": "mcp-webhook-invoice",
        "workflow_id": "wf-invoice-gen",
        "workflow_name": "Invoice Generator",
        "mcp_tool_name": "generate_invoice",
        "description": "Generate an invoice PDF from structured data",
        "exposed": True,
        "input_schema": {"customer_id": "string", "items": "array", "currency": "string"},
    },
    {
        "id": "mcp-webhook-lookup",
        "workflow_id": "wf-customer-lookup",
        "workflow_name": "Customer Lookup",
        "mcp_tool_name": "lookup_customer",
        "description": "Look up customer info by ID or email",
        "exposed": False,
        "input_schema": {"query": "string"},
    },
]

# Track chat history per agent
_chat_histories: Dict[str, List[Dict[str, Any]]] = {}


def register_n8n_agent_routes(app):
    """Register n8n AI agent API routes."""

    @app.route("/api/n8n/agents", methods=["GET"])
    async def n8n_agents_list():
        """List configured n8n AI agents."""
        from flask import request

        status_filter = request.args.get("status")
        agents = list(_agents.values())
        if status_filter:
            agents = [a for a in agents if a.get("status") == status_filter]
        agents.sort(key=lambda a: a.get("created_at", 0), reverse=True)
        return {"agents": agents, "count": len(agents)}

    @app.route("/api/n8n/agents", methods=["POST"])
    async def n8n_agents_create():
        """Create a new AI agent configuration."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        if not name:
            return {"error": "Missing 'name' field"}, 400
        agent_id = f"agent-{str(uuid.uuid4())[:8]}"
        now = time.time()
        agent = {
            "id": agent_id,
            "name": name,
            "description": data.get("description", ""),
            "model": data.get("model", "gpt-4o"),
            "system_prompt": data.get("system_prompt", "You are a helpful assistant."),
            "tools": data.get("tools", []),
            "chat_trigger_url": data.get("chat_trigger_url", ""),
            "status": "active",
            "require_approval": data.get("require_approval", False),
            "created_at": now,
            "updated_at": now,
        }
        _agents[agent_id] = agent
        return {"status": "created", "agent": agent}, 201

    @app.route("/api/n8n/agents/<agent_id>", methods=["GET"])
    async def n8n_agents_detail(agent_id: str):
        """Get agent details."""
        agent = _agents.get(agent_id)
        if not agent:
            return {"error": f"Agent '{agent_id}' not found"}, 404
        history = _chat_histories.get(agent_id, [])
        pending = [
            a for a in _approvals.values()
            if a.get("agent_id") == agent_id and a["status"] == "pending"
        ]
        return {
            "agent": agent,
            "chat_history_count": len(history),
            "pending_approvals": len(pending),
        }

    @app.route("/api/n8n/agents/<agent_id>/chat", methods=["POST"])
    async def n8n_agents_chat(agent_id: str):
        """Send a message to an n8n chat trigger agent."""
        from flask import request
        import json

        agent = _agents.get(agent_id)
        if not agent:
            return {"error": f"Agent '{agent_id}' not found"}, 404
        if agent["status"] != "active":
            return {"error": f"Agent '{agent_id}' is not active"}, 409
        data = request.json if hasattr(request, "json") else {}
        message = data.get("message")
        if not message:
            return {"error": "Missing 'message' field"}, 400
        # Record user message
        history = _chat_histories.setdefault(agent_id, [])
        now = time.time()
        user_msg = {"role": "user", "content": message, "timestamp": now}
        history.append(user_msg)
        # If a real chat_trigger_url is configured, forward the message
        trigger_url = agent.get("chat_trigger_url")
        if trigger_url and trigger_url.startswith("http"):
            try:
                import urllib.request

                payload = json.dumps({
                    "message": message,
                    "session_id": data.get("session_id", agent_id),
                }).encode("utf-8")
                req = urllib.request.Request(
                    trigger_url,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    body = resp.read().decode("utf-8")
                    try:
                        reply = json.loads(body)
                    except json.JSONDecodeError:
                        reply = {"text": body}
                assistant_msg = {
                    "role": "assistant",
                    "content": reply.get("text", reply.get("output", str(reply))),
                    "raw": reply,
                    "timestamp": time.time(),
                    "source": "n8n_webhook",
                }
                history.append(assistant_msg)
                # Check if approval is needed
                if agent.get("require_approval") and reply.get("requires_approval"):
                    approval_id = f"appr-{str(uuid.uuid4())[:8]}"
                    _approvals[approval_id] = {
                        "id": approval_id,
                        "agent_id": agent_id,
                        "tool_call": reply.get("tool_call", {}),
                        "reason": reply.get("approval_reason", "Tool call requires human review"),
                        "status": "pending",
                        "created_at": time.time(),
                    }
                    assistant_msg["pending_approval_id"] = approval_id
                return {"reply": assistant_msg}
            except Exception as exc:
                # Webhook unreachable — return placeholder
                placeholder = {
                    "role": "assistant",
                    "content": f"[n8n webhook unreachable: {exc}] Echo: {message}",
                    "timestamp": time.time(),
                    "source": "fallback",
                }
                history.append(placeholder)
                return {"reply": placeholder, "warning": "n8n webhook unreachable"}
        # No webhook configured — echo placeholder
        placeholder = {
            "role": "assistant",
            "content": f"[No webhook configured] Received: {message}",
            "timestamp": time.time(),
            "source": "placeholder",
        }
        history.append(placeholder)
        return {"reply": placeholder}

    @app.route("/api/n8n/approvals", methods=["GET"])
    async def n8n_approvals_list():
        """List pending human approval requests."""
        from flask import request

        status_filter = request.args.get("status", "pending")
        approvals = list(_approvals.values())
        if status_filter != "all":
            approvals = [a for a in approvals if a["status"] == status_filter]
        approvals.sort(key=lambda a: a.get("created_at", 0), reverse=True)
        return {"approvals": approvals, "count": len(approvals)}

    @app.route("/api/n8n/approvals/<approval_id>/approve", methods=["POST"])
    async def n8n_approvals_approve(approval_id: str):
        """Approve a tool call."""
        from flask import request

        approval = _approvals.get(approval_id)
        if not approval:
            return {"error": f"Approval '{approval_id}' not found"}, 404
        if approval["status"] != "pending":
            return {"error": f"Approval is already '{approval['status']}'"}, 409
        data = request.json if hasattr(request, "json") else {}
        approval["status"] = "approved"
        approval["decided_by"] = data.get("decided_by", "api_user")
        approval["decided_at"] = time.time()
        approval["notes"] = data.get("notes", "")
        return {"status": "approved", "approval": approval}

    @app.route("/api/n8n/approvals/<approval_id>/deny", methods=["POST"])
    async def n8n_approvals_deny(approval_id: str):
        """Deny a tool call."""
        from flask import request

        approval = _approvals.get(approval_id)
        if not approval:
            return {"error": f"Approval '{approval_id}' not found"}, 404
        if approval["status"] != "pending":
            return {"error": f"Approval is already '{approval['status']}'"}, 409
        data = request.json if hasattr(request, "json") else {}
        approval["status"] = "denied"
        approval["decided_by"] = data.get("decided_by", "api_user")
        approval["decided_at"] = time.time()
        approval["reason"] = data.get("reason", "Denied by reviewer")
        return {"status": "denied", "approval": approval}

    @app.route("/api/n8n/guardrails", methods=["GET"])
    async def n8n_guardrails_list():
        """List guardrail rules."""
        return {"guardrails": _guardrails, "count": len(_guardrails)}

    @app.route("/api/n8n/guardrails", methods=["POST"])
    async def n8n_guardrails_upsert():
        """Add or update a guardrail rule."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        if not name:
            return {"error": "Missing 'name' field"}, 400
        rule_type = data.get("type", "deny")
        if rule_type not in ("deny", "allow", "limit", "transform"):
            return {"error": f"Invalid type '{rule_type}', use deny/allow/limit/transform"}, 400
        # Check for update by id
        rule_id = data.get("id")
        existing = None
        if rule_id:
            for gr in _guardrails:
                if gr["id"] == rule_id:
                    existing = gr
                    break
        if existing:
            existing["name"] = name
            existing["type"] = rule_type
            if "pattern" in data:
                existing["pattern"] = data["pattern"]
            if "applies_to" in data:
                existing["applies_to"] = list(data["applies_to"])
            if "enabled" in data:
                existing["enabled"] = bool(data["enabled"])
            if "max_calls_per_hour" in data:
                existing["max_calls_per_hour"] = int(data["max_calls_per_hour"])
            return {"status": "updated", "guardrail": existing}
        new_gr = {
            "id": f"gr-{str(uuid.uuid4())[:8]}",
            "name": name,
            "type": rule_type,
            "pattern": data.get("pattern", ""),
            "applies_to": data.get("applies_to", []),
            "enabled": data.get("enabled", True),
            "created_at": time.time(),
        }
        if rule_type == "limit":
            new_gr["max_calls_per_hour"] = data.get("max_calls_per_hour", 50)
        _guardrails.append(new_gr)
        return {"status": "created", "guardrail": new_gr}, 201

    @app.route("/api/n8n/orchestration", methods=["GET"])
    async def n8n_orchestration_list():
        """List multi-agent orchestration configurations."""
        orchestrations = list(_orchestrations.values())
        orchestrations.sort(key=lambda o: o.get("created_at", 0), reverse=True)
        return {"orchestrations": orchestrations, "count": len(orchestrations)}

    @app.route("/api/n8n/orchestration", methods=["POST"])
    async def n8n_orchestration_create():
        """Create an agent orchestration pipeline."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        if not name:
            return {"error": "Missing 'name' field"}, 400
        agents_list = data.get("agents", [])
        if not agents_list:
            return {"error": "Missing 'agents' field — need at least one agent id"}, 400
        # Validate all referenced agents exist
        missing = [aid for aid in agents_list if aid not in _agents]
        if missing:
            return {"error": f"Unknown agent ids: {missing}"}, 404
        orch_id = f"orch-{str(uuid.uuid4())[:8]}"
        now = time.time()
        pipeline = {
            "id": orch_id,
            "name": name,
            "description": data.get("description", ""),
            "agents": agents_list,
            "routing": data.get("routing", "sequential"),
            "fallback_agent": data.get("fallback_agent"),
            "max_hops": data.get("max_hops", 5),
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        _orchestrations[orch_id] = pipeline
        return {"status": "created", "orchestration": pipeline}, 201

    @app.route("/api/n8n/mcp-tools", methods=["GET"])
    async def n8n_mcp_tools_list():
        """List MCP-exposed workflow tools."""
        from flask import request

        exposed_only = request.args.get("exposed")
        tools = _mcp_tools
        if exposed_only == "true":
            tools = [t for t in tools if t.get("exposed")]
        elif exposed_only == "false":
            tools = [t for t in tools if not t.get("exposed")]
        return {"mcp_tools": tools, "count": len(tools)}

    @app.route("/api/n8n/mcp-tools/toggle", methods=["POST"])
    async def n8n_mcp_tools_toggle():
        """Enable or disable MCP exposure for a workflow tool."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        tool_id = data.get("id")
        if not tool_id:
            return {"error": "Missing 'id' field"}, 400
        target = None
        for t in _mcp_tools:
            if t["id"] == tool_id:
                target = t
                break
        if not target:
            return {"error": f"MCP tool '{tool_id}' not found"}, 404
        if "exposed" in data:
            target["exposed"] = bool(data["exposed"])
        else:
            target["exposed"] = not target["exposed"]
        action = "exposed" if target["exposed"] else "hidden"
        return {"status": action, "mcp_tool": target}

    logger.info("n8n AI Agent API routes registered")
