"""
Server Guard — Permission token system for Agent 0 server shutdown/restart.

Agent 0 is allowed to shutdown/restart the server, but only with a
limited-use permission token granted by the human operator.

Rules:
- Each token grants up to 3 shutdown/restart operations.
- After 3 uses, the agent must request a new token from the human.
- The human can revoke the token at any time.
- When tokens are exhausted, agents auto-request permission via UI notifications.
- The human approves/denies requests from the notification bell or Security tab.
- All operations are logged for audit.
- State persists across server restarts via JSON file.

Supported agent types: o_agent, cli_agent, api_agent
"""

import json
import logging
import os
import re
import secrets
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from threading import Lock

logger = logging.getLogger("ServerGuard")

_GUARD_STATE_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "server_guard_state.json"
)

# Agent types that can request restart permissions
AGENT_TYPES = ("o_agent", "cli_agent", "api_agent")

# Patterns that indicate an attempt to kill/stop the server
_KILL_PATTERNS = [
    # Direct kill commands
    re.compile(r"\bkill\b.*\b{pid}\b"),           # kill <PID> or kill -9 <PID>
    re.compile(r"\bkill\s+-\d+\s+{pid}\b"),       # kill -SIGNAL <PID>
    re.compile(r"\bpkill\b.*\brun_ui\b", re.I),   # pkill -f run_ui
    re.compile(r"\bpkill\b.*\bpython\b", re.I),   # pkill python (broad)
    re.compile(r"\bkillall\b.*\bpython\b", re.I), # killall python
    # Port-based kills
    re.compile(r"\bfuser\b.*-k.*9009"),            # fuser -k 9009/tcp
    re.compile(r"\bfuser\b.*9009.*-k"),            # fuser 9009/tcp -k
    # Process signal via /proc
    re.compile(r"echo\s+.*>/proc/{pid}/"),         # echo > /proc/<PID>/...
    # systemctl stop (if server runs as service)
    re.compile(r"\bsystemctl\s+stop\b.*\bfusion\b", re.I),
]

# Patterns for restart (kill + start new)
_RESTART_PATTERNS = [
    re.compile(r"\brun_ui\.py\b"),  # Starting a new run_ui.py
]


@dataclass
class PermissionToken:
    token_id: str
    granted_at: float
    max_uses: int = 3
    uses_remaining: int = 3
    revoked: bool = False
    revoked_at: float = 0.0
    granted_to: str = ""  # agent type that holds this token
    audit: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "PermissionToken":
        return PermissionToken(
            token_id=d["token_id"],
            granted_at=d["granted_at"],
            max_uses=d.get("max_uses", 3),
            uses_remaining=d.get("uses_remaining", 3),
            revoked=d.get("revoked", False),
            revoked_at=d.get("revoked_at", 0.0),
            granted_to=d.get("granted_to", ""),
            audit=d.get("audit", []),
        )


@dataclass
class PermissionRequest:
    """A pending request from an agent asking the user for restart permission."""
    request_id: str
    agent_type: str
    reason: str
    requested_at: float
    status: str = "pending"  # pending, approved, denied, expired
    resolved_at: float = 0.0
    max_uses_requested: int = 3

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "PermissionRequest":
        return PermissionRequest(
            request_id=d["request_id"],
            agent_type=d.get("agent_type", "o_agent"),
            reason=d.get("reason", ""),
            requested_at=d.get("requested_at", 0.0),
            status=d.get("status", "pending"),
            resolved_at=d.get("resolved_at", 0.0),
            max_uses_requested=d.get("max_uses_requested", 3),
        )


