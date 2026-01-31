"""
Audit Logging for Fusion Swarms Tool Operations.

Provides structured audit trail for all file operations and tool executions.
Logs to both Python logger and a rotating JSON audit file.
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

logger = logging.getLogger("FusionAudit")

# Audit log file location
_AUDIT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "logs")
_AUDIT_FILE = os.path.join(_AUDIT_DIR, "tool_audit.jsonl")

# Max audit file size before rotation (10MB)
_MAX_AUDIT_SIZE = 10 * 1024 * 1024


def audit_log(
    action: str,
    params: Dict[str, Any],
    result: Any,
    request_id: str = "",
    remote_addr: str = "",
    is_write: bool = False,
    approval_id: Optional[str] = None,
) -> None:
    """
    Log a tool operation to the audit trail.

    Args:
        action: The tool action performed
        params: Parameters passed to the action
        result: Result from the operation
        request_id: Unique request identifier
        remote_addr: IP address of the requester
        is_write: Whether this is a write/mutating operation
        approval_id: Approval ID for write operations (if applicable)
    """
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "params": _sanitize_params(params),
        "request_id": request_id,
        "remote_addr": remote_addr,
        "is_write": is_write,
        "approval_id": approval_id,
        "success": _extract_success(result),
    }

    # Log to Python logger
    level = "WARNING" if is_write else "INFO"
    log_line = (
        f"TOOL_AUDIT: {action} | "
        f"Write: {is_write} | "
        f"IP: {remote_addr} | "
        f"ReqID: {request_id} | "
        f"Success: {entry['success']}"
    )
    if is_write:
        logger.warning(log_line)
    else:
        logger.info(log_line)

    # Write to JSONL audit file
    _write_audit_entry(entry)


def _sanitize_params(params: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize parameters for logging - truncate large content."""
    sanitized = {}
    for key, value in params.items():
        if isinstance(value, str) and len(value) > 500:
            sanitized[key] = value[:500] + f"... ({len(value)} chars)"
        else:
            sanitized[key] = value
    return sanitized


def _extract_success(result: Any) -> bool:
    """Extract success status from result."""
    if isinstance(result, dict):
        if "success" in result:
            return bool(result["success"])
        if "error" in result:
            return False
        if "payload" in result:
            payload = result.get("payload", {})
            if isinstance(payload, dict):
                return payload.get("success", True)
    return True


def _write_audit_entry(entry: Dict[str, Any]) -> None:
    """Write an audit entry to the JSONL file."""
    try:
        os.makedirs(_AUDIT_DIR, exist_ok=True)

        # Rotate if needed
        if os.path.exists(_AUDIT_FILE) and os.path.getsize(_AUDIT_FILE) > _MAX_AUDIT_SIZE:
            rotated = _AUDIT_FILE + f".{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            os.rename(_AUDIT_FILE, rotated)

        with open(_AUDIT_FILE, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:
        logger.error(f"Failed to write audit entry: {e}")


def get_recent_audits(limit: int = 50, action_filter: Optional[str] = None) -> list:
    """Read recent audit entries from the log file."""
    entries = []
    try:
        if not os.path.exists(_AUDIT_FILE):
            return entries
        with open(_AUDIT_FILE, "r") as f:
            lines = f.readlines()
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                if action_filter and entry.get("action") != action_filter:
                    continue
                entries.append(entry)
                if len(entries) >= limit:
                    break
            except json.JSONDecodeError:
                continue
    except Exception as e:
        logger.error(f"Failed to read audit log: {e}")
    return entries
