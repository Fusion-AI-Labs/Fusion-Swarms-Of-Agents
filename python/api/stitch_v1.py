"""
Google Stitch MCP Integration -- UI Design Generation Pipeline
Bridges Fusion Swarms dashboard <-> Stitch MCP server for AI-generated UI screens.

Pipeline steps (from automations doc):
  Step A: Discover Stitch MCP tool prefix
  Step B: Get or create Stitch project (persisted in stitch.json)
  Step C: Generate screens from text prompts (with DESIGN.md included)
  Step D: Retrieve exports (HTML + screenshot) and save to queue/
"""

import json
import logging
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionStitch")

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
STITCH_JSON = PROJECT_ROOT / 'stitch.json'
DESIGN_MD = PROJECT_ROOT / 'DESIGN.md'
SITE_MD = PROJECT_ROOT / 'SITE.md'
QUEUE_DIR = PROJECT_ROOT / 'queue'
STITCH_LOG = PROJECT_ROOT / 'STITCH_LOG.md'
NEXT_PROMPT = PROJECT_ROOT / 'next-prompt.md'

# Valid device types accepted by the Stitch MCP server
VALID_DEVICES = {"DESKTOP", "MOBILE", "TABLET"}

# Default Stitch MCP tool prefix (discovered at runtime via Step A)
DEFAULT_TOOL_PREFIX = "stitch"


# ---------------------------------------------------------------------------
# Helpers -- config persistence
# ---------------------------------------------------------------------------

def _load_stitch_config() -> Dict[str, Any]:
    """Load stitch.json config. Returns empty dict on missing/corrupt file."""
    try:
        if STITCH_JSON.exists():
            return json.loads(STITCH_JSON.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Failed to read stitch.json: %s", exc)
    return {}


def _save_stitch_config(config: Dict[str, Any]) -> None:
    """Atomically save stitch.json config."""
    tmp = STITCH_JSON.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(config, indent=2, default=str), encoding="utf-8")
        tmp.replace(STITCH_JSON)
    except OSError as exc:
        logger.error("Failed to write stitch.json: %s", exc)
        raise


def _load_design_system() -> str:
    """Load DESIGN.md content. Returns empty string when missing."""
    try:
        if DESIGN_MD.exists():
            return DESIGN_MD.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("Failed to read DESIGN.md: %s", exc)
    return ""


def _load_text_file(path: Path) -> str:
    """Generic text-file loader."""
    try:
        if path.exists():
            return path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("Failed to read %s: %s", path.name, exc)
    return ""


def _write_text_file(path: Path, content: str) -> None:
    """Generic text-file writer (atomic via tmp)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def _append_log(entry: str) -> None:
    """Append a timestamped entry to STITCH_LOG.md."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    line = f"\n- **{ts}** -- {entry}\n"
    try:
        with STITCH_LOG.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError as exc:
        logger.error("Failed to append to STITCH_LOG.md: %s", exc)


def _ensure_queue_dir() -> Path:
    """Ensure queue/ directory exists and return its path."""
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    return QUEUE_DIR


# ---------------------------------------------------------------------------
# MCP bridge helpers -- call Stitch MCP tools
# ---------------------------------------------------------------------------

def _get_mcp_client() -> Optional[Any]:
    """
    Attempt to obtain the MCPClientManager singleton.
    Returns None when the MCP subsystem is not available.
    """
    try:
        from python.mcp.client import get_mcp_client_manager
        return get_mcp_client_manager()
    except Exception:
        return None


async def _discover_stitch_prefix() -> str:
    """
    Step A -- Discover the Stitch MCP tool prefix by listing tools on the
    'stitch' server and finding the common prefix (e.g. 'stitch_' or
    'google-stitch_').  Falls back to DEFAULT_TOOL_PREFIX.
    """
    mgr = _get_mcp_client()
    if mgr is None:
        return DEFAULT_TOOL_PREFIX
    client = mgr.get_client("stitch")
    if client is None:
        return DEFAULT_TOOL_PREFIX
    try:
        import asyncio
        tools = await client.list_tools()
        if tools:
            # Find common prefix among tool names
            names = [t.name for t in tools]
            prefix = names[0]
            for name in names[1:]:
                while not name.startswith(prefix):
                    prefix = prefix[:-1]
                    if not prefix:
                        break
            return prefix.rstrip("_") if prefix else DEFAULT_TOOL_PREFIX
        return DEFAULT_TOOL_PREFIX
    except Exception as exc:
        logger.debug("Stitch prefix discovery failed: %s", exc)
        return DEFAULT_TOOL_PREFIX


