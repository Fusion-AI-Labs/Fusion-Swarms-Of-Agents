"""
Tools V1 API - REST endpoints for Fusion Swarms file operations and process management.

Routes all operations through the Rust WebSocket bridge for low-latency execution.
Endpoint pattern: POST /tools_v1 with {"action": "...", "params": {...}}
"""

import flask
from flask import request, jsonify
from python.helpers.api import ApiHandler
from python.helpers.rust_bridge import get_bridge
from python.helpers.audit import audit_log
import asyncio
import logging
import uuid

logger = logging.getLogger("FusionToolsV1")


class ToolsV1API(ApiHandler):
    def __init__(self, app: flask.Flask, lock):
        super().__init__(app, lock)

    @staticmethod
    def get_methods():
        return ["POST"]

    @staticmethod
    def requires_csrf():
        return True

    @staticmethod
    def requires_auth():
        return True

    VALID_ACTIONS = {
        # File operations (P2-001 to P2-007)
        "file_read",
        "file_write",
        "file_edit",
        "list_dir",
        "glob",
        "grep_file",
        "grep_content",
        # Process operations (P2-008)
        "bash",
        "spawn_process",
        "kill_process",
        "process_status",
        # Git operations (P2-009)
        "git_status",
        "git_diff",
        "git_commit",
        "git_checkpoint",
        # System
        "ping",
        "health",
    }

    WRITE_ACTIONS = {"file_write", "file_edit", "bash", "spawn_process", "kill_process", "git_commit", "git_checkpoint"}

    async def process(self, input, request):
        action = input.get("action", "")
        params = input.get("params", {})
        request_id = input.get("request_id", str(uuid.uuid4()))

        if not action:
            return {"ok": False, "error": "Missing 'action' field"}, 400

        if action not in self.VALID_ACTIONS:
            return {"ok": False, "error": f"Unknown action: {action}"}, 400

        bridge = get_bridge()

        try:
            # Route to appropriate handler
            if action == "file_read":
                result = await bridge.file_read(
                    file_path=params.get("file_path", ""),
                    start_line=params.get("start_line"),
                    end_line=params.get("end_line"),
                )
            elif action == "file_write":
                result = await bridge.file_write(
                    file_path=params.get("file_path", ""),
                    content=params.get("content", ""),
                    create_dirs=params.get("create_dirs", True),
                )
            elif action == "file_edit":
                result = await bridge.file_edit(
                    file_path=params.get("file_path", ""),
                    old_string=params.get("old_string", ""),
                    new_string=params.get("new_string", ""),
                    replace_all=params.get("replace_all", False),
                )
            elif action == "list_dir":
                result = await bridge.list_dir(
                    path=params.get("path", "."),
                    max_depth=params.get("max_depth", 3),
                )
            elif action == "glob":
                result = await bridge.glob(
                    pattern=params.get("pattern", ""),
                    path=params.get("path"),
                )
            elif action == "grep_file":
                result = await bridge.grep_files(
                    pattern=params.get("pattern", ""),
                    path=params.get("path"),
                )
            elif action == "grep_content":
                result = await bridge.grep_content(
                    pattern=params.get("pattern", ""),
                    path=params.get("path"),
                )
            elif action == "bash":
                result = await bridge.bash(
                    command=params.get("command", ""),
                    cwd=params.get("cwd"),
                    timeout_ms=params.get("timeout_ms", 120000),
                )
            elif action == "spawn_process":
                result = await bridge.spawn_process(
                    command=params.get("command", ""),
                    args=params.get("args"),
                    cwd=params.get("cwd"),
                )
            elif action == "kill_process":
                result = await bridge.kill_process(pid=params.get("pid", 0))
            elif action == "process_status":
                result = await bridge.process_status(pid=params.get("pid", 0))
            elif action == "git_status":
                result = await _git_status(bridge)
            elif action == "git_diff":
                result = await _git_diff(bridge, params)
            elif action == "git_commit":
                result = await _git_commit(bridge, params)
            elif action == "git_checkpoint":
                result = await _git_checkpoint(bridge, params)
            elif action == "ping":
                result = await bridge.ping()
            elif action == "health":
                result = await bridge.health()
            else:
                result = {"success": False, "error": f"Unhandled action: {action}"}

            # Audit log
            is_write = action in self.WRITE_ACTIONS
            audit_log(
                action=action,
                params=params,
                result=result,
                request_id=request_id,
                remote_addr=request.remote_addr,
                is_write=is_write,
            )

            return {"ok": True, "action": action, "request_id": request_id, "result": result}

        except Exception as e:
            logger.error(f"Tools V1 error: {action} - {e}")
            audit_log(
                action=action,
                params=params,
                result={"error": str(e)},
                request_id=request_id,
                remote_addr=request.remote_addr,
                is_write=action in self.WRITE_ACTIONS,
            )
            return {"ok": False, "error": str(e), "request_id": request_id}, 500


# Git checkpoint operations (P2-009)

async def _git_status(bridge):
    """Get git status via bash."""
    return await bridge.bash("git status --porcelain")


async def _git_diff(bridge, params):
    """Get git diff."""
    staged = params.get("staged", False)
    cmd = "git diff --staged" if staged else "git diff"
    path = params.get("path")
    if path:
        cmd += f" -- {path}"
    return await bridge.bash(cmd)


async def _git_commit(bridge, params):
    """Create a git commit."""
    message = params.get("message", "")
    if not message:
        return {"success": False, "error": "Commit message required"}
    files = params.get("files")
    if files:
        add_cmd = "git add " + " ".join(f'"{f}"' for f in files)
        await bridge.bash(add_cmd)
    else:
        await bridge.bash("git add -A")
    return await bridge.bash(f'git commit -m "{message}"')


async def _git_checkpoint(bridge, params):
    """Create a named checkpoint (tag) at current state."""
    name = params.get("name", "")
    if not name:
        return {"success": False, "error": "Checkpoint name required"}
    message = params.get("message", f"Checkpoint: {name}")
    # Commit any pending changes first
    status = await bridge.bash("git status --porcelain")
    stdout = status.get("payload", {}).get("data", {}).get("stdout", "")
    if stdout.strip():
        await bridge.bash("git add -A")
        await bridge.bash(f'git commit -m "checkpoint: {name}"')
    # Create tag
    return await bridge.bash(f'git tag "{name}" -m "{message}"')
