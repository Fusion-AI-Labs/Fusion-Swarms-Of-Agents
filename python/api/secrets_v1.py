"""
Secrets Management API — REST endpoints for credential storage, rotation, and leak scanning.

Provides HTTP endpoints for managing encrypted credentials, per-agent
isolation, secret rotation, and scanning the project for leaked secrets.
"""

import logging
import time
from typing import Any, Dict

logger = logging.getLogger("FusionSecretsAPI")


def register_secrets_routes(app):
    """Register secrets management API routes."""

    from python.secrets_manager import get_secrets_manager

    mgr = get_secrets_manager()

    @app.route("/api/secrets/status", methods=["GET"])
    async def secrets_status():
        """Get secrets manager status."""
        return mgr.status()

    @app.route("/api/secrets/keys", methods=["GET"])
    async def secrets_list_keys():
        """List stored credential names (no values exposed)."""
        from flask import request
        agent_id = request.args.get("agent_id")
        credentials = mgr.list_credentials(agent_id=agent_id)
        return {
            "credentials": credentials,
            "count": len(credentials),
        }

    @app.route("/api/secrets/keys", methods=["POST"])
    async def secrets_store_key():
        """Store a new credential."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        value = data.get("value")
        if not name or not value:
            return {"error": "Both 'name' and 'value' fields are required"}, 400
        agent_id = data.get("agent_id")
        metadata = data.get("metadata", {})
        summary = mgr.store_credential(name, value, agent_id=agent_id, metadata=metadata)
        return {"status": "stored", "credential": summary}, 201

    @app.route("/api/secrets/keys/<name>", methods=["DELETE"])
    async def secrets_revoke_key(name: str):
        """Revoke (delete) a stored credential."""
        from flask import request
        agent_id = request.args.get("agent_id")
        revoked = mgr.revoke_credential(name, agent_id=agent_id)
        if not revoked:
            return {"error": f"Credential '{name}' not found"}, 404
        return {"status": "revoked", "name": name}

    @app.route("/api/secrets/rotate/<name>", methods=["POST"])
    async def secrets_rotate(name: str):
        """Mark a credential for rotation, or complete rotation if new_value is provided."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        new_value = data.get("new_value")
        reason = data.get("reason", "")
        agent_id = data.get("agent_id")

        if new_value:
            # Complete rotation with a new value
            success = mgr.complete_rotation(name, new_value, agent_id=agent_id)
            if not success:
                # Not previously marked — mark and complete in one step
                mgr.mark_for_rotation(name, reason=reason)
                mgr.complete_rotation(name, new_value, agent_id=agent_id)
            return {"status": "rotated", "name": name}
        else:
            # Just mark for rotation
            record = mgr.mark_for_rotation(name, reason=reason)
            return {"status": "marked_for_rotation", "rotation": record}

    @app.route("/api/secrets/scan", methods=["GET"])
    async def secrets_scan():
        """Scan the project directory for leaked secrets."""
        from flask import request
        root_dir = request.args.get("root_dir")
        findings = mgr.scan_for_leaks(root_dir=root_dir)
        return {
            "findings": findings,
            "count": len(findings),
            "scanned_at": time.time(),
        }

    logger.info("Secrets management API routes registered")
