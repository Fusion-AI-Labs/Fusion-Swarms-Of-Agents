"""
Model Power Management API — Endpoints for unloading and reloading
running Ollama models AND external model-serving processes (hf serve,
vllm, text-generation-server, etc.) to conserve GPU VRAM and system RAM.

Called by the standby system when idle thresholds are reached.
"""

import asyncio
import logging
import os
import signal
import subprocess
from typing import Any, Dict, List

logger = logging.getLogger("models_power_v1")

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# Process patterns to detect and kill during power-down.
# Each entry: (search_pattern, friendly_name)
EXTERNAL_MODEL_PATTERNS = [
    ("hf serve", "HuggingFace serve"),
    ("hf-serve", "HuggingFace serve"),
    ("text-generation-launcher", "TGI launcher"),
    ("text-generation-server", "TGI server"),
    ("vllm.entrypoints", "vLLM server"),
    ("llama-server", "llama.cpp server"),
    ("llama_server", "llama.cpp server"),
    ("koboldcpp", "KoboldCpp"),
    ("localai", "LocalAI"),
    ("tabbyAPI", "TabbyAPI"),
    ("codium", "VSCodium"),
]


async def _ollama_request(method: str, path: str, json_body: dict = None) -> dict:
    """Make an async HTTP request to the Ollama API."""
    try:
        import aiohttp
    except ImportError:
        return {"error": "aiohttp not installed"}

    url = f"{OLLAMA_HOST}{path}"
    try:
        async with aiohttp.ClientSession() as session:
            kwargs: Dict[str, Any] = {"timeout": aiohttp.ClientTimeout(total=30)}
            if json_body is not None:
                kwargs["json"] = json_body

            if method == "GET":
                async with session.get(url, **kwargs) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    return {"error": f"HTTP {resp.status}"}
            elif method == "POST":
                async with session.post(url, **kwargs) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    return {"error": f"HTTP {resp.status}"}
            elif method == "DELETE":
                async with session.delete(url, **kwargs) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    return {"error": f"HTTP {resp.status}"}
    except Exception as e:
        return {"error": str(e)}


