"""
Claude Code Integration Backend — Permission modes, hooks, memory, skills,
subagents, checkpointing, and headless task execution.

Provides HTTP endpoints for managing Claude Code CLI configuration,
permission modes, lifecycle hooks, memory files, skills, sessions,
checkpoints, and sandboxed execution.
"""

import logging
import time
import uuid
from typing import Any, Dict, List

logger = logging.getLogger("FusionClaudeCodeAPI")

# In-memory storage (would be persisted in production)
_hooks: List[Dict[str, Any]] = [
    {
        "id": "hook-pretools-1",
        "event": "PreToolUse",
        "pattern": "Bash",
        "command": "echo 'Pre-tool check'",
        "enabled": True,
        "created_at": time.time(),
    },
]

_sessions: List[Dict[str, Any]] = []
_checkpoints: List[Dict[str, Any]] = []
_tasks: List[Dict[str, Any]] = []

_permission_mode: Dict[str, Any] = {
    "mode": "default",
    "allowed_modes": ["default", "plan", "acceptEdits", "dontAsk"],
    "updated_at": time.time(),
}

_sandbox_config: Dict[str, Any] = {
    "enabled": True,
    "type": "container",
    "network_access": False,
    "allowed_paths": ["/tmp", "/workspace"],
    "max_runtime_seconds": 300,
    "updated_at": time.time(),
}


