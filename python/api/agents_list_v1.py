"""
Agents List API routes — /api/agents/*
Returns real agent data from AgentContext AND swarm workers for the sidebar.
"""

import time
from flask import Flask, jsonify, request


def register_agents_list_routes(app: Flask):
    """Register all /api/agents/* routes."""

    @app.route("/api/agents/list", methods=["GET"])
    def agents_list():
        """Get all active agent contexts + running swarm workers."""
        from agent import AgentContext

        contexts = AgentContext.all()
        agents = []

        for ctx in contexts:
            root = getattr(ctx, "root_agent", None)
            if not root:
                continue
            streaming = ctx.streaming_agent
            is_busy = ctx.task and ctx.task.is_alive() if ctx.task else False

            # Only mark as streaming if actively streaming AND busy
            is_streaming = streaming is not None and is_busy

            active_agent = streaming or root

            chat_model = ""
            chat_provider = ""
            try:
                if root.config and root.config.chat_model:
                    chat_model = root.config.chat_model.name or ""
                    chat_provider = root.config.chat_model.provider or ""
            except Exception:
                pass

            sub_count = 0
            agent_chain = [root.agent_name]
            subordinate_list = []
            try:
                sub = root.data.get("_subordinate")
                while sub:
                    sub_count += 1
                    agent_chain.append(sub.agent_name)
                    subordinate_list.append(sub)
                    sub = sub.data.get("_subordinate")
            except Exception:
                pass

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
                "streaming": is_streaming,
                "active_agent": active_agent.agent_name if active_agent else root.agent_name,
                "chat_model": chat_model,
                "chat_provider": chat_provider,
                "log_length": len(ctx.log.logs),
                "last_message_age": round(last_msg_age),
                "subordinates": sub_count,
                "agent_chain": agent_chain,
                "created_no": ctx.no,
            })

            # --- Subordinate agents: each gets its own card ---
            if is_busy and subordinate_list:
                for idx, sub in enumerate(subordinate_list):
                    try:
                        sub_model = ""
                        sub_provider = ""
                        if sub.config and sub.config.chat_model:
                            sub_model = sub.config.chat_model.name or ""
                            sub_provider = sub.config.chat_model.provider or ""
                        is_streaming_sub = (streaming == sub) if streaming else False
                        agents.append({
                            "id": f"{ctx.id}-sub-{sub.number}",
                            "name": ctx.name or root.agent_name,
                            "agent_name": sub.agent_name,
                            "number": sub.number,
                            "type": "subordinate",
                            "busy": True,
                            "paused": False,
                            "streaming": is_streaming_sub,
                            "active_agent": sub.agent_name,
                            "chat_model": sub_model or chat_model,
                            "chat_provider": sub_provider or chat_provider,
                            "log_length": 0,
                            "last_message_age": 0,
                            "subordinates": 0,
                            "agent_chain": agent_chain[: idx + 2],
                            "created_no": ctx.no,
                        })
                    except Exception:
                        pass

        # --- Swarm workers: running steps from active executions ---
        try:
            from python.swarms.storage import SwarmStorage
            from python.swarms.models import PlanStatus, StepStatus

            storage = SwarmStorage.get_instance()
            for execution in storage.list_executions():
                if execution.status != PlanStatus.EXECUTING:
                    continue
                plan = execution.plan
                if not plan:
                    continue
                task_name = plan.task[:60] if plan.task else "Swarm"
                for step in plan.steps:
                    if step.status in (StepStatus.RUNNING, StepStatus.PENDING):
                        agents.append({
                            "id": f"swarm-{execution.id}-{step.id}",
                            "name": task_name,
                            "agent_name": step.model or step.worker_type.value,
                            "number": 100,
                            "type": "swarm",
                            "busy": step.status == StepStatus.RUNNING,
                            "paused": False,
                            "streaming": False,
                            "active_agent": step.description[:40] if step.description else step.worker_type.value,
                            "chat_model": step.model or step.worker_type.value,
                            "chat_provider": step.worker_type.value,
                            "log_length": step.retries,
                            "last_message_age": 0 if step.status == StepStatus.RUNNING else -1,
                            "subordinates": 0,
                            "agent_chain": [step.model or step.worker_type.value],
                            "created_no": 0,
                        })
        except Exception:
            pass

        agents.sort(key=lambda a: (0 if a["busy"] else 1, a.get("number", 0)))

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