def _kill_external_model_processes() -> List[Dict[str, Any]]:
    """Scan for and kill external model-serving processes (hf serve, vllm, etc.).

    Returns list of killed processes with pid, name, and command info.
    """
    killed = []
    my_pid = os.getpid()

    for pattern, friendly_name in EXTERNAL_MODEL_PATTERNS:
        try:
            # Use pgrep to find matching processes
            result = subprocess.run(
                ["pgrep", "-af", pattern],
                capture_output=True, text=True, timeout=5,
            )
            if result.returncode != 0 or not result.stdout.strip():
                continue

            for line in result.stdout.strip().split("\n"):
                if not line.strip():
                    continue
                parts = line.split(None, 1)
                if len(parts) < 2:
                    continue
                pid = int(parts[0])
                cmd = parts[1]

                # Don't kill ourselves or grep itself
                if pid == my_pid:
                    continue
                if "pgrep" in cmd:
                    continue

                try:
                    os.kill(pid, signal.SIGTERM)
                    logger.info(f"[Power] Killed {friendly_name} (PID {pid}): {cmd[:80]}")
                    killed.append({
                        "pid": pid,
                        "type": friendly_name,
                        "command": cmd[:120],
                    })
                except ProcessLookupError:
                    pass  # already dead
                except PermissionError:
                    logger.warning(f"[Power] No permission to kill PID {pid} ({friendly_name})")

        except Exception as e:
            logger.warning(f"[Power] Error scanning for {friendly_name}: {e}")

    # Give SIGTERM a moment, then SIGKILL any survivors
    if killed:
        import time
        time.sleep(1)
        for proc in killed:
            try:
                os.kill(proc["pid"], signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass  # already dead or no perms

    return killed


async def _get_running_models() -> List[Dict[str, Any]]:
    """Get list of models currently loaded in Ollama memory."""
    data = await _ollama_request("GET", "/api/ps")
    if "error" in data:
        return []
    return data.get("models", [])


async def _unload_model(name: str) -> bool:
    """Unload a model from Ollama memory by sending keep_alive=0."""
    # Ollama unloads a model when you send a generate request with keep_alive=0
    # MUST include stream=false otherwise Ollama returns NDJSON stream
    result = await _ollama_request("POST", "/api/generate", {
        "model": name,
        "prompt": "",
        "keep_alive": 0,
        "stream": False,
    })
    return "error" not in result


async def _preload_model(name: str) -> bool:
    """Preload a model into Ollama memory by sending keep_alive with empty prompt."""
    result = await _ollama_request("POST", "/api/generate", {
        "model": name,
        "prompt": "",
        "keep_alive": "5m",
        "stream": False,
    })
    return "error" not in result


def register_models_power_routes(app):
    """Register model power management API routes."""

    @app.route("/api/models/powerdown", methods=["POST"])
    async def models_powerdown():
        """Unload all running Ollama models AND kill external model-serving
        processes (hf serve, vllm, TGI, etc.) to free GPU VRAM and RAM.
        """
        # --- 1. Kill external model processes (hf serve, vllm, etc.) ---
        killed_procs = _kill_external_model_processes()

        # --- 2. Unload Ollama models via API ---
        running = await _get_running_models()

        unloaded = []
        failed = []

        for m in running:
            name = m.get("name", m.get("model", ""))
            if not name:
                continue

            logger.info(f"[Power] Unloading Ollama model: {name}")
            ok = await _unload_model(name)
            if ok:
                unloaded.append(name)
            else:
                failed.append(name)

        vram_freed = sum(m.get("size_vram", 0) for m in running)
        ram_freed = sum(m.get("size", 0) for m in running)

        total_killed = len(unloaded) + len(killed_procs)

        logger.info(
            f"[Power] Unloaded {len(unloaded)} Ollama model(s), "
            f"killed {len(killed_procs)} external process(es), "
            f"freed ~{vram_freed // (1024**2)}MB VRAM, ~{ram_freed // (1024**2)}MB RAM"
        )

        return {
            "success": True,
            "unloaded": unloaded,
            "killed_processes": killed_procs,
            "failed": failed,
            "vram_freed_bytes": vram_freed,
            "ram_freed_bytes": ram_freed,
            "message": f"Powered down {total_killed} model(s)/process(es)",
        }

    @app.route("/api/models/wakeup", methods=["POST"])
    async def models_wakeup():
        """Preload models back into memory after standby wake.

        Body: ``{"models": ["llama3.2:latest", "qwen3:8b"]}``
        Only reloads the first model to avoid GPU contention.
        """
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        models = (data or {}).get("models", [])

        if not models:
            return {"success": True, "reloaded": [], "message": "No models to reload"}

        # Only preload the first model to avoid GPU memory contention;
        # subsequent models will load on-demand when actually used
        first = models[0]
        logger.info(f"[Power] Preloading model: {first}")
        ok = await _preload_model(first)

        return {
            "success": ok,
            "reloaded": [first] if ok else [],
            "deferred": models[1:],
            "message": f"Preloaded {first}" if ok else f"Failed to preload {first}",
        }

    @app.route("/api/models/running", methods=["GET"])
    async def models_running():
        """List currently running Ollama models AND external model processes."""
        # Ollama models
        running = await _get_running_models()

        models = []
        total_vram = 0
        total_ram = 0

        for m in running:
            vram = m.get("size_vram", 0)
            ram = m.get("size", 0)
            total_vram += vram
            total_ram += ram
            models.append({
                "name": m.get("name", m.get("model", "unknown")),
                "source": "ollama",
                "size_vram_mb": round(vram / (1024 ** 2), 1),
                "size_ram_mb": round(ram / (1024 ** 2), 1),
                "expires_at": m.get("expires_at", ""),
                "digest": m.get("digest", "")[:12],
            })

        # External model processes
        external = []
        for pattern, friendly_name in EXTERNAL_MODEL_PATTERNS:
            try:
                result = subprocess.run(
                    ["pgrep", "-af", pattern],
                    capture_output=True, text=True, timeout=5,
                )
                if result.returncode != 0 or not result.stdout.strip():
                    continue
                for line in result.stdout.strip().split("\n"):
                    parts = line.split(None, 1)
                    if len(parts) < 2:
                        continue
                    pid = int(parts[0])
                    cmd = parts[1]
                    if "pgrep" in cmd:
                        continue
                    external.append({
                        "name": friendly_name,
                        "source": "external",
                        "pid": pid,
                        "command": cmd[:120],
                    })
            except Exception:
                pass

        return {
            "models": models,
            "external_processes": external,
            "count": len(models) + len(external),
            "total_vram_mb": round(total_vram / (1024 ** 2), 1),
            "total_ram_mb": round(total_ram / (1024 ** 2), 1),
        }

    logger.info("Registered model power management routes")
