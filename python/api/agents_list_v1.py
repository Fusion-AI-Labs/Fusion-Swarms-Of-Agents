"""
Agents List API routes — /api/agents/*
Returns real agent data from AgentContext for the sidebar agents panel.
"""

import time
from flask import Flask, jsonify, request


def register_agents_list_routes(app: Flask):
    """Register all /api/agents/* routes."""

    @app.route("/api/agents/list", methods=["GET"])
    def agents_list():
        """Get all active agent contexts with enriched data."""
        from agent import AgentContext

        contexts = AgentContext.all()
        agents = []

        for ctx in contexts:
            root = getattr(ctx, "root_agent", None)
            if not root:
                continue
            streaming = ctx.streaming_agent
            is_busy = ctx.task and ctx.task.is_alive() if ctx.task else False

            # Determine which agent is currently active
            active_agent = streaming or root

            # Get model info from config
            chat_model = ""
            chat_provider = ""
            try:
                if root.config and root.config.chat_model:
                    chat_model = root.config.chat_model.name or ""
                    chat_provider = root.config.chat_model.provider or ""
            except Exception:
                pass

            # Get subordinate chain (how deep is the agent tree)
            sub_count = 0
            agent_chain = [root.agent_name]
            try:
                sub = root.data.get("_subordinate")
                while sub:
                    sub_count += 1
                    agent_chain.append(sub.agent_name)
                    sub = sub.data.get("_subordinate")
            except Exception:
                pass

            # Last message age in seconds
            last_msg_age = 0
            try:
                if ctx.last_message:
                    from datetime import datetime, timezone
                    now = datetime.now(timezone.utc)
                    last_msg_age = (now - ctx.last_message).total_seconds()
            except Exception:
                pass

            agents.append({
                "id": ctx.id,
                "name": ctx.name or root.agent_name,
                "agent_name": root.agent_name,
                "number": root.number,
                "type": ctx.type.value if hasattr(ctx.type, 'value') else str(ctx.type),
                "busy": is_busy,
                "paused": ctx.paused,
                "streaming": streaming is not None,
                "active_agent": active_agent.agent_name if active_agent else root.agent_name,
                "chat_model": chat_model,
                "chat_provider": chat_provider,
                "log_length": len(ctx.log.logs),
                "last_message_age": round(last_msg_age),
                "subordinates": sub_count,
                "agent_chain": agent_chain,
                "created_no": ctx.no,
            })

        # Sort by number (agent 0 first)
        agents.sort(key=lambda a: a["number"])

        return jsonify({
            "agents": agents,
            "total": len(agents),
            "timestamp": time.time(),
        })

    @app.route("/api/agents/<agent_id>/info", methods=["GET"])
    def agent_info(agent_id):
        """Get detailed info for a single agent context."""
        from agent import AgentContext

        ctx = AgentContext.get(agent_id)
        if not ctx:
            return jsonify({"error": "Agent not found"}), 404

        output = ctx.output()
        root = getattr(ctx, "root_agent", None)
        if not root:
            return jsonify({"error": "Agent not initialized"}), 503

        # Add extra fields
        output["agent_name"] = root.agent_name
        output["number"] = root.number
        output["busy"] = ctx.task.is_alive() if ctx.task else False
        output["streaming"] = ctx.streaming_agent is not None

        try:
            if root.config and root.config.chat_model:
                output["chat_model"] = root.config.chat_model.name or ""
                output["chat_provider"] = root.config.chat_model.provider or ""
        except Exception:
            pass

        return jsonify(output)