def register_claude_code_routes(app):
    """Register Claude Code integration API routes."""

    @app.route("/api/claude-code/status", methods=["GET"])
    async def claude_code_status():
        """Check Claude Code CLI availability and version."""
        import shutil
        import subprocess

        cli_path = shutil.which("claude")
        available = cli_path is not None
        version = None
        if available:
            try:
                result = subprocess.run(
                    [cli_path, "--version"],
                    capture_output=True, text=True, timeout=10,
                )
                version = result.stdout.strip() or result.stderr.strip()
            except Exception as exc:
                version = f"error: {exc}"
        return {
            "available": available,
            "cli_path": cli_path,
            "version": version,
            "permission_mode": _permission_mode["mode"],
            "sandbox_enabled": _sandbox_config["enabled"],
        }

    @app.route("/api/claude-code/config", methods=["GET"])
    async def claude_code_config():
        """Read ~/.claude.json config (secrets redacted)."""
        import json
        import os

        config_path = os.path.expanduser("~/.claude.json")
        if not os.path.isfile(config_path):
            return {"error": "Config file not found", "path": config_path}, 404
        try:
            with open(config_path, "r") as fh:
                raw = json.load(fh)
        except Exception as exc:
            return {"error": f"Failed to read config: {exc}"}, 500
        # Redact anything that looks like a secret
        safe = {}
        secret_keys = {"api_key", "apiKey", "token", "secret", "password"}
        for key, val in raw.items():
            if any(s in key.lower() for s in secret_keys):
                safe[key] = "***REDACTED***"
            else:
                safe[key] = val
        return {"config": safe, "path": config_path}

    @app.route("/api/claude-code/permissions", methods=["GET"])
    async def claude_code_permissions_get():
        """Get current permission mode."""
        return {
            "mode": _permission_mode["mode"],
            "allowed_modes": _permission_mode["allowed_modes"],
            "updated_at": _permission_mode["updated_at"],
        }

    @app.route("/api/claude-code/permissions", methods=["POST"])
    async def claude_code_permissions_set():
        """Set permission mode (default/plan/acceptEdits/dontAsk)."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        mode = data.get("mode")
        if not mode:
            return {"error": "Missing 'mode' field"}, 400
        if mode not in _permission_mode["allowed_modes"]:
            return {
                "error": f"Invalid mode '{mode}'",
                "allowed": _permission_mode["allowed_modes"],
            }, 400
        _permission_mode["mode"] = mode
        _permission_mode["updated_at"] = time.time()
        return {"status": "updated", "mode": mode}

    @app.route("/api/claude-code/hooks", methods=["GET"])
    async def claude_code_hooks_list():
        """List configured hooks."""
        return {"hooks": _hooks, "count": len(_hooks)}

    @app.route("/api/claude-code/hooks", methods=["POST"])
    async def claude_code_hooks_upsert():
        """Add or update a hook (PreToolUse, PostToolUse, Notification, etc.)."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        event = data.get("event")
        if not event:
            return {"error": "Missing 'event' field"}, 400
        valid_events = [
            "PreToolUse", "PostToolUse", "Notification",
            "Stop", "SubagentStop",
        ]
        if event not in valid_events:
            return {"error": f"Invalid event '{event}'", "valid": valid_events}, 400
        hook_id = data.get("id")
        existing = None
        if hook_id:
            for h in _hooks:
                if h["id"] == hook_id:
                    existing = h
                    break
        if existing:
            existing["event"] = event
            existing["pattern"] = data.get("pattern", existing.get("pattern", "*"))
            existing["command"] = data.get("command", existing.get("command", ""))
            existing["enabled"] = data.get("enabled", existing.get("enabled", True))
            return {"status": "updated", "hook": existing}
        new_hook = {
            "id": f"hook-{str(uuid.uuid4())[:8]}",
            "event": event,
            "pattern": data.get("pattern", "*"),
            "command": data.get("command", ""),
            "enabled": data.get("enabled", True),
            "created_at": time.time(),
        }
        _hooks.append(new_hook)
        return {"status": "created", "hook": new_hook}, 201

    @app.route("/api/claude-code/memory", methods=["GET"])
    async def claude_code_memory_list():
        """List memory files (CLAUDE.md, CLAUDE.local.md)."""
        import os

        search_dirs = [
            os.path.expanduser("~"),
            os.getcwd(),
        ]
        memory_files = []
        target_names = ["CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"]
        for d in search_dirs:
            for name in target_names:
                fp = os.path.join(d, name)
                if os.path.isfile(fp):
                    stat = os.stat(fp)
                    memory_files.append({
                        "path": fp,
                        "name": name,
                        "directory": d,
                        "size_bytes": stat.st_size,
                        "modified_at": stat.st_mtime,
                    })
        return {"memory_files": memory_files, "count": len(memory_files)}

    @app.route("/api/claude-code/memory", methods=["POST"])
    async def claude_code_memory_update():
        """Update memory file content."""
        from flask import request
        import os

        data = request.json if hasattr(request, "json") else {}
        file_path = data.get("path")
        content = data.get("content")
        if not file_path or content is None:
            return {"error": "Missing 'path' or 'content' field"}, 400
        file_path = os.path.expanduser(file_path)
        # Safety: only allow writing known memory file names
        basename = os.path.basename(file_path)
        if basename not in ("CLAUDE.md", "CLAUDE.local.md"):
            return {"error": f"Refusing to write to '{basename}' — not a memory file"}, 403
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w") as fh:
                fh.write(content)
        except Exception as exc:
            return {"error": f"Write failed: {exc}"}, 500
        return {"status": "written", "path": file_path, "size_bytes": len(content)}

    @app.route("/api/claude-code/skills", methods=["GET"])
    async def claude_code_skills_list():
        """List available skills (SKILL.md files) in the project tree."""
        import os

        base_dirs = [os.getcwd(), os.path.expanduser("~/.claude")]
        skills = []
        for base in base_dirs:
            if not os.path.isdir(base):
                continue
            for root, _dirs, files in os.walk(base):
                for fname in files:
                    if fname.upper().startswith("SKILL") and fname.endswith(".md"):
                        fp = os.path.join(root, fname)
                        stat = os.stat(fp)
                        # Read first line as the skill title
                        title = fname
                        try:
                            with open(fp, "r") as fh:
                                first = fh.readline().strip().lstrip("#").strip()
                                if first:
                                    title = first
                        except Exception:
                            pass
                        skills.append({
                            "path": fp,
                            "filename": fname,
                            "title": title,
                            "size_bytes": stat.st_size,
                        })
                # Limit walk depth to 4 levels
                depth = root.replace(base, "").count(os.sep)
                if depth >= 4:
                    _dirs.clear()
        return {"skills": skills, "count": len(skills)}

    @app.route("/api/claude-code/task", methods=["POST"])
    async def claude_code_task_run():
        """Run a Claude Code task headlessly (-p flag)."""
        from flask import request
        import subprocess
        import shutil

        data = request.json if hasattr(request, "json") else {}
        prompt = data.get("prompt")
        if not prompt:
            return {"error": "Missing 'prompt' field"}, 400
        cli_path = shutil.which("claude")
        if not cli_path:
            return {"error": "Claude Code CLI not found on PATH"}, 503
        task_id = str(uuid.uuid4())[:8]
        allowed_tools = data.get("allowed_tools")
        model = data.get("model")
        cmd = [cli_path, "-p", prompt, "--output-format", "json"]
        if _permission_mode["mode"] != "default":
            cmd.extend(["--permission-mode", _permission_mode["mode"]])
        if allowed_tools:
            cmd.extend(["--allowedTools", ",".join(allowed_tools)])
        if model:
            cmd.extend(["--model", model])
        started_at = time.time()
        try:
            result = subprocess.run(
                cmd,
                capture_output=True, text=True,
                timeout=data.get("timeout", 120),
                cwd=data.get("cwd"),
            )
            task_record = {
                "id": task_id,
                "prompt": prompt,
                "status": "completed" if result.returncode == 0 else "failed",
                "exit_code": result.returncode,
                "stdout": result.stdout[:10000],
                "stderr": result.stderr[:2000],
                "started_at": started_at,
                "completed_at": time.time(),
            }
        except subprocess.TimeoutExpired:
            task_record = {
                "id": task_id,
                "prompt": prompt,
                "status": "timeout",
                "exit_code": -1,
                "stdout": "",
                "stderr": "Task timed out",
                "started_at": started_at,
                "completed_at": time.time(),
            }
        except Exception as exc:
            task_record = {
                "id": task_id,
                "prompt": prompt,
                "status": "error",
                "exit_code": -1,
                "stdout": "",
                "stderr": str(exc),
                "started_at": started_at,
                "completed_at": time.time(),
            }
        _tasks.append(task_record)
        code = 200 if task_record["status"] == "completed" else 500
        return {"task": task_record}, code

    @app.route("/api/claude-code/sessions", methods=["GET"])
    async def claude_code_sessions_list():
        """List recent sessions."""
        from flask import request

        limit = int(request.args.get("limit", 50))
        import os
        import json

        sessions_dir = os.path.expanduser("~/.claude/sessions")
        if os.path.isdir(sessions_dir):
            found = []
            for entry in sorted(os.listdir(sessions_dir), reverse=True)[:limit]:
                meta_path = os.path.join(sessions_dir, entry, "meta.json")
                record = {"id": entry, "path": os.path.join(sessions_dir, entry)}
                if os.path.isfile(meta_path):
                    try:
                        with open(meta_path, "r") as fh:
                            record["meta"] = json.load(fh)
                    except Exception:
                        record["meta"] = None
                found.append(record)
            return {"sessions": found, "count": len(found)}
        # Fallback to in-memory
        return {"sessions": _sessions[:limit], "count": len(_sessions)}

    @app.route("/api/claude-code/sessions/resume", methods=["POST"])
    async def claude_code_sessions_resume():
        """Resume a session (-r flag)."""
        from flask import request
        import shutil
        import subprocess

        data = request.json if hasattr(request, "json") else {}
        session_id = data.get("session_id")
        if not session_id:
            return {"error": "Missing 'session_id' field"}, 400
        cli_path = shutil.which("claude")
        if not cli_path:
            return {"error": "Claude Code CLI not found on PATH"}, 503
        prompt = data.get("prompt", "")
        cmd = [cli_path, "-r", session_id, "--output-format", "json"]
        if prompt:
            cmd.extend(["-p", prompt])
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=data.get("timeout", 120),
            )
            return {
                "status": "resumed",
                "session_id": session_id,
                "exit_code": result.returncode,
                "stdout": result.stdout[:10000],
                "stderr": result.stderr[:2000],
            }
        except Exception as exc:
            return {"error": f"Resume failed: {exc}"}, 500

    @app.route("/api/claude-code/checkpoints", methods=["GET"])
    async def claude_code_checkpoints_list():
        """List checkpoints for the current or specified session."""
        from flask import request

        session_id = request.args.get("session_id")
        if session_id:
            filtered = [c for c in _checkpoints if c.get("session_id") == session_id]
        else:
            filtered = _checkpoints
        return {"checkpoints": filtered, "count": len(filtered)}

    @app.route("/api/claude-code/checkpoints/rewind", methods=["POST"])
    async def claude_code_checkpoints_rewind():
        """Rewind to a specific checkpoint."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        checkpoint_id = data.get("checkpoint_id")
        if not checkpoint_id:
            return {"error": "Missing 'checkpoint_id' field"}, 400
        target = None
        for cp in _checkpoints:
            if cp["id"] == checkpoint_id:
                target = cp
                break
        if not target:
            return {"error": f"Checkpoint '{checkpoint_id}' not found"}, 404
        target["rewound_at"] = time.time()
        return {
            "status": "rewound",
            "checkpoint": target,
            "message": f"Rewound to checkpoint {checkpoint_id}",
        }

    @app.route("/api/claude-code/sandbox", methods=["GET"])
    async def claude_code_sandbox_get():
        """Get sandbox configuration."""
        return {"sandbox": _sandbox_config}

    @app.route("/api/claude-code/sandbox", methods=["POST"])
    async def claude_code_sandbox_set():
        """Update sandbox settings."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        if "enabled" in data:
            _sandbox_config["enabled"] = bool(data["enabled"])
        if "type" in data:
            allowed_types = ["container", "none", "firewall"]
            if data["type"] not in allowed_types:
                return {"error": f"Invalid type, must be one of {allowed_types}"}, 400
            _sandbox_config["type"] = data["type"]
        if "network_access" in data:
            _sandbox_config["network_access"] = bool(data["network_access"])
        if "allowed_paths" in data:
            _sandbox_config["allowed_paths"] = list(data["allowed_paths"])
        if "max_runtime_seconds" in data:
            _sandbox_config["max_runtime_seconds"] = int(data["max_runtime_seconds"])
        _sandbox_config["updated_at"] = time.time()
        return {"status": "updated", "sandbox": _sandbox_config}

    logger.info("Claude Code integration API routes registered")
