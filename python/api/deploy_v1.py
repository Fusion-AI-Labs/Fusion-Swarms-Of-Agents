"""
Deployment Management API — REST endpoints for environments, deployments, and logs.

Provides HTTP endpoints for managing deployment environments, triggering
deployments, performing rollbacks, and viewing deployment logs.
"""

import logging
import time
import uuid
from typing import Any, Dict, List

logger = logging.getLogger("FusionDeployAPI")

# In-memory storage (would be persisted in production)
_deployments: List[Dict[str, Any]] = []
_deploy_logs: List[Dict[str, Any]] = []

_environments: Dict[str, Dict[str, Any]] = {
    "development": {
        "name": "development",
        "label": "Development",
        "url": "http://localhost:3000",
        "branch": "dev",
        "auto_deploy": True,
        "status": "active",
        "variables": {
            "DEBUG": "true",
            "LOG_LEVEL": "debug",
        },
    },
    "staging": {
        "name": "staging",
        "label": "Staging",
        "url": "https://staging.fusionswarms.io",
        "branch": "staging",
        "auto_deploy": True,
        "status": "active",
        "variables": {
            "DEBUG": "false",
            "LOG_LEVEL": "info",
        },
    },
    "production": {
        "name": "production",
        "label": "Production",
        "url": "https://fusionswarms.io",
        "branch": "main",
        "auto_deploy": False,
        "status": "active",
        "variables": {
            "DEBUG": "false",
            "LOG_LEVEL": "warning",
        },
    },
}


def register_deploy_routes(app):
    """Register deployment management API routes."""

    @app.route("/api/deploy/status", methods=["GET"])
    async def deploy_status():
        """Get deployment status — list of all deployments."""
        return {
            "deployments": _deployments,
            "count": len(_deployments),
            "environments": list(_environments.keys()),
        }

    @app.route("/api/deploy/trigger", methods=["POST"])
    async def deploy_trigger():
        """Trigger a new deployment."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        env_name = data.get("environment", "development")
        env = _environments.get(env_name)
        if not env:
            return {"error": f"Environment '{env_name}' not found"}, 404
        deploy_id = str(uuid.uuid4())[:8]
        now = time.time()
        deployment = {
            "id": deploy_id,
            "environment": env_name,
            "branch": data.get("branch", env.get("branch", "main")),
            "commit": data.get("commit", "HEAD"),
            "status": "pending",
            "triggered_at": now,
            "completed_at": None,
            "triggered_by": data.get("triggered_by", "api"),
        }
        _deployments.insert(0, deployment)
        _append_log(deploy_id, env_name, "deployment_triggered", f"Deployment {deploy_id} triggered for {env_name}")
        # Simulate immediate success for the stub
        deployment["status"] = "success"
        deployment["completed_at"] = time.time()
        _append_log(deploy_id, env_name, "deployment_completed", f"Deployment {deploy_id} completed successfully")
        return {"status": "triggered", "deployment": deployment}, 201

    @app.route("/api/deploy/rollback/<deploy_id>", methods=["POST"])
    async def deploy_rollback(deploy_id: str):
        """Rollback a specific deployment."""
        target = None
        for d in _deployments:
            if d["id"] == deploy_id:
                target = d
                break
        if not target:
            return {"error": f"Deployment '{deploy_id}' not found"}, 404
        now = time.time()
        rollback_id = str(uuid.uuid4())[:8]
        rollback = {
            "id": rollback_id,
            "environment": target["environment"],
            "branch": target["branch"],
            "commit": target["commit"],
            "status": "rolled_back",
            "triggered_at": now,
            "completed_at": now,
            "triggered_by": "rollback",
            "rollback_of": deploy_id,
        }
        _deployments.insert(0, rollback)
        _append_log(rollback_id, target["environment"], "deployment_rollback", f"Rolled back deployment {deploy_id}")
        return {"status": "rolled_back", "deployment": rollback}

    @app.route("/api/deploy/environments", methods=["GET"])
    async def deploy_environments_list():
        """List all deployment environments."""
        return {"environments": list(_environments.values()), "count": len(_environments)}

    @app.route("/api/deploy/environments", methods=["POST"])
    async def deploy_environments_upsert():
        """Create or update a deployment environment."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        env_name = data.get("name")
        if not env_name:
            return {"error": "Missing 'name' field"}, 400
        is_new = env_name not in _environments
        env = _environments.get(env_name, {})
        env["name"] = env_name
        if "label" in data:
            env["label"] = data["label"]
        elif "label" not in env:
            env["label"] = env_name.capitalize()
        if "url" in data:
            env["url"] = data["url"]
        elif "url" not in env:
            env["url"] = ""
        if "branch" in data:
            env["branch"] = data["branch"]
        elif "branch" not in env:
            env["branch"] = "main"
        if "auto_deploy" in data:
            env["auto_deploy"] = data["auto_deploy"]
        elif "auto_deploy" not in env:
            env["auto_deploy"] = False
        if "status" in data:
            env["status"] = data["status"]
        elif "status" not in env:
            env["status"] = "active"
        if "variables" in data:
            env["variables"] = data["variables"]
        elif "variables" not in env:
            env["variables"] = {}
        _environments[env_name] = env
        status_msg = "created" if is_new else "updated"
        return {"status": status_msg, "environment": env}, 201 if is_new else 200

    @app.route("/api/deploy/logs", methods=["GET"])
    async def deploy_logs():
        """Get deployment logs. Supports ?limit=100 query param."""
        from flask import request
        limit = int(request.args.get("limit", 100))
        entries = _deploy_logs[:limit]
        return {"logs": entries, "total": len(_deploy_logs), "limit": limit}

    logger.info("Deployment management API routes registered")


def _append_log(deploy_id: str, environment: str, event: str, message: str):
    """Append a deployment log entry."""
    _deploy_logs.insert(0, {
        "timestamp": time.time(),
        "deploy_id": deploy_id,
        "environment": environment,
        "event": event,
        "message": message,
    })
