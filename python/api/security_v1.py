"""
Security Management API — REST endpoints for permissions, audit, rate limits, moderation.

Provides HTTP endpoints for managing security permissions, viewing audit logs,
configuring rate limits, and setting up content moderation filters.
"""

import logging
import time
from typing import Any, Dict, List

logger = logging.getLogger("FusionSecurityAPI")

# In-memory storage (would be persisted in production)
_audit_log: List[Dict[str, Any]] = []

_permissions: Dict[str, Any] = {
    "mode": "allowlist",
    "allowed_tools": [
        "code_execution",
        "file_read",
        "file_write",
        "web_search",
        "web_fetch",
        "shell_command",
        "mcp_call",
        "image_generation",
        "voice_synthesis",
    ],
    "blocked_tools": [],
    "require_confirmation": [
        "shell_command",
        "file_write",
    ],
    "sandbox_enabled": True,
    "max_file_size_mb": 50,
    "allowed_directories": ["/workspace", "/tmp"],
    "blocked_patterns": ["*.env", "*.pem", "*.key", "credentials.*"],
}

_rate_limits: Dict[str, Any] = {
    "requests_per_minute": 60,
    "requests_per_hour": 1000,
    "requests_per_day": 10000,
    "tokens_per_minute": 100000,
    "tokens_per_hour": 1000000,
    "concurrent_requests": 10,
    "burst_allowance": 20,
    "by_tier": {
        "basic": {"requests_per_minute": 30, "tokens_per_minute": 50000},
        "standard": {"requests_per_minute": 60, "tokens_per_minute": 100000},
        "premium": {"requests_per_minute": 120, "tokens_per_minute": 500000},
    },
}

_moderation: Dict[str, Any] = {
    "enabled": True,
    "input_filtering": True,
    "output_filtering": True,
    "filters": {
        "hate_speech": {"enabled": True, "threshold": 0.8, "action": "block"},
        "violence": {"enabled": True, "threshold": 0.9, "action": "warn"},
        "self_harm": {"enabled": True, "threshold": 0.7, "action": "block"},
        "sexual_content": {"enabled": True, "threshold": 0.8, "action": "block"},
        "dangerous_instructions": {"enabled": True, "threshold": 0.7, "action": "block"},
        "pii_detection": {"enabled": True, "threshold": 0.6, "action": "redact"},
    },
    "custom_blocklist": [],
    "bypass_roles": ["admin"],
}