async def _call_stitch_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Call a Stitch MCP tool via the MCP client manager.
    Returns the tool result dict, or an error dict on failure.
    """
    mgr = _get_mcp_client()
    if mgr is None:
        return {"error": "MCP client manager not available"}
    try:
        result = await mgr.call_tool("stitch", tool_name, arguments)
        return result if result else {"error": "Empty response from Stitch MCP"}
    except Exception as exc:
        logger.error("Stitch MCP call failed (%s): %s", tool_name, exc)
        return {"error": str(exc)}


def _run_async(coro):
    """
    Run an async coroutine from a sync Flask context.
    Uses the existing loop when available, otherwise creates one.
    """
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result(timeout=60)
    else:
        return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Placeholder HTML generator (used when MCP is not available)
# ---------------------------------------------------------------------------

def _generate_placeholder_html(
    page_name: str,
    prompt: str,
    device: str,
    design_system: str,
) -> str:
    """
    Generate a self-contained placeholder HTML file that documents the
    generation request.  This is used when the Stitch MCP server is not
    reachable so the queue still contains a reviewable artifact.
    """
    width_map = {
        "DESKTOP": "1440px",
        "TABLET": "768px",
        "MOBILE": "375px",
    }
    viewport_width = width_map.get(device, "1440px")
    escaped_prompt = prompt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    escaped_page = page_name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escaped_page} -- Stitch Placeholder</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Inter', system-ui, -apple-system, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .placeholder {{
            max-width: {viewport_width};
            width: 90%;
            padding: 2rem;
            background: #1e293b;
            border-radius: 0.75rem;
            border: 1px dashed #475569;
        }}
        .placeholder h1 {{
            font-size: 1.5rem;
            color: #38bdf8;
            margin-bottom: 0.5rem;
        }}
        .placeholder .meta {{
            font-size: 0.75rem;
            color: #64748b;
            margin-bottom: 1rem;
        }}
        .placeholder .prompt-block {{
            background: #0f172a;
            padding: 1rem;
            border-radius: 0.5rem;
            font-size: 0.875rem;
            line-height: 1.6;
            white-space: pre-wrap;
            color: #94a3b8;
        }}
        .badge {{
            display: inline-block;
            padding: 0.15rem 0.5rem;
            border-radius: 9999px;
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-right: 0.5rem;
        }}
        .badge--device {{ background: #1e3a5f; color: #38bdf8; }}
        .badge--offline {{ background: #3b1a1a; color: #f87171; }}
    </style>
</head>
<body>
    <div class="placeholder">
        <h1>{escaped_page}</h1>
        <div class="meta">
            <span class="badge badge--device">{device}</span>
            <span class="badge badge--offline">MCP Offline</span>
            Generated {ts}
        </div>
        <div class="prompt-block">{escaped_prompt}</div>
    </div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_stitch_routes(app):
    """Register Stitch MCP integration API routes."""

    @app.route('/api/stitch/status', methods=['GET'])
    async def stitch_status():
        """Return current Stitch integration status."""
        config = _load_stitch_config()
        design_exists = DESIGN_MD.exists()
        site_exists = SITE_MD.exists()
        queue_files = list(QUEUE_DIR.iterdir()) if QUEUE_DIR.exists() else []

        mcp_available = False
        mgr = _get_mcp_client()
        if mgr is not None:
            client = mgr.get_client("stitch")
            mcp_available = client is not None and client.is_connected

        return {
            "status": "ok",
            "mcp_connected": mcp_available,
            "project_id": config.get("project_id"),
            "project_name": config.get("project_name"),
            "screens_count": len(config.get("screens", {})),
            "queue_count": len(queue_files),
            "design_system_loaded": design_exists,
            "sitemap_loaded": site_exists,
            "log_exists": STITCH_LOG.exists(),
            "next_prompt_exists": NEXT_PROMPT.exists(),
        }

    @app.route('/api/stitch/config', methods=['GET'])
    async def stitch_get_config():
        """Return stitch.json content."""
        config = _load_stitch_config()
        if not config:
            return {"error": "stitch.json not found or empty", "config": {}}
        return {"config": config}

    @app.route('/api/stitch/config', methods=['POST'])
    async def stitch_update_config():
        """Merge-update stitch.json with provided fields."""
        from flask import request

        body = request.get_json(silent=True) or {}
        if not body:
            return {"error": "Request body required"}, 400
        config = _load_stitch_config()
        config.update(body)
        _save_stitch_config(config)
        _append_log(f"Config updated: keys={list(body.keys())}")
        return {"status": "updated", "config": config}

    @app.route('/api/stitch/design-system', methods=['GET'])
    async def stitch_get_design_system():
        """Return DESIGN.md content."""
        content = _load_design_system()
        return {
            "exists": DESIGN_MD.exists(),
            "content": content,
            "length": len(content),
        }

    @app.route('/api/stitch/design-system', methods=['POST'])
    async def stitch_update_design_system():
        """Update DESIGN.md content."""
        from flask import request

        body = request.get_json(silent=True) or {}
        content = body.get("content")
        if content is None:
            return {"error": "Missing 'content' field"}, 400
        _write_text_file(DESIGN_MD, content)
        _append_log(f"DESIGN.md updated ({len(content)} chars)")
        return {"status": "updated", "length": len(content)}

    @app.route('/api/stitch/sitemap', methods=['GET'])
    async def stitch_get_sitemap():
        """Return SITE.md content."""
        content = _load_text_file(SITE_MD)
        return {
            "exists": SITE_MD.exists(),
            "content": content,
            "length": len(content),
        }

    @app.route('/api/stitch/sitemap', methods=['POST'])
    async def stitch_update_sitemap():
        """Update SITE.md content."""
        from flask import request

        body = request.get_json(silent=True) or {}
        content = body.get("content")
        if content is None:
            return {"error": "Missing 'content' field"}, 400
        _write_text_file(SITE_MD, content)
        _append_log(f"SITE.md updated ({len(content)} chars)")
        return {"status": "updated", "length": len(content)}

    @app.route('/api/stitch/queue', methods=['GET'])
    async def stitch_list_queue():
        """List all files in queue/ directory."""
        queue = _ensure_queue_dir()
        files = []
        for f in sorted(queue.iterdir()):
            if f.is_file():
                stat = f.stat()
                files.append({
                    "name": f.name,
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "type": f.suffix.lstrip("."),
                })
        return {"count": len(files), "files": files}

    @app.route('/api/stitch/queue/<filename>', methods=['GET'])
    async def stitch_get_queue_file(filename: str):
        """Get a specific file from queue/."""
        from flask import send_file

        # Sanitise -- prevent path traversal
        safe_name = Path(filename).name
        filepath = QUEUE_DIR / safe_name
        if not filepath.exists() or not filepath.is_file():
            return {"error": f"File not found: {safe_name}"}, 404

        # For HTML files, return content as JSON; for others serve the file
        if filepath.suffix in (".html", ".htm", ".md", ".json", ".txt", ".css"):
            content = filepath.read_text(encoding="utf-8")
            return {
                "name": safe_name,
                "content": content,
                "type": filepath.suffix.lstrip("."),
            }
        else:
            return send_file(filepath)

    @app.route('/api/stitch/queue/<filename>', methods=['DELETE'])
    async def stitch_delete_queue_file(filename: str):
        """Delete a specific file from queue/."""
        safe_name = Path(filename).name
        filepath = QUEUE_DIR / safe_name
        if not filepath.exists():
            return {"error": f"File not found: {safe_name}"}, 404
        filepath.unlink()
        _append_log(f"Deleted queue file: {safe_name}")
        return {"status": "deleted", "name": safe_name}

    @app.route('/api/stitch/generate', methods=['POST'])
    async def stitch_generate_screen():
        """
        Generate a UI screen via Stitch MCP.

        Body: {
            "page_name": "dashboard",
            "prompt": "A dark-themed analytics dashboard with sidebar nav...",
            "device": "DESKTOP"          # optional, default DESKTOP
        }

        Pipeline:
          1. Ensure project exists (create_project if needed)
          2. Build enriched prompt (page goal + DESIGN.md block + device type)
          3. Call Stitch MCP generate_screen_from_text tool
          4. Retrieve exports (HTML + screenshot) and save to queue/
          5. Update stitch.json with screen metadata
          6. Append to STITCH_LOG.md
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        page_name = body.get("page_name", "").strip()
        prompt = body.get("prompt", "").strip()
        device = body.get("device", "DESKTOP").upper()

        # Validate inputs
        if not page_name:
            return {"error": "Missing 'page_name'"}, 400
        if not prompt:
            return {"error": "Missing 'prompt'"}, 400
        if device not in VALID_DEVICES:
            return {"error": f"Invalid device. Must be one of: {sorted(VALID_DEVICES)}"}, 400

        # Sanitise page_name for filesystem use
        safe_page = "".join(c if (c.isalnum() or c in "-_") else "_" for c in page_name)

        # Load design system to enrich prompt
        design_system = _load_design_system()

        # Build the enriched prompt
        enriched_prompt_parts = [
            f"Page: {page_name}",
            f"Device: {device}",
            "",
            "## Goal",
            prompt,
        ]
        if design_system:
            enriched_prompt_parts.extend([
                "",
                "## Design System (DESIGN.md)",
                "```markdown",
                design_system,
                "```",
            ])
        enriched_prompt = "\n".join(enriched_prompt_parts)

        config = _load_stitch_config()
        generation_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now(timezone.utc).isoformat()

        # --- Step B: Ensure project exists ---
        project_id = config.get("project_id")
        mcp_available = False

        try:
            if not project_id:
                # Try to create a project via MCP
                result = _run_async(_call_stitch_tool("create_project", {
                    "name": config.get("project_name", "Fusion Swarms UI"),
                }))
                if "error" not in result:
                    project_id = result.get("project_id") or result.get("id")
                    config["project_id"] = project_id
                    config["project_name"] = config.get("project_name", "Fusion Swarms UI")
                    _save_stitch_config(config)
                    mcp_available = True
                    _append_log(f"Created Stitch project: {project_id}")
                else:
                    logger.info("MCP create_project unavailable: %s", result.get("error"))
            else:
                mcp_available = True
        except Exception as exc:
            logger.info("Stitch MCP not available for project creation: %s", exc)

        # --- Step C: Generate screen from text ---
        mcp_screen_result = None
        mcp_export_result = None

        if mcp_available and project_id:
            try:
                # Call generate_screen_from_text
                mcp_screen_result = _run_async(_call_stitch_tool(
                    "generate_screen_from_text",
                    {
                        "project_id": project_id,
                        "prompt": enriched_prompt,
                        "device": device,
                        "page_name": page_name,
                    },
                ))
                logger.info("Stitch generate_screen_from_text result: %s",
                            json.dumps(mcp_screen_result, default=str)[:500])
            except Exception as exc:
                logger.warning("Stitch generate_screen_from_text failed: %s", exc)
                mcp_screen_result = {"error": str(exc)}

            # --- Step D: Retrieve exports ---
            screen_id = None
            if mcp_screen_result and "error" not in mcp_screen_result:
                screen_id = (
                    mcp_screen_result.get("screen_id")
                    or mcp_screen_result.get("id")
                )

            if screen_id:
                try:
                    mcp_export_result = _run_async(_call_stitch_tool(
                        "get_exports",
                        {
                            "project_id": project_id,
                            "screen_id": screen_id,
                        },
                    ))
                except Exception as exc:
                    logger.warning("Stitch get_exports failed: %s", exc)
                    mcp_export_result = {"error": str(exc)}

        # --- Save artifacts to queue/ ---
        queue = _ensure_queue_dir()
        artifacts_saved: List[str] = []

        # Save enriched prompt for traceability
        prompt_path = queue / f"{safe_page}.prompt.md"
        prompt_path.write_text(enriched_prompt, encoding="utf-8")
        artifacts_saved.append(prompt_path.name)

        # Save HTML export (from MCP or placeholder)
        html_content = None
        if mcp_export_result and "error" not in mcp_export_result:
            html_content = (
                mcp_export_result.get("html")
                or mcp_export_result.get("content")
                or mcp_export_result.get("export")
            )
        if not html_content:
            # Generate a placeholder HTML that documents the request
            html_content = _generate_placeholder_html(page_name, prompt, device, design_system)

        html_path = queue / f"{safe_page}.html"
        html_path.write_text(html_content, encoding="utf-8")
        artifacts_saved.append(html_path.name)

        # Save screenshot if provided by MCP
        screenshot_saved = False
        if mcp_export_result and "error" not in mcp_export_result:
            screenshot_data = mcp_export_result.get("screenshot")
            if screenshot_data:
                import base64
                try:
                    png_bytes = base64.b64decode(screenshot_data)
                    screenshot_path = queue / f"{safe_page}.png"
                    screenshot_path.write_bytes(png_bytes)
                    artifacts_saved.append(screenshot_path.name)
                    screenshot_saved = True
                except Exception as exc:
                    logger.warning("Failed to decode screenshot: %s", exc)

        # Save raw MCP response for debugging
        if mcp_screen_result:
            meta_path = queue / f"{safe_page}.meta.json"
            meta_path.write_text(json.dumps({
                "generation_id": generation_id,
                "page_name": page_name,
                "device": device,
                "timestamp": timestamp,
                "mcp_screen_result": mcp_screen_result,
                "mcp_export_result": mcp_export_result,
            }, indent=2, default=str), encoding="utf-8")
            artifacts_saved.append(meta_path.name)

        # --- Update stitch.json with screen metadata ---
        screens = config.get("screens", {})
        screens[safe_page] = {
            "page_name": page_name,
            "device": device,
            "prompt": prompt,
            "generation_id": generation_id,
            "generated_at": timestamp,
            "artifacts": artifacts_saved,
            "mcp_used": mcp_available and project_id is not None,
            "screenshot": screenshot_saved,
            "html_file": f"{safe_page}.html",
        }
        config["screens"] = screens
        config["last_generated"] = timestamp
        _save_stitch_config(config)

        # --- Append to STITCH_LOG.md ---
        mcp_tag = "MCP" if (mcp_available and project_id) else "OFFLINE"
        _append_log(
            f"[{mcp_tag}] Generated screen `{page_name}` ({device}) "
            f"-> {len(artifacts_saved)} artifacts in queue/"
        )

        return {
            "status": "generated",
            "generation_id": generation_id,
            "page_name": page_name,
            "device": device,
            "mcp_used": mcp_available and project_id is not None,
            "artifacts": artifacts_saved,
            "html_file": f"{safe_page}.html",
            "screenshot": screenshot_saved,
            "timestamp": timestamp,
        }, 201

    @app.route('/api/stitch/screens', methods=['GET'])
    async def stitch_list_screens():
        """List all generated screens from stitch.json."""
        config = _load_stitch_config()
        screens = config.get("screens", {})
        return {
            "count": len(screens),
            "screens": screens,
            "last_generated": config.get("last_generated"),
        }

    @app.route('/api/stitch/screens/<page_name>', methods=['DELETE'])
    async def stitch_delete_screen(page_name: str):
        """Delete a screen entry and its queue artifacts."""
        safe_page = "".join(c if (c.isalnum() or c in "-_") else "_" for c in page_name)
        config = _load_stitch_config()
        screens = config.get("screens", {})

        if safe_page not in screens:
            return {"error": f"Screen '{page_name}' not found"}, 404

        # Remove queue artifacts
        screen_meta = screens.pop(safe_page)
        removed_files = []
        for artifact_name in screen_meta.get("artifacts", []):
            artifact_path = QUEUE_DIR / artifact_name
            if artifact_path.exists():
                artifact_path.unlink()
                removed_files.append(artifact_name)

        config["screens"] = screens
        _save_stitch_config(config)
        _append_log(f"Deleted screen `{page_name}` and {len(removed_files)} artifacts")

        return {
            "status": "deleted",
            "page_name": page_name,
            "removed_files": removed_files,
        }

    @app.route('/api/stitch/promote', methods=['POST'])
    async def stitch_promote_screen():
        """
        Promote a queue/{page}.html into the real webui location.

        Body: {
            "page_name": "dashboard",
            "target_path": "webui/pages/dashboard.html"   # relative to PROJECT_ROOT
        }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        page_name = body.get("page_name", "").strip()
        target_path = body.get("target_path", "").strip()

        if not page_name:
            return {"error": "Missing 'page_name'"}, 400
        if not target_path:
            return {"error": "Missing 'target_path'"}, 400

        safe_page = "".join(c if (c.isalnum() or c in "-_") else "_" for c in page_name)
        source = QUEUE_DIR / f"{safe_page}.html"

        if not source.exists():
            return {"error": f"Queue file not found: {safe_page}.html"}, 404

        # Resolve target relative to PROJECT_ROOT, prevent traversal above root
        target = (PROJECT_ROOT / target_path).resolve()
        if not str(target).startswith(str(PROJECT_ROOT)):
            return {"error": "Target path escapes project root"}, 400

        # Ensure parent directory exists
        target.parent.mkdir(parents=True, exist_ok=True)

        # Copy (not move) so queue retains the original
        shutil.copy2(source, target)

        # Update stitch.json
        config = _load_stitch_config()
        screens = config.get("screens", {})
        if safe_page in screens:
            screens[safe_page]["promoted_to"] = str(target.relative_to(PROJECT_ROOT))
            screens[safe_page]["promoted_at"] = datetime.now(timezone.utc).isoformat()
            config["screens"] = screens
            _save_stitch_config(config)

        _append_log(f"Promoted `{page_name}` -> {target.relative_to(PROJECT_ROOT)}")

        return {
            "status": "promoted",
            "page_name": page_name,
            "source": str(source.relative_to(PROJECT_ROOT)),
            "target": str(target.relative_to(PROJECT_ROOT)),
        }

    @app.route('/api/stitch/baton', methods=['GET'])
    async def stitch_get_baton():
        """Return next-prompt.md content (the baton for the next generation step)."""
        content = _load_text_file(NEXT_PROMPT)
        return {
            "exists": NEXT_PROMPT.exists(),
            "content": content,
            "length": len(content),
        }

    @app.route('/api/stitch/baton', methods=['POST'])
    async def stitch_update_baton():
        """Update next-prompt.md content."""
        from flask import request

        body = request.get_json(silent=True) or {}
        content = body.get("content")
        if content is None:
            return {"error": "Missing 'content' field"}, 400
        _write_text_file(NEXT_PROMPT, content)
        _append_log(f"next-prompt.md updated ({len(content)} chars)")
        return {"status": "updated", "length": len(content)}

    @app.route('/api/stitch/log', methods=['GET'])
    async def stitch_get_log():
        """Return STITCH_LOG.md content."""
        from flask import request

        content = _load_text_file(STITCH_LOG)
        # Optionally support ?tail=N to return only last N lines
        tail = request.args.get("tail", type=int)
        if tail and tail > 0:
            lines = content.splitlines()
            content = "\n".join(lines[-tail:])
        return {
            "exists": STITCH_LOG.exists(),
            "content": content,
            "length": len(content),
        }

    @app.route('/api/stitch/log', methods=['DELETE'])
    async def stitch_clear_log():
        """Clear STITCH_LOG.md."""
        if STITCH_LOG.exists():
            STITCH_LOG.write_text("# Stitch Generation Log\n", encoding="utf-8")
        return {"status": "cleared"}

    logger.info("Stitch MCP integration API routes registered")
