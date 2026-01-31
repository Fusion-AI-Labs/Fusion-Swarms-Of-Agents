"""
Workflows API - REST endpoints for workflow automation.

Provides endpoints for workflow CRUD, execution, triggers, and templates.
"""

import json
import logging
from typing import Dict

logger = logging.getLogger("FusionWorkflowsAPI")


def register_workflow_routes(app):
    """Register workflow API routes."""

    @app.route("/api/workflows", methods=["GET"])
    async def list_workflows():
        from python.workflows.engine import get_workflow_engine
        engine = get_workflow_engine()
        return {"workflows": engine.list_workflows()}

    @app.route("/api/workflows", methods=["POST"])
    async def create_workflow():
        from flask import request
        from python.workflows.engine import get_workflow_engine, Workflow, WorkflowNode, WorkflowEdge

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        wf = Workflow(
            name=data.get("name", "Untitled"),
            description=data.get("description", ""),
        )
        for n in data.get("nodes", []):
            wf.nodes.append(WorkflowNode(**n))
        for e in data.get("edges", []):
            wf.edges.append(WorkflowEdge(**e))
        wf.trigger = data.get("trigger", {})

        engine = get_workflow_engine()
        engine.add_workflow(wf)
        return {"id": wf.id, "name": wf.name}

    @app.route("/api/workflows/<wf_id>/execute", methods=["POST"])
    async def execute_workflow(wf_id):
        from flask import request
        from python.workflows.engine import get_workflow_engine

        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        engine = get_workflow_engine()
        execution = await engine.execute(wf_id, data.get("context", {}))
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "error": execution.error,
        }

    @app.route("/api/workflows/<wf_id>", methods=["DELETE"])
    async def delete_workflow(wf_id):
        from python.workflows.engine import get_workflow_engine
        engine = get_workflow_engine()
        removed = engine.remove_workflow(wf_id)
        return {"removed": removed}

    @app.route("/api/workflows/executions", methods=["GET"])
    async def list_executions():
        from flask import request
        from python.workflows.engine import get_workflow_engine
        engine = get_workflow_engine()
        wf_id = request.args.get("workflow_id")
        return {"executions": engine.get_executions(wf_id)}

    @app.route("/api/workflows/templates", methods=["GET"])
    async def list_templates():
        from python.workflows.templates import list_templates
        return {"templates": list_templates()}

    @app.route("/api/workflows/templates/<name>/create", methods=["POST"])
    async def create_from_template(name):
        from python.workflows.templates import get_template
        from python.workflows.engine import get_workflow_engine

        wf = get_template(name)
        if not wf:
            return {"error": f"Template '{name}' not found"}, 404

        engine = get_workflow_engine()
        engine.add_workflow(wf)
        return {"id": wf.id, "name": wf.name}

    @app.route("/api/workflows/queue", methods=["POST"])
    async def enqueue_workflow():
        from flask import request
        from python.workflows.queue import get_workflow_queue

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        queue = get_workflow_queue()
        item = await queue.enqueue(
            data.get("workflow_id", ""),
            data.get("context", {}),
            data.get("priority", 0),
        )
        return {"item_id": item.id, "status": item.status}

    @app.route("/api/workflows/queue/status", methods=["GET"])
    async def queue_status():
        from python.workflows.queue import get_workflow_queue
        queue = get_workflow_queue()
        return {
            "size": queue.queue_size,
            "running": queue.is_running,
            "items": queue.list_items(limit=20),
        }

    @app.route("/api/workflows/triggers", methods=["GET"])
    async def list_triggers():
        from python.workflows.triggers import get_trigger_manager
        mgr = get_trigger_manager()
        return mgr.list_triggers()

    @app.route("/hooks/<path:hook_path>", methods=["POST"])
    async def handle_webhook(hook_path):
        from flask import request
        from python.workflows.triggers import get_trigger_manager

        data = (await request.get_json() if hasattr(request, "get_json") else request.json) or {}
        headers = dict(request.headers)
        mgr = get_trigger_manager()
        result = await mgr.handle_webhook(f"/{hook_path}", data, headers)
        status = result.pop("status", 200)
        return result, status