class ServerGuard:
    """Manages permission tokens for server shutdown/restart by agents."""

    _instance = None
    _lock = Lock()

    # Cooldown: don't send duplicate permission request notifications
    REQUEST_COOLDOWN = 300  # 5 minutes between repeat requests from same agent

    def __init__(self):
        self._state_file = os.path.abspath(_GUARD_STATE_FILE)
        self._current_token: PermissionToken | None = None
        self._history: list[dict] = []
        self._server_pid: int = os.getpid()
        self._denied_log: list[dict] = []
        self._pending_requests: list[PermissionRequest] = []
        self._request_history: list[dict] = []
        self._last_request_time: dict[str, float] = {}  # agent_type -> last request time
        self._load_state()

    @classmethod
    def get(cls) -> "ServerGuard":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ------------------------------------------------------------------
    # Token management
    # ------------------------------------------------------------------

    def grant_token(self, max_uses: int = 3, granted_to: str = "") -> PermissionToken:
        """Grant a new permission token. Revokes any existing one."""
        if self._current_token and not self._current_token.revoked:
            self._revoke_current("superseded by new token")

        token = PermissionToken(
            token_id=secrets.token_hex(8),
            granted_at=time.time(),
            max_uses=max_uses,
            uses_remaining=max_uses,
            granted_to=granted_to,
        )
        self._current_token = token
        self._save_state()
        logger.info(f"Server guard token granted: {token.token_id} ({max_uses} uses) to={granted_to or 'all'}")
        return token

    def revoke_token(self, reason: str = "revoked by user") -> bool:
        """Revoke the current token immediately."""
        if self._current_token and not self._current_token.revoked:
            self._revoke_current(reason)
            self._save_state()
            return True
        return False

    def _revoke_current(self, reason: str):
        if self._current_token:
            self._current_token.revoked = True
            self._current_token.revoked_at = time.time()
            self._current_token.audit.append({
                "action": "revoked",
                "reason": reason,
                "at": time.time(),
            })
            self._history.append(self._current_token.to_dict())

    # ------------------------------------------------------------------
    # Permission checking
    # ------------------------------------------------------------------

    def check_command(self, command: str, agent_type: str = "o_agent") -> dict:
        """
        Check if a command is a server-killing operation.
        Returns:
            {
                "is_server_kill": bool,
                "allowed": bool,
                "reason": str,
                "uses_remaining": int,
            }
        """
        if not self._is_server_kill(command):
            return {
                "is_server_kill": False,
                "allowed": True,
                "reason": "not a server operation",
                "uses_remaining": self._uses_remaining(),
            }

        # It IS a server kill — acquire lock for atomic token check+decrement
        with self._lock:
            return self._check_command_locked(command, agent_type)

    def _check_command_locked(self, command: str, agent_type: str) -> dict:
        """Token check+decrement under lock — prevents race conditions."""
        token = self._current_token
        if token is None:
            self._log_denied(command, "no permission token — ask user to grant one", agent_type)
            self._auto_request_permission(agent_type, f"Need to restart server (no token): {command[:100]}")
            return {
                "is_server_kill": True,
                "allowed": False,
                "reason": (
                    "SERVER SHUTDOWN BLOCKED: No permission token. "
                    "A permission request has been sent to the user via notification. "
                    "Wait for approval before retrying."
                ),
                "uses_remaining": 0,
            }

        if token.revoked:
            self._log_denied(command, "token revoked by user", agent_type)
            self._auto_request_permission(agent_type, f"Token revoked, need restart: {command[:100]}")
            return {
                "is_server_kill": True,
                "allowed": False,
                "reason": (
                    "SERVER SHUTDOWN BLOCKED: Your permission token was revoked. "
                    "A permission request has been sent to the user via notification."
                ),
                "uses_remaining": 0,
            }

        if token.uses_remaining <= 0:
            self._log_denied(command, f"token exhausted ({token.max_uses} uses consumed)", agent_type)
            self._auto_request_permission(agent_type, f"Token exhausted, need restart: {command[:100]}")
            return {
                "is_server_kill": True,
                "allowed": False,
                "reason": (
                    f"SERVER SHUTDOWN BLOCKED: You have used all {token.max_uses} "
                    f"permitted shutdowns. A permission request has been sent to the user."
                ),
                "uses_remaining": 0,
            }

        # Check if token is restricted to a specific agent type
        if token.granted_to and token.granted_to != agent_type:
            self._log_denied(command, f"token restricted to {token.granted_to}", agent_type)
            self._auto_request_permission(agent_type, f"Token restricted, need own token: {command[:100]}")
            return {
                "is_server_kill": True,
                "allowed": False,
                "reason": (
                    f"SERVER SHUTDOWN BLOCKED: Token is restricted to {token.granted_to}. "
                    f"A permission request has been sent for {agent_type}."
                ),
                "uses_remaining": 0,
            }

        # Permission granted — consume one use
        token.uses_remaining -= 1
        token.audit.append({
            "action": "used",
            "command": command[:200],
            "agent_type": agent_type,
            "at": time.time(),
            "uses_remaining": token.uses_remaining,
        })
        self._save_state()

        # Notify if this was the last use
        if token.uses_remaining == 0:
            self._emit_notification(
                ntype="warning",
                title="Server Guard: All restart uses consumed",
                message=(
                    f"Agent '{agent_type}' used the last restart permission. "
                    f"Token {token.token_id} is now exhausted. "
                    f"Grant a new token from the Security tab if needed."
                ),
                group="server_guard",
                priority=20,
            )

        return {
            "is_server_kill": True,
            "allowed": True,
            "reason": (
                f"Shutdown permitted. {token.uses_remaining} of {token.max_uses} "
                f"uses remaining on token {token.token_id}."
            ),
            "uses_remaining": token.uses_remaining,
        }

    def _is_server_kill(self, command: str) -> bool:
        """Detect if a command would kill the server process."""
        pid = str(self._server_pid)
        for pattern in _KILL_PATTERNS:
            # Substitute {pid} placeholder with actual PID
            pat_str = pattern.pattern.replace("{pid}", re.escape(pid))
            if re.search(pat_str, command):
                return True
        return False

    def _uses_remaining(self) -> int:
        if self._current_token and not self._current_token.revoked:
            return self._current_token.uses_remaining
        return 0

    def _log_denied(self, command: str, reason: str, agent_type: str = ""):
        entry = {
            "command": command[:300],
            "reason": reason,
            "agent_type": agent_type,
            "at": time.time(),
        }
        self._denied_log.append(entry)
        # Keep only last 50 denials
        if len(self._denied_log) > 50:
            self._denied_log = self._denied_log[-50:]
        self._save_state()

    # ------------------------------------------------------------------
    # Permission request workflow
    # ------------------------------------------------------------------

    def request_permission(self, agent_type: str, reason: str, max_uses: int = 3) -> dict:
        """
        Agent requests a new restart permission token from the user.
        Sends a high-priority notification to the bell icon.
        Returns the request status.
        """
        if agent_type not in AGENT_TYPES:
            return {"status": "rejected", "reason": f"Unknown agent type: {agent_type}"}

        # Check cooldown — don't spam the user
        last_req = self._last_request_time.get(agent_type, 0)
        if time.time() - last_req < self.REQUEST_COOLDOWN:
            remaining = int(self.REQUEST_COOLDOWN - (time.time() - last_req))
            return {
                "status": "cooldown",
                "reason": f"Wait {remaining}s before requesting again",
                "seconds_remaining": remaining,
            }

        # Check if there's already a pending request from this agent
        for req in self._pending_requests:
            if req.agent_type == agent_type and req.status == "pending":
                return {
                    "status": "already_pending",
                    "request_id": req.request_id,
                    "reason": "You already have a pending permission request",
                }

        # Create the request
        req = PermissionRequest(
            request_id=secrets.token_hex(6),
            agent_type=agent_type,
            reason=reason[:500],
            requested_at=time.time(),
            max_uses_requested=min(max_uses, 10),
        )
        self._pending_requests.append(req)
        self._last_request_time[agent_type] = time.time()
        self._save_state()

        # Emit high-priority notification to the UI bell icon
        self._emit_notification(
            ntype="warning",
            title=f"Restart Permission Requested: {agent_type}",
            message=(
                f"Agent '{agent_type}' is requesting {req.max_uses_requested} server "
                f"restart permissions. Reason: {reason[:200]}"
            ),
            detail=(
                f"<div style='margin-top:8px'>"
                f"<b>Agent:</b> {agent_type}<br>"
                f"<b>Reason:</b> {reason[:300]}<br>"
                f"<b>Uses requested:</b> {req.max_uses_requested}<br>"
                f"<b>Request ID:</b> {req.request_id}<br>"
                f"<br>"
                f"<b>Go to Security &gt; Server Guard to approve or deny.</b>"
                f"</div>"
            ),
            group="server_guard_request",
            priority=20,
        )

        logger.info(f"Permission request created: {req.request_id} from {agent_type}")
        return {
            "status": "pending",
            "request_id": req.request_id,
            "message": (
                "Permission request sent to user. Check notifications/Security tab. "
                "Wait for approval before attempting restart."
            ),
        }

    def _auto_request_permission(self, agent_type: str, reason: str):
        """
        Automatically request permission when a command is denied.
        Respects cooldown to avoid notification spam.
        """
        last_req = self._last_request_time.get(agent_type, 0)
        if time.time() - last_req < self.REQUEST_COOLDOWN:
            return  # Still in cooldown

        # Check if already pending
        for req in self._pending_requests:
            if req.agent_type == agent_type and req.status == "pending":
                return  # Already has a pending request

        self.request_permission(agent_type, reason)

    def approve_request(self, request_id: str, max_uses: int | None = None) -> dict:
        """User approves a permission request — grants a new token."""
        for req in self._pending_requests:
            if req.request_id == request_id and req.status == "pending":
                uses = max_uses if max_uses is not None else req.max_uses_requested
                token = self.grant_token(max_uses=uses, granted_to=req.agent_type)
                req.status = "approved"
                req.resolved_at = time.time()
                self._request_history.append(req.to_dict())
                self._pending_requests = [
                    r for r in self._pending_requests if r.request_id != request_id
                ]
                self._save_state()

                # Notify the agent (and user) that permission was granted
                self._emit_notification(
                    ntype="success",
                    title=f"Restart Permission Granted: {req.agent_type}",
                    message=(
                        f"Agent '{req.agent_type}' has been granted {uses} server "
                        f"restart permissions (token: {token.token_id})."
                    ),
                    group="server_guard",
                    priority=10,
                )

                logger.info(f"Request {request_id} approved: token {token.token_id} granted to {req.agent_type}")
                return {
                    "status": "approved",
                    "token_id": token.token_id,
                    "max_uses": uses,
                    "agent_type": req.agent_type,
                }

        return {"status": "not_found", "reason": f"No pending request with ID {request_id}"}

    def deny_request(self, request_id: str, reason: str = "denied by user") -> dict:
        """User denies a permission request."""
        for req in self._pending_requests:
            if req.request_id == request_id and req.status == "pending":
                req.status = "denied"
                req.resolved_at = time.time()
                self._request_history.append(req.to_dict())
                self._pending_requests = [
                    r for r in self._pending_requests if r.request_id != request_id
                ]
                self._save_state()

                self._emit_notification(
                    ntype="info",
                    title=f"Restart Permission Denied: {req.agent_type}",
                    message=f"Request from '{req.agent_type}' was denied. Reason: {reason}",
                    group="server_guard",
                    priority=10,
                )

                logger.info(f"Request {request_id} denied: {reason}")
                return {
                    "status": "denied",
                    "agent_type": req.agent_type,
                    "reason": reason,
                }

        return {"status": "not_found", "reason": f"No pending request with ID {request_id}"}

    def get_pending_requests(self) -> list[dict]:
        """Return all pending permission requests."""
        # Expire requests older than 1 hour
        cutoff = time.time() - 3600
        expired = []
        active = []
        for req in self._pending_requests:
            if req.status == "pending" and req.requested_at < cutoff:
                req.status = "expired"
                req.resolved_at = time.time()
                expired.append(req)
                self._request_history.append(req.to_dict())
            else:
                active.append(req)
        if expired:
            self._pending_requests = active
            self._save_state()

        return [r.to_dict() for r in self._pending_requests if r.status == "pending"]

    # ------------------------------------------------------------------
    # Server restart operations
    # ------------------------------------------------------------------

    def restart_server(self, agent_type: str = "o_agent", reason: str = "") -> dict:
        """
        Server restart — DISABLED to prevent crash loops (stability mode).
        No agent can restart the server. Manual restart only.
        """
        logger.info(f"Server restart BLOCKED (stability mode). Agent: {agent_type}, Reason: {reason}")
        return {
            "status": "blocked",
            "reason": "Server restart is disabled (stability mode). Manual restart only.",
            "uses_remaining": 0,
        }

    def check_server_health(self) -> dict:
        """Check if the server process is healthy. Used by daemon."""
        import urllib.request
        try:
            req = urllib.request.Request("http://localhost:9009/", method="HEAD")
            with urllib.request.urlopen(req, timeout=5) as resp:
                return {"healthy": True, "status_code": resp.status}
        except Exception as e:
            return {"healthy": False, "error": str(e)}

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------

    def _emit_notification(self, ntype: str, title: str, message: str,
                           group: str = "server_guard", priority: int = 20,
                           detail: str = ""):
        """Emit a notification via the UI bell icon system."""
        try:
            from python.helpers.notification import NotificationManager
            NotificationManager.send_notification(
                type=ntype,
                priority=priority,
                title=title,
                message=message,
                detail=detail,
                display_time=10,
                group=group,
            )
        except Exception as e:
            # Notification system may not be available (e.g. during startup)
            logger.warning(f"Could not emit notification: {e}")

    # ------------------------------------------------------------------
    # Status / info
    # ------------------------------------------------------------------

    def get_status(self) -> dict:
        token = self._current_token
        return {
            "server_pid": self._server_pid,
            "has_token": token is not None and not token.revoked and token.uses_remaining > 0,
            "token": token.to_dict() if token else None,
            "uses_remaining": self._uses_remaining(),
            "denied_count": len(self._denied_log),
            "recent_denials": self._denied_log[-5:],
            "history_count": len(self._history),
            "pending_requests": [r.to_dict() for r in self._pending_requests if r.status == "pending"],
            "pending_count": sum(1 for r in self._pending_requests if r.status == "pending"),
            "request_history": self._request_history[-10:],
        }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save_state(self):
        state = {
            "current_token": self._current_token.to_dict() if self._current_token else None,
            "history": self._history[-20:],  # keep last 20 tokens
            "denied_log": self._denied_log[-50:],
            "server_pid": self._server_pid,
            "pending_requests": [r.to_dict() for r in self._pending_requests],
            "request_history": self._request_history[-50:],
            "last_request_times": self._last_request_time,
        }
        try:
            os.makedirs(os.path.dirname(self._state_file), exist_ok=True)
            with open(self._state_file, "w") as f:
                json.dump(state, f, indent=2)
        except Exception:
            pass  # best-effort persistence

    def _load_state(self):
        try:
            if os.path.exists(self._state_file):
                with open(self._state_file, "r") as f:
                    state = json.load(f)
                if state.get("current_token"):
                    self._current_token = PermissionToken.from_dict(state["current_token"])
                self._history = state.get("history", [])
                self._denied_log = state.get("denied_log", [])
                # Load pending requests
                for rd in state.get("pending_requests", []):
                    self._pending_requests.append(PermissionRequest.from_dict(rd))
                self._request_history = state.get("request_history", [])
                self._last_request_time = state.get("last_request_times", {})
        except Exception:
            pass  # start fresh on error
