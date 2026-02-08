"""
Swarm Orchestration API V1 — REST endpoints at /swarms/v1/*.
"""

import asyncio
import logging
from typing import Any

from python.helpers.swarm_activity_log import log_swarm_event

logger = logging.getLogger("FusionAPI.Swarms")


def register_swarms_routes(app: Any):
    """Register swarm orchestration REST API routes."""
    from flask import jsonify, request

    # -- Plans --

    @app.route("/swarms/v1/plans", methods=["GET"])
    async def swarms_list_plans():
        from python.swarms.storage import SwarmStorage
        storage = SwarmStorage.get_instance()
        plans = storage.list_plans()
        return jsonify([p.to_dict() for p in plans])

    @app.route("/swarms/v1/plans", methods=["POST"])
    async def swarms_create_plan():
        from python.swarms.planner import SwarmPlanner
        from python.swarms.storage import SwarmStorage

        data = request.get_json(force=True)
        task = data.get("task", "").strip()
        priority = data.get("priority", "medium")
        context = data.get("context", "")

        if not task:
            return jsonify({"error": "task is required"}), 400

        planner = SwarmPlanner()
        plan = await planner.create_plan(task=task, priority=priority, context=context)
        SwarmStorage.get_instance().save_plan(plan)
        log_swarm_event(f"plan_created plan_id={plan.id} priority={plan.priority} task={plan.task[:80]}")

        return jsonify(plan.to_dict()), 201

    @app.route("/swarms/v1/plans/<plan_id>", methods=["GET"])
    async def swarms_get_plan(plan_id: str):
        from python.swarms.storage import SwarmStorage
        plan = SwarmStorage.get_instance().get_plan(plan_id)
        if not plan:
            return jsonify({"error": "Plan not found"}), 404
        return jsonify(plan.to_dict())

    @app.route("/swarms/v1/plans/<plan_id>", methods=["DELETE"])
    async def swarms_delete_plan(plan_id: str):
        from python.swarms.storage import SwarmStorage
        deleted = SwarmStorage.get_instance().delete_plan(plan_id)
        if not deleted:
            return jsonify({"error": "Plan not found"}), 404
        return jsonify({"deleted": True})

    # -- Executions --

    @app.route("/swarms/v1/plans/<plan_id>/execute", methods=["POST"])
    async def swarms_execute_plan(plan_id: str):
        from python.swarms.storage import SwarmStorage
        from python.swarms.executor import SwarmExecutor
        from python.swarms.review import SwarmReviewer

        storage = SwarmStorage.get_instance()
        plan = storage.get_plan(plan_id)
        if not plan:
            return jsonify({"error": "Plan not found"}), 404
        log_swarm_event(f"plan_execute_requested plan_id={plan.id} status={plan.status.value}")

        def on_update(data):
            try:
                from python.helpers.socket_handler import get_socketio
                sio = get_socketio()
                if sio:
                    sio.emit("swarm_update", data)
            except Exception:
                pass

        # Execute in background
        executor = SwarmExecutor(on_update=on_update)
        execution = await executor.execute_plan(plan)

        # Run review
        reviewer = SwarmReviewer()
        review = await reviewer.review_execution(execution)

        if not review.get("passed") and review.get("issues"):
            await reviewer.fix_issues(execution, review["issues"])
            review = await reviewer.review_execution(execution)

        result = execution.to_dict()
        result["review"] = review
        return jsonify(result)

    @app.route("/swarms/v1/executions", methods=["GET"])
    async def swarms_list_executions():
        from python.swarms.storage import SwarmStorage
        storage = SwarmStorage.get_instance()
        executions = storage.list_executions()
        return jsonify([e.to_dict() for e in executions])

    @app.route("/swarms/v1/executions/<execution_id>", methods=["GET"])
    async def swarms_get_execution(execution_id: str):
        from python.swarms.storage import SwarmStorage
        execution = SwarmStorage.get_instance().get_execution(execution_id)
        if not execution:
            return jsonify({"error": "Execution not found"}), 404
        return jsonify(execution.to_dict())

    @app.route("/swarms/v1/executions/<execution_id>/cancel", methods=["POST"])
    async def swarms_cancel_execution(execution_id: str):
        from python.swarms.storage import SwarmStorage
        from python.swarms.models import PlanStatus

        storage = SwarmStorage.get_instance()
        execution = storage.get_execution(execution_id)
        if not execution:
            return jsonify({"error": "Execution not found"}), 404

        execution.status = PlanStatus.CANCELLED
        if execution.plan:
            execution.plan.status = PlanStatus.CANCELLED
            storage.save_plan(execution.plan)
        storage.save_execution(execution)

        return jsonify({"cancelled": True, "execution_id": execution_id})

    # -- Health --

    @app.route("/swarms/v1/health", methods=["GET"])
    async def swarms_health():
        """Health check — verifies all swarm components are importable and initialized."""
        checks = {}

        # Storage
        try:
            from python.swarms.storage import SwarmStorage
            s = SwarmStorage.get_instance()
            checks["storage"] = {"ok": True, "plans": len(s.list_plans()), "executions": len(s.list_executions())}
        except Exception as e:
            checks["storage"] = {"ok": False, "error": str(e)}

        # Planner
        try:
            from python.swarms.planner import SwarmPlanner
            SwarmPlanner()
            checks["planner"] = {"ok": True}
        except Exception as e:
            checks["planner"] = {"ok": False, "error": str(e)}

        # Executor
        try:
            from python.swarms.executor import SwarmExecutor
            SwarmExecutor()
            checks["executor"] = {"ok": True}
        except Exception as e:
            checks["executor"] = {"ok": False, "error": str(e)}

        # Reviewer
        try:
            from python.swarms.review import SwarmReviewer
            SwarmReviewer()
            checks["reviewer"] = {"ok": True}
        except Exception as e:
            checks["reviewer"] = {"ok": False, "error": str(e)}

        # Ollama MCP
        try:
            from python.mcp_hub.ollama_mcp_server import ollama_list
            result = await ollama_list()
            checks["ollama"] = {"ok": not result.get("error"), "models": len(result.get("models", [])), "error": result.get("error")}
        except Exception as e:
            checks["ollama"] = {"ok": False, "error": str(e)}

        # Provider bridge
        try:
            from python.mcp_hub.provider_mcp_bridge import list_all_providers
            prov = await list_all_providers()
            configured = sum(1 for v in prov.get("providers", {}).values() if v.get("has_key"))
            checks["providers"] = {"ok": True, "total": len(prov.get("providers", {})), "configured": configured}
        except Exception as e:
            checks["providers"] = {"ok": False, "error": str(e)}

        # Worker availability
        try:
            from python.swarms.config import get_worker_availability
            checks["workers"] = get_worker_availability()
        except Exception as e:
            checks["workers"] = {"ok": False, "error": str(e)}

        all_ok = all(
            c.get("ok", True) if isinstance(c, dict) else True
            for c in checks.values()
        )

        return jsonify({"healthy": all_ok, "checks": checks}), 200 if all_ok else 503

    # -- Workers --

    @app.route("/swarms/v1/workers", methods=["GET"])
    async def swarms_list_workers():
        from python.swarms.config import get_worker_availability, get_opencode_models, get_available_providers
        from python.mcp_hub.ollama_mcp_server import ollama_list

        availability = get_worker_availability()
        ollama_result = await ollama_list()
        opencode_models = get_opencode_models()
        providers = get_available_providers()

        workers = {
            "claude": {
                "available": True,
                "type": "builtin",
                "models": ["configured chat model", "configured utility model"],
            },
            "ollama": {
                "available": availability["ollama"],
                "type": "local",
                "models": ollama_result.get("models", []),
                "error": ollama_result.get("error"),
            },
            "gemini": {
                "available": availability["gemini"],
                "type": "cli",
                "models": ["auto", "gemini-3-pro-preview", "gemini-2.5-pro", "gemini-2.5-flash"] if availability["gemini"] else [],
            },
            "opencode": {
                "available": availability["opencode"],
                "type": "cli",
                "models": opencode_models,
            },
        }

        # Add all LLM providers as workers
        for prov_name, prov_info in providers.items():
            if prov_name == "ollama":
                continue  # Already listed above
            workers[prov_name] = {
                "available": prov_info.get("has_key", False),
                "type": "provider",
                "models": prov_info.get("models", []),
                "has_api_key": prov_info.get("has_key", False),
            }

        return jsonify({"workers": workers})