def register_security_routes(app):
    """Register security management API routes."""

    @app.route("/api/security/permissions", methods=["GET"])
    async def security_permissions_get():
        """Get current permission rules."""
        return {"permissions": _permissions}

    @app.route("/api/security/permissions", methods=["POST"])
    async def security_permissions_update():
        """Update permission rules."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        if "mode" in data:
            _permissions["mode"] = data["mode"]
        if "allowed_tools" in data:
            _permissions["allowed_tools"] = data["allowed_tools"]
        if "blocked_tools" in data:
            _permissions["blocked_tools"] = data["blocked_tools"]
        if "require_confirmation" in data:
            _permissions["require_confirmation"] = data["require_confirmation"]
        if "sandbox_enabled" in data:
            _permissions["sandbox_enabled"] = data["sandbox_enabled"]
        if "max_file_size_mb" in data:
            _permissions["max_file_size_mb"] = data["max_file_size_mb"]
        if "allowed_directories" in data:
            _permissions["allowed_directories"] = data["allowed_directories"]
        if "blocked_patterns" in data:
            _permissions["blocked_patterns"] = data["blocked_patterns"]
        _append_audit("permissions_updated", {"changes": list(data.keys())})
        return {"status": "updated", "permissions": _permissions}

    @app.route("/api/security/audit", methods=["GET"])
    async def security_audit_get():
        """Get audit log entries. Supports ?limit=50&offset=0 query params."""
        from flask import request
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))
        entries = _audit_log[offset:offset + limit]
        return {
            "entries": entries,
            "total": len(_audit_log),
            "limit": limit,
            "offset": offset,
        }

    @app.route("/api/security/audit/clear", methods=["POST"])
    async def security_audit_clear():
        """Clear the audit log."""
        count = len(_audit_log)
        _audit_log.clear()
        _append_audit("audit_log_cleared", {"previous_count": count})
        return {"status": "cleared", "previous_count": count}

    @app.route("/api/security/rate-limits", methods=["GET"])
    async def security_rate_limits_get():
        """Get rate limit configuration."""
        return {"rate_limits": _rate_limits}

    @app.route("/api/security/rate-limits", methods=["POST"])
    async def security_rate_limits_update():
        """Update rate limit configuration."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        for key in [
            "requests_per_minute", "requests_per_hour", "requests_per_day",
            "tokens_per_minute", "tokens_per_hour", "concurrent_requests",
            "burst_allowance",
        ]:
            if key in data:
                _rate_limits[key] = data[key]
        if "by_tier" in data:
            _rate_limits["by_tier"].update(data["by_tier"])
        _append_audit("rate_limits_updated", {"changes": list(data.keys())})
        return {"status": "updated", "rate_limits": _rate_limits}

    @app.route("/api/security/moderation", methods=["GET"])
    async def security_moderation_get():
        """Get moderation configuration."""
        return {"moderation": _moderation}

    @app.route("/api/security/moderation", methods=["POST"])
    async def security_moderation_update():
        """Update moderation configuration."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        if "enabled" in data:
            _moderation["enabled"] = data["enabled"]
        if "input_filtering" in data:
            _moderation["input_filtering"] = data["input_filtering"]
        if "output_filtering" in data:
            _moderation["output_filtering"] = data["output_filtering"]
        if "filters" in data:
            _moderation["filters"].update(data["filters"])
        if "custom_blocklist" in data:
            _moderation["custom_blocklist"] = data["custom_blocklist"]
        if "bypass_roles" in data:
            _moderation["bypass_roles"] = data["bypass_roles"]
        _append_audit("moderation_updated", {"changes": list(data.keys())})
        return {"status": "updated", "moderation": _moderation}

    # ------------------------------------------------------------------
    # Server Guard — Shutdown/restart permission tokens
    # ------------------------------------------------------------------

    @app.route("/api/security/server-guard/status", methods=["GET"])
    def server_guard_status():
        """Get server guard status — token info, uses remaining, denied log."""
        from python.cli_monitor.server_guard import ServerGuard
        guard = ServerGuard.get()
        return guard.get_status()

    @app.route("/api/security/server-guard/grant", methods=["POST"])
    def server_guard_grant():
        """Grant a new 3-use shutdown permission token to Agent 0."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        max_uses = min(int(data.get("max_uses", 3)), 10)  # cap at 10
        guard = ServerGuard.get()
        token = guard.grant_token(max_uses=max_uses)
        _append_audit("server_guard_token_granted", {
            "token_id": token.token_id,
            "max_uses": token.max_uses,
        })
        return {
            "status": "granted",
            "token_id": token.token_id,
            "max_uses": token.max_uses,
            "uses_remaining": token.uses_remaining,
        }

    @app.route("/api/security/server-guard/revoke", methods=["POST"])
    def server_guard_revoke():
        """Revoke the current shutdown permission token immediately."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        reason = data.get("reason", "revoked by user via API")
        guard = ServerGuard.get()
        revoked = guard.revoke_token(reason=reason)
        if revoked:
            _append_audit("server_guard_token_revoked", {"reason": reason})
        return {
            "status": "revoked" if revoked else "no_active_token",
            "revoked": revoked,
        }

    # ------------------------------------------------------------------
    # Server Guard — Permission request workflow
    # ------------------------------------------------------------------

    @app.route("/api/security/server-guard/request-permission", methods=["POST"])
    def server_guard_request_permission():
        """Agent requests restart permission from the user (sends notification)."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        agent_type = data.get("agent_type", "o_agent")
        reason = data.get("reason", "Server restart needed")
        max_uses = min(int(data.get("max_uses", 3)), 10)
        guard = ServerGuard.get()
        result = guard.request_permission(agent_type, reason, max_uses)
        _append_audit("server_guard_permission_requested", {
            "agent_type": agent_type,
            "reason": reason[:200],
            "result": result.get("status"),
        })
        return result

    @app.route("/api/security/server-guard/pending-requests", methods=["GET"])
    def server_guard_pending_requests():
        """List all pending permission requests from agents."""
        from python.cli_monitor.server_guard import ServerGuard
        guard = ServerGuard.get()
        return {"requests": guard.get_pending_requests()}

    @app.route("/api/security/server-guard/approve/<request_id>", methods=["POST"])
    def server_guard_approve(request_id):
        """User approves an agent's permission request — grants a new token."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        max_uses = data.get("max_uses")  # None = use requested amount
        if max_uses is not None:
            max_uses = min(int(max_uses), 10)
        guard = ServerGuard.get()
        result = guard.approve_request(request_id, max_uses=max_uses)
        if result.get("status") == "approved":
            _append_audit("server_guard_request_approved", {
                "request_id": request_id,
                "token_id": result.get("token_id"),
                "agent_type": result.get("agent_type"),
                "max_uses": result.get("max_uses"),
            })
        return result

    @app.route("/api/security/server-guard/deny/<request_id>", methods=["POST"])
    def server_guard_deny(request_id):
        """User denies an agent's permission request."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        reason = data.get("reason", "denied by user")
        guard = ServerGuard.get()
        result = guard.deny_request(request_id, reason=reason)
        if result.get("status") == "denied":
            _append_audit("server_guard_request_denied", {
                "request_id": request_id,
                "agent_type": result.get("agent_type"),
                "reason": reason,
            })
        return result

    @app.route("/api/security/server-guard/restart", methods=["POST"])
    def server_guard_restart():
        """Trigger a guarded server restart (consumes a token use)."""
        from flask import request as req
        from python.cli_monitor.server_guard import ServerGuard
        data = req.get_json(silent=True) or {}
        agent_type = data.get("agent_type", "o_agent")
        reason = data.get("reason", "restart requested via API")
        guard = ServerGuard.get()
        result = guard.restart_server(agent_type=agent_type, reason=reason)
        _append_audit("server_guard_restart_attempted", {
            "agent_type": agent_type,
            "reason": reason[:200],
            "result": result.get("status"),
        })
        return result

    logger.info("Security management API routes registered (with Server Guard)")


def _append_audit(action: str, details: Dict[str, Any] = None):
    """Append an entry to the audit log."""
    _audit_log.append({
        "timestamp": time.time(),
        "action": action,
        "details": details or {},
    })
