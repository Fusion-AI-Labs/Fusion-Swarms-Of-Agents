"""
Codex IDE Integration
Bridges Fusion Swarms dashboard <-> Codex CLI for AI-assisted coding.

Codex IDE is a VS Code extension / CLI that provides:
  - Chat in-editor with file context
  - Agent mode: read files, make edits, run commands
  - Cloud delegation: kick off cloud tasks
  - Code review (/review)
  - Web search tool
  - Model switching and reasoning effort controls

This module exposes REST endpoints so the Fusion Swarms dashboard
can drive Codex CLI capabilities programmatically.
"""

import subprocess
import shutil
import os
import json
import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("FusionCodex")

PROJECT_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Configuration (from environment or sensible defaults)
# ---------------------------------------------------------------------------
CODEX_BINARY = os.getenv("CODEX_BINARY", "codex")
CODEX_TIMEOUT = int(os.getenv("CODEX_TIMEOUT", "120"))
CODEX_CONFIG_DIR = Path(os.getenv("CODEX_CONFIG_DIR", Path.home() / ".codex"))

# ---------------------------------------------------------------------------
# In-memory task tracking
# ---------------------------------------------------------------------------
_tasks: dict = {}
_cloud_tasks: dict = {}

# ---------------------------------------------------------------------------
# In-memory settings (runtime overrides, not persisted)
# ---------------------------------------------------------------------------
_settings: dict = {
    "default_model": "codex-mini-latest",
    "reasoning_effort": "medium",
    "auto_approve": False,
    "sandbox_mode": True,
    "notify_on_complete": True,
    "max_turns": 20,
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _codex_available() -> tuple[bool, str | None]:
    """Check if the Codex CLI binary is on PATH and reachable."""
    binary_path = shutil.which(CODEX_BINARY)
    if not binary_path:
        return False, None
    return True, binary_path


def _run_codex(args: list[str], timeout: int | None = None, cwd: str | None = None) -> dict:
    """
    Run a Codex CLI command and return structured output.
    Handles timeouts and missing-binary errors gracefully.
    """
    available, binary_path = _codex_available()
    if not available:
        return {
            "ok": False,
            "error": f"Codex CLI binary '{CODEX_BINARY}' not found on PATH",
            "hint": "Install Codex CLI: https://github.com/openai/codex",
        }

    cmd = [binary_path] + args
    effective_timeout = timeout or CODEX_TIMEOUT
    effective_cwd = cwd or str(PROJECT_ROOT)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=effective_timeout,
            cwd=effective_cwd,
        )

        # Try to parse stdout as JSON first
        stdout = result.stdout.strip()
        parsed_output = None
        if stdout:
            try:
                parsed_output = json.loads(stdout)
            except json.JSONDecodeError:
                parsed_output = stdout

        return {
            "ok": result.returncode == 0,
            "returncode": result.returncode,
            "output": parsed_output,
            "stderr": result.stderr.strip() if result.stderr else None,
        }

    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": f"Codex CLI timed out after {effective_timeout}s",
        }
    except PermissionError:
        return {
            "ok": False,
            "error": f"Permission denied executing '{binary_path}'",
        }
    except OSError as exc:
        return {
            "ok": False,
            "error": f"OS error running Codex CLI: {exc}",
        }


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_codex_routes(app):
    """Register Codex IDE integration API routes."""

    @app.route("/api/codex/status", methods=["GET"])
    async def codex_status():
        """
        Check if Codex CLI is available and return version info.
        Returns binary path, version string, and installation status.
        """
        available, binary_path = _codex_available()

        if not available:
            return {
                "status": "not_installed",
                "available": False,
                "binary": CODEX_BINARY,
                "error": "Codex CLI not found on PATH",
                "hint": "Install Codex CLI: https://github.com/openai/codex",
                "checked_at": _now_iso(),
            }

        # Try to get version
        version_result = _run_codex(["--version"], timeout=10)

        version_string = None
        if version_result["ok"] and version_result.get("output"):
            version_string = (
                version_result["output"]
                if isinstance(version_result["output"], str)
                else str(version_result["output"])
            )

        return {
            "status": "ok",
            "available": True,
            "binary": binary_path,
            "version": version_string,
            "config_dir": str(CODEX_CONFIG_DIR),
            "config_exists": CODEX_CONFIG_DIR.is_dir(),
            "project_root": str(PROJECT_ROOT),
            "active_tasks": len([t for t in _tasks.values() if t.get("status") == "running"]),
            "checked_at": _now_iso(),
        }

    @app.route("/api/codex/config", methods=["GET"])
    async def codex_get_config():
        """
        Return Codex config from ~/.codex/ directory.
        Reads config.toml or config.json if present, without exposing secrets.
        """
        config_data = {}
        config_source = None

        # Check for config.toml
        toml_path = CODEX_CONFIG_DIR / "config.toml"
        json_path = CODEX_CONFIG_DIR / "config.json"

        if toml_path.is_file():
            config_source = str(toml_path)
            try:
                raw = toml_path.read_text(encoding="utf-8")
                # Basic TOML parsing for simple key=value pairs
                # (avoids adding tomllib dependency for older Python)
                for line in raw.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or line.startswith("["):
                        continue
                    if "=" in line:
                        key, _, value = line.partition("=")
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        # Mask anything that looks like a key/token/secret
                        if any(s in key.lower() for s in ("key", "token", "secret", "password")):
                            config_data[key] = "***masked***"
                        else:
                            config_data[key] = value
            except Exception as exc:
                return {
                    "status": "error",
                    "config_path": config_source,
                    "error": f"Failed to read config.toml: {exc}",
                }, 500

        elif json_path.is_file():
            config_source = str(json_path)
            try:
                raw = json_path.read_text(encoding="utf-8")
                data = json.loads(raw)
                if isinstance(data, dict):
                    for key, value in data.items():
                        if any(s in key.lower() for s in ("key", "token", "secret", "password")):
                            config_data[key] = "***masked***"
                        else:
                            config_data[key] = value
                else:
                    config_data = data
            except Exception as exc:
                return {
                    "status": "error",
                    "config_path": config_source,
                    "error": f"Failed to read config.json: {exc}",
                }, 500

        else:
            return {
                "status": "ok",
                "config_dir": str(CODEX_CONFIG_DIR),
                "config_dir_exists": CODEX_CONFIG_DIR.is_dir(),
                "config": {},
                "message": "No config.toml or config.json found in Codex config directory",
            }

        return {
            "status": "ok",
            "config_path": config_source,
            "config": config_data,
        }

    @app.route("/api/codex/agents", methods=["GET"])
    async def codex_list_agents():
        """
        List available Codex agents/modes.
        Returns the built-in Codex approval modes and their descriptions.
        """
        agents = [
            {
                "id": "suggest",
                "name": "Suggest",
                "description": "Codex suggests changes but requires manual approval for all actions. Safest mode.",
                "auto_approve": "none",
                "capabilities": ["read_files", "suggest_edits", "chat"],
            },
            {
                "id": "auto-edit",
                "name": "Auto Edit",
                "description": "Codex can read and write files automatically, but asks before running commands.",
                "auto_approve": "edits_only",
                "capabilities": ["read_files", "write_files", "suggest_commands", "chat"],
            },
            {
                "id": "full-auto",
                "name": "Full Auto",
                "description": "Codex reads, writes, and runs commands autonomously in a sandboxed environment.",
                "auto_approve": "all",
                "capabilities": [
                    "read_files", "write_files", "run_commands",
                    "chat", "web_search", "shell_access",
                ],
            },
        ]

        return {
            "status": "ok",
            "agents": agents,
            "current_default": _settings.get("default_model", "codex-mini-latest"),
            "sandbox_mode": _settings.get("sandbox_mode", True),
        }

    @app.route("/api/codex/review", methods=["POST"])
    async def codex_trigger_review():
        """
        Trigger a code review via Codex.

        Request body:
            {
                "target": "uncommitted" | "branch" | "staged",
                "base_branch": "main",
                "files": ["path/to/file.py"],    # optional: limit to specific files
                "instructions": "Focus on security"  # optional: custom review focus
            }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        target = body.get("target", "uncommitted")
        base_branch = body.get("base_branch", "main")
        files = body.get("files", [])
        instructions = body.get("instructions", "")

        if target not in ("uncommitted", "branch", "staged"):
            return {
                "status": "error",
                "message": "target must be one of: uncommitted, branch, staged",
            }, 400

        # Build the review prompt for Codex
        if target == "branch":
            review_prompt = f"Review all changes on the current branch compared to {base_branch}."
        elif target == "staged":
            review_prompt = "Review all staged (git add) changes."
        else:
            review_prompt = "Review all uncommitted changes in the working directory."

        if files:
            file_list = ", ".join(files)
            review_prompt += f" Focus on these files: {file_list}."

        if instructions:
            review_prompt += f" Additional instructions: {instructions}"

        task_id = str(uuid.uuid4())

        # Build Codex CLI arguments
        args = ["--quiet", "--approval-mode", "suggest"]
        args += [review_prompt]

        # Track the task
        _tasks[task_id] = {
            "id": task_id,
            "type": "review",
            "status": "running",
            "target": target,
            "base_branch": base_branch,
            "files": files,
            "prompt": review_prompt,
            "started_at": _now_iso(),
            "completed_at": None,
            "result": None,
            "error": None,
        }

        # Execute Codex
        result = _run_codex(args)

        task = _tasks[task_id]
        task["completed_at"] = _now_iso()

        if result["ok"]:
            task["status"] = "completed"
            task["result"] = result.get("output")
            return {
                "status": "ok",
                "task_id": task_id,
                "review": result.get("output"),
                "completed_at": task["completed_at"],
            }
        else:
            task["status"] = "failed"
            task["error"] = result.get("error") or result.get("stderr")
            return {
                "status": "error",
                "task_id": task_id,
                "error": task["error"],
                "hint": result.get("hint"),
            }, 500 if not result.get("hint") else 503

    @app.route("/api/codex/task", methods=["POST"])
    async def codex_run_task():
        """
        Run a Codex task (local execution).

        Request body:
            {
                "prompt": "Refactor the auth module to use JWT",
                "mode": "suggest" | "auto-edit" | "full-auto",
                "model": "codex-mini-latest",
                "files": ["src/auth.py", "src/middleware.py"],
                "reasoning_effort": "low" | "medium" | "high",
                "working_dir": "/path/to/project"
            }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        prompt = body.get("prompt", "").strip()
        mode = body.get("mode", "suggest")
        model = body.get("model", _settings.get("default_model", "codex-mini-latest"))
        files = body.get("files", [])
        reasoning_effort = body.get("reasoning_effort", _settings.get("reasoning_effort", "medium"))
        working_dir = body.get("working_dir")

        if not prompt:
            return {
                "status": "error",
                "message": "Missing required field: prompt",
            }, 400

        valid_modes = ("suggest", "auto-edit", "full-auto")
        if mode not in valid_modes:
            return {
                "status": "error",
                "message": f"mode must be one of: {', '.join(valid_modes)}",
            }, 400

        valid_efforts = ("low", "medium", "high")
        if reasoning_effort not in valid_efforts:
            return {
                "status": "error",
                "message": f"reasoning_effort must be one of: {', '.join(valid_efforts)}",
            }, 400

        task_id = str(uuid.uuid4())

        # Build Codex CLI arguments
        args = ["--quiet", "--approval-mode", mode]

        if model:
            args += ["--model", model]

        if reasoning_effort:
            args += ["--reasoning-effort", reasoning_effort]

        # Add file context if provided
        if files:
            for f in files:
                args += ["--file", f]

        args.append(prompt)

        # Track the task
        _tasks[task_id] = {
            "id": task_id,
            "type": "task",
            "status": "running",
            "prompt": prompt,
            "mode": mode,
            "model": model,
            "files": files,
            "reasoning_effort": reasoning_effort,
            "started_at": _now_iso(),
            "completed_at": None,
            "result": None,
            "error": None,
        }

        # Determine working directory
        cwd = working_dir if working_dir and Path(working_dir).is_dir() else None

        # Execute Codex
        result = _run_codex(args, cwd=cwd)

        task = _tasks[task_id]
        task["completed_at"] = _now_iso()

        if result["ok"]:
            task["status"] = "completed"
            task["result"] = result.get("output")
            return {
                "status": "ok",
                "task_id": task_id,
                "output": result.get("output"),
                "completed_at": task["completed_at"],
            }
        else:
            task["status"] = "failed"
            task["error"] = result.get("error") or result.get("stderr")
            return {
                "status": "error",
                "task_id": task_id,
                "error": task["error"],
                "hint": result.get("hint"),
            }, 500 if not result.get("hint") else 503

    @app.route("/api/codex/task/<task_id>", methods=["GET"])
    async def codex_get_task(task_id: str):
        """Get a single task record by ID."""
        task = _tasks.get(task_id)
        if not task:
            return {
                "status": "error",
                "message": f"Task {task_id} not found",
            }, 404

        return {
            "status": "ok",
            "task": task,
        }

    @app.route("/api/codex/tasks", methods=["GET"])
    async def codex_list_tasks():
        """
        List local task executions.

        Query params:
            ?status=completed       filter by status
            ?type=review            filter by type (review | task)
            ?limit=50               max records (default 50)
            ?offset=0               pagination offset
        """
        from flask import request

        status_filter = request.args.get("status", "").strip()
        type_filter = request.args.get("type", "").strip()
        limit = min(int(request.args.get("limit", "50")), 500)
        offset = int(request.args.get("offset", "0"))

        records = list(_tasks.values())
        records.sort(key=lambda r: r.get("started_at", ""), reverse=True)

        if status_filter:
            records = [r for r in records if r.get("status") == status_filter]
        if type_filter:
            records = [r for r in records if r.get("type") == type_filter]

        total = len(records)
        page = records[offset: offset + limit]

        return {
            "status": "ok",
            "total": total,
            "offset": offset,
            "limit": limit,
            "tasks": page,
        }

    @app.route("/api/codex/cloud/tasks", methods=["GET"])
    async def codex_list_cloud_tasks():
        """
        List running/completed cloud tasks.
        Attempts to query Codex CLI for cloud task status.

        Query params:
            ?status=running         filter by status
            ?limit=50               max records (default 50)
        """
        from flask import request

        status_filter = request.args.get("status", "").strip()
        limit = min(int(request.args.get("limit", "50")), 500)

        # Try to get cloud tasks from Codex CLI
        result = _run_codex(["cloud", "list", "--format", "json"], timeout=30)

        if result["ok"] and result.get("output"):
            cloud_data = result["output"]
            tasks_list = []

            if isinstance(cloud_data, list):
                tasks_list = cloud_data
            elif isinstance(cloud_data, dict):
                tasks_list = cloud_data.get("tasks", cloud_data.get("items", []))

            # Update local cloud task cache
            for task in tasks_list:
                tid = task.get("id", task.get("task_id", str(uuid.uuid4())))
                _cloud_tasks[tid] = {
                    "id": tid,
                    "status": task.get("status", "unknown"),
                    "prompt": task.get("prompt", task.get("description", "")),
                    "model": task.get("model", ""),
                    "created_at": task.get("created_at", task.get("createdAt", "")),
                    "completed_at": task.get("completed_at", task.get("completedAt")),
                    "result": task.get("result", task.get("output")),
                    "error": task.get("error"),
                    "source": "cloud",
                }

            records = list(_cloud_tasks.values())
            records.sort(key=lambda r: r.get("created_at", ""), reverse=True)

            if status_filter:
                records = [r for r in records if r.get("status") == status_filter]

            page = records[:limit]

            return {
                "status": "ok",
                "total": len(records),
                "limit": limit,
                "tasks": page,
                "fetched_at": _now_iso(),
            }

        # If CLI call failed, return cached data or error
        if _cloud_tasks:
            records = list(_cloud_tasks.values())
            records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
            if status_filter:
                records = [r for r in records if r.get("status") == status_filter]
            page = records[:limit]

            return {
                "status": "ok",
                "total": len(records),
                "limit": limit,
                "tasks": page,
                "fetched_at": _now_iso(),
                "warning": "Showing cached data; cloud query failed",
                "cloud_error": result.get("error"),
            }

        return {
            "status": "error",
            "tasks": [],
            "error": result.get("error", "Unable to query cloud tasks"),
            "hint": result.get("hint"),
            "fetched_at": _now_iso(),
        }, 503 if not result.get("hint") else 200

    @app.route("/api/codex/cloud/tasks", methods=["POST"])
    async def codex_create_cloud_task():
        """
        Kick off a new cloud task via Codex CLI.

        Request body:
            {
                "prompt": "Implement feature X",
                "model": "codex-mini-latest",
                "files": ["src/main.py"],
                "reasoning_effort": "high"
            }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        prompt = body.get("prompt", "").strip()
        model = body.get("model", _settings.get("default_model", "codex-mini-latest"))
        files = body.get("files", [])
        reasoning_effort = body.get("reasoning_effort", _settings.get("reasoning_effort", "medium"))

        if not prompt:
            return {
                "status": "error",
                "message": "Missing required field: prompt",
            }, 400

        # Build cloud task CLI arguments
        args = ["cloud", "create", "--quiet"]

        if model:
            args += ["--model", model]

        if reasoning_effort:
            args += ["--reasoning-effort", reasoning_effort]

        for f in files:
            args += ["--file", f]

        args.append(prompt)

        result = _run_codex(args, timeout=30)

        if result["ok"]:
            # Parse output for task ID
            output = result.get("output")
            task_id = None
            if isinstance(output, dict):
                task_id = output.get("id", output.get("task_id"))
            elif isinstance(output, str):
                # Try to extract a task ID from text output
                task_id = output.strip()

            if not task_id:
                task_id = str(uuid.uuid4())

            cloud_task = {
                "id": task_id,
                "status": "submitted",
                "prompt": prompt,
                "model": model,
                "files": files,
                "reasoning_effort": reasoning_effort,
                "created_at": _now_iso(),
                "completed_at": None,
                "result": output,
                "error": None,
                "source": "cloud",
            }
            _cloud_tasks[task_id] = cloud_task

            return {
                "status": "ok",
                "message": "Cloud task submitted",
                "task_id": task_id,
                "task": cloud_task,
            }, 202
        else:
            return {
                "status": "error",
                "error": result.get("error") or result.get("stderr"),
                "hint": result.get("hint"),
            }, 500 if not result.get("hint") else 503

    @app.route("/api/codex/models", methods=["GET"])
    async def codex_list_models():
        """
        List available Codex models.
        Tries the CLI first; falls back to a known-models list.
        """
        # Attempt to get models from CLI
        result = _run_codex(["models", "--format", "json"], timeout=15)

        if result["ok"] and result.get("output"):
            output = result["output"]
            models_list = []

            if isinstance(output, list):
                models_list = output
            elif isinstance(output, dict):
                models_list = output.get("models", output.get("items", []))
            elif isinstance(output, str):
                # Parse line-separated model names
                models_list = [
                    {"id": line.strip(), "name": line.strip()}
                    for line in output.splitlines()
                    if line.strip()
                ]

            return {
                "status": "ok",
                "source": "cli",
                "models": models_list,
                "count": len(models_list),
                "fetched_at": _now_iso(),
            }

        # Fallback: return known Codex model catalogue
        known_models = [
            {
                "id": "codex-mini-latest",
                "name": "Codex Mini (Latest)",
                "description": "Fast, lightweight model for quick coding tasks",
                "tier": "standard",
            },
            {
                "id": "o4-mini",
                "name": "O4 Mini",
                "description": "Compact reasoning model with coding capabilities",
                "tier": "standard",
            },
            {
                "id": "o3",
                "name": "O3",
                "description": "Strong reasoning model for complex coding tasks",
                "tier": "premium",
            },
            {
                "id": "gpt-4.1",
                "name": "GPT-4.1",
                "description": "General-purpose model with strong coding abilities",
                "tier": "premium",
            },
            {
                "id": "gpt-4.1-mini",
                "name": "GPT-4.1 Mini",
                "description": "Efficient model balancing speed and quality",
                "tier": "standard",
            },
        ]

        return {
            "status": "ok",
            "source": "fallback",
            "models": known_models,
            "count": len(known_models),
            "warning": "CLI unavailable; showing known model catalogue",
            "cli_error": result.get("error"),
            "fetched_at": _now_iso(),
        }

    @app.route("/api/codex/settings", methods=["GET"])
    async def codex_get_settings():
        """
        Return current IDE extension settings (runtime).
        Includes both in-memory overrides and Codex config directory info.
        """
        return {
            "status": "ok",
            "settings": {
                **_settings,
                "codex_binary": CODEX_BINARY,
                "codex_timeout": CODEX_TIMEOUT,
                "config_dir": str(CODEX_CONFIG_DIR),
                "project_root": str(PROJECT_ROOT),
            },
            "persisted": False,
            "message": "Runtime settings; restart resets to defaults/env vars",
        }

    @app.route("/api/codex/settings", methods=["POST"])
    async def codex_update_settings():
        """
        Update IDE extension settings at runtime (in-memory only).

        Accepts any subset of:
            {
                "default_model": "codex-mini-latest",
                "reasoning_effort": "medium",
                "auto_approve": false,
                "sandbox_mode": true,
                "notify_on_complete": true,
                "max_turns": 20
            }

        Changes take effect immediately but do NOT persist across restarts.
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        updated = []

        allowed_fields = {
            "default_model": str,
            "reasoning_effort": str,
            "auto_approve": bool,
            "sandbox_mode": bool,
            "notify_on_complete": bool,
            "max_turns": int,
        }

        for field, expected_type in allowed_fields.items():
            if field in body:
                value = body[field]

                # Validate reasoning_effort enum
                if field == "reasoning_effort" and value not in ("low", "medium", "high"):
                    return {
                        "status": "error",
                        "message": "reasoning_effort must be one of: low, medium, high",
                    }, 400

                # Validate max_turns range
                if field == "max_turns":
                    try:
                        value = max(1, min(int(value), 100))
                    except (TypeError, ValueError):
                        return {
                            "status": "error",
                            "message": "max_turns must be an integer between 1 and 100",
                        }, 400

                _settings[field] = value
                updated.append(field)

        if not updated:
            return {
                "status": "noop",
                "message": "No recognised settings fields provided",
                "allowed_fields": list(allowed_fields.keys()),
            }

        logger.info("Codex settings updated: %s", ", ".join(updated))

        return {
            "status": "ok",
            "message": "Settings updated (runtime only, not persisted)",
            "updated_fields": updated,
            "settings": _settings,
        }

    logger.info("Codex IDE integration API routes registered")
