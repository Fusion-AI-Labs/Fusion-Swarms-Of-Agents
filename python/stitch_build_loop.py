"""
Stitch Build Loop — Automated UI Generation Pipeline

Reads next-prompt.md baton -> calls Stitch MCP -> saves artifacts -> promotes to webui -> updates baton.
Can be run as a standalone script or imported as a module.

Pipeline per iteration:
  1. Parse baton (next-prompt.md) for current page task
  2. Load DESIGN.md for design system block
  3. Check SITE.md to avoid duplicate pages
  4. Call Stitch MCP (create_project if needed, generate_screen_from_text, get_screen)
  5. Save artifacts to queue/{page}.html and queue/{page}.png
  6. Promote HTML into webui/components/ as Alpine.js x-component
  7. Update SITE.md with the new page
  8. Append to STITCH_LOG.md
  9. Update baton (next-prompt.md) with next task
  10. Loop until all pages generated or max iterations reached
"""
import json
import os
import re
import shutil
import logging
import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

logger = logging.getLogger("StitchBuildLoop")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STITCH_JSON = PROJECT_ROOT / "stitch.json"
DESIGN_MD = PROJECT_ROOT / "DESIGN.md"
SITE_MD = PROJECT_ROOT / "SITE.md"
QUEUE_DIR = PROJECT_ROOT / "queue"
STITCH_LOG = PROJECT_ROOT / "STITCH_LOG.md"
NEXT_PROMPT = PROJECT_ROOT / "next-prompt.md"
WEBUI_COMPONENTS = PROJECT_ROOT / "webui" / "components"

# Valid device types accepted by Stitch MCP
VALID_DEVICES = {"DESKTOP", "MOBILE", "TABLET"}

# Default Stitch MCP tool prefix (discovered at runtime)
DEFAULT_TOOL_PREFIX = "stitch"


class StitchBuildLoop:
    """Orchestrates the Stitch MCP build loop for automated UI generation."""

    def __init__(self):
        self.config = self._load_config()
        self.design_system = self._load_design_system()
        self._stitch_prefix: Optional[str] = None

    # ------------------------------------------------------------------
    # Config helpers
    # ------------------------------------------------------------------

    def _load_config(self) -> dict:
        """Load stitch.json. Returns a default dict on missing/corrupt file."""
        try:
            if STITCH_JSON.exists():
                data = json.loads(STITCH_JSON.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to read stitch.json: %s", exc)
        return {
            "projectId": None,
            "projectName": "Fusion Swarms Of Agents",
            "defaultDevice": "DESKTOP",
            "screens": {},
        }

    def _save_config(self):
        """Atomically save stitch.json."""
        self.config["lastRunAt"] = datetime.now(timezone.utc).isoformat()
        tmp = STITCH_JSON.with_suffix(".tmp")
        try:
            tmp.write_text(
                json.dumps(self.config, indent=2, default=str),
                encoding="utf-8",
            )
            tmp.replace(STITCH_JSON)
        except OSError as exc:
            logger.error("Failed to write stitch.json: %s", exc)
            raise

    def _load_design_system(self) -> str:
        """Load DESIGN.md content. Returns empty string when missing."""
        try:
            if DESIGN_MD.exists():
                return DESIGN_MD.read_text(encoding="utf-8")
        except OSError as exc:
            logger.warning("Failed to read DESIGN.md: %s", exc)
        return ""

    def _load_sitemap(self) -> str:
        """Load SITE.md content. Returns empty string when missing."""
        try:
            if SITE_MD.exists():
                return SITE_MD.read_text(encoding="utf-8")
        except OSError as exc:
            logger.warning("Failed to read SITE.md: %s", exc)
        return ""

    # ------------------------------------------------------------------
    # Baton (next-prompt.md) parsing and updating
    # ------------------------------------------------------------------

    def _parse_baton(self) -> dict:
        """Parse next-prompt.md YAML frontmatter + body content.

        Expected format:
          ---
          page: "page-name"
          device: "DESKTOP"
          output_html: "queue/page-name.html"
          output_png: "queue/page-name.png"
          ---
          # Goal
          ...body text...

        Returns dict with keys: page, device, output_html, output_png, body, raw.
        Returns empty dict if baton file is missing or unparseable.
        """
        if not NEXT_PROMPT.exists():
            logger.warning("Baton file not found: %s", NEXT_PROMPT)
            return {}

        raw = NEXT_PROMPT.read_text(encoding="utf-8")
        result: Dict[str, Any] = {"raw": raw}

        # Extract YAML frontmatter between --- delimiters
        fm_match = re.match(
            r"^---\s*\n(.*?)\n---\s*\n(.*)",
            raw,
            re.DOTALL,
        )
        if not fm_match:
            logger.warning("Baton file has no valid YAML frontmatter")
            result["body"] = raw
            return result

        frontmatter_text = fm_match.group(1)
        body = fm_match.group(2).strip()
        result["body"] = body

        # Parse simple YAML key: value pairs (no nested structures needed)
        for line in frontmatter_text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            kv_match = re.match(r'^(\w[\w_-]*)\s*:\s*"?([^"]*)"?\s*$', line)
            if kv_match:
                key = kv_match.group(1).strip()
                value = kv_match.group(2).strip()
                result[key] = value

        # Ensure required keys have defaults
        result.setdefault("page", "")
        result.setdefault("device", "DESKTOP")
        if result["page"]:
            safe = self._safe_name(result["page"])
            result.setdefault("output_html", f"queue/{safe}.html")
            result.setdefault("output_png", f"queue/{safe}.png")

        return result

    def _update_baton(self, next_page: str, next_goal: str):
        """Update next-prompt.md for the next iteration.

        Writes new YAML frontmatter + goal body, including the design system
        block as required by STITCH_RULES.md rule 7.
        """
        safe = self._safe_name(next_page)
        design_block = self.design_system if self.design_system else (
            "(NOTE: DESIGN.md not found in repository. Create DESIGN.md with "
            "design tokens, color palette, component specs, typography, spacing, "
            "shadows, animations, and responsive breakpoints before running Stitch.)"
        )

        content = f"""---
page: "{next_page}"
device: "DESKTOP"
output_html: "queue/{safe}.html"
output_png: "queue/{safe}.png"
---

# Goal

{next_goal}

# Wiring rules (NO placeholders)

- No `href="#"` or dead buttons.
- Every button/link must route to a real page/anchor.
- If something truly can't be wired yet, it MUST be labeled TODO and rendered disabled (non-clickable).

# Design system block (MUST include verbatim)

---BEGIN_DESIGN_SYSTEM---

{design_block}

---END_DESIGN_SYSTEM---
"""
        NEXT_PROMPT.write_text(content, encoding="utf-8")
        logger.info("Baton updated for next page: %s", next_page)

    # ------------------------------------------------------------------
    # Prompt builder
    # ------------------------------------------------------------------

    def _build_stitch_prompt(self, baton: dict) -> str:
        """Build the full Stitch prompt including design system block.

        Combines the page goal from the baton body with the full DESIGN.md
        content, device type, and wiring rules as required by STITCH_RULES.md.
        """
        page_name = baton.get("page", "unknown")
        device = baton.get("device", "DESKTOP")
        body = baton.get("body", "")

        parts = [
            f"# Screen: {page_name}",
            f"Device: {device}",
            "",
        ]

        # Include the baton body (goal, structure requirements, wiring rules)
        if body:
            parts.append(body)
            parts.append("")

        # If the body does not already contain the design system block, inject it
        if "---BEGIN_DESIGN_SYSTEM---" not in body:
            design_block = self.design_system if self.design_system else (
                "(DESIGN.md not found — generate it before running Stitch)"
            )
            parts.extend([
                "# Design System (DESIGN.md)",
                "",
                "---BEGIN_DESIGN_SYSTEM---",
                "",
                design_block,
                "",
                "---END_DESIGN_SYSTEM---",
            ])

        # Append integration constraints
        parts.extend([
            "",
            "# Integration constraints",
            "- Output self-contained HTML with inline CSS and inline JS",
            "- Use Google Material Symbols Outlined for icons",
            "- Dark theme: background #0f172a, cards #1e293b, text #e2e8f0",
            "- No external JS frameworks — Alpine.js will be injected on promotion",
            "- All interactive elements must have accessible labels",
            f"- Viewport: {device}",
        ])

        return "\n".join(parts)

    # ------------------------------------------------------------------
    # MCP bridge
    # ------------------------------------------------------------------

    def _get_mcp_client(self) -> Optional[Any]:
        """Attempt to obtain the MCPClientManager singleton.

        Returns None when the MCP subsystem is not available.
        """
        try:
            from python.mcp.client import get_mcp_client_manager
            return get_mcp_client_manager()
        except Exception:
            return None

    async def _discover_stitch_prefix(self) -> str:
        """Discover the Stitch MCP tool prefix by listing tools."""
        if self._stitch_prefix:
            return self._stitch_prefix

        mgr = self._get_mcp_client()
        if mgr is None:
            self._stitch_prefix = DEFAULT_TOOL_PREFIX
            return DEFAULT_TOOL_PREFIX

        client = mgr.get_client("stitch")
        if client is None:
            self._stitch_prefix = DEFAULT_TOOL_PREFIX
            return DEFAULT_TOOL_PREFIX

        try:
            tools = await client.list_tools()
            if tools:
                names = [t.name for t in tools]
                prefix = names[0]
                for name in names[1:]:
                    while not name.startswith(prefix):
                        prefix = prefix[:-1]
                        if not prefix:
                            break
                self._stitch_prefix = prefix.rstrip("_") if prefix else DEFAULT_TOOL_PREFIX
            else:
                self._stitch_prefix = DEFAULT_TOOL_PREFIX
        except Exception as exc:
            logger.debug("Stitch prefix discovery failed: %s", exc)
            self._stitch_prefix = DEFAULT_TOOL_PREFIX

        return self._stitch_prefix

    async def _call_stitch_tool(
        self, tool_name: str, arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a Stitch MCP tool via the MCP client manager.

        Returns the tool result dict, or an error dict on failure.
        """
        mgr = self._get_mcp_client()
        if mgr is None:
            return {"error": "MCP client manager not available"}
        try:
            result = await mgr.call_tool("stitch", tool_name, arguments)
            return result if result else {"error": "Empty response from Stitch MCP"}
        except Exception as exc:
            logger.error("Stitch MCP call failed (%s): %s", tool_name, exc)
            return {"error": str(exc)}

    async def _call_stitch_mcp(
        self, prompt: str, page_name: str, device: str = "DESKTOP"
    ) -> dict:
        """Call Stitch MCP tools in sequence:
        1. Ensure project exists (create_project if needed)
        2. Generate screen from text
        3. Get screen exports

        Returns: { "html_content": ..., "png_bytes": ..., "screen_id": ..., "mcp_used": True }
        On failure / MCP unavailable: { "error": ..., "mcp_used": False }
        """
        result: Dict[str, Any] = {"mcp_used": False}

        # Step B — Get or create project
        project_id = self.config.get("projectId")

        if not project_id:
            create_result = await self._call_stitch_tool("create_project", {
                "name": self.config.get("projectName", "Fusion Swarms UI"),
            })
            if "error" in create_result:
                result["error"] = f"create_project failed: {create_result['error']}"
                return result

            project_id = (
                create_result.get("projectId")
                or create_result.get("project_id")
                or create_result.get("id")
            )
            if not project_id:
                result["error"] = "create_project returned no projectId"
                return result

            self.config["projectId"] = project_id
            self.config["createdAt"] = datetime.now(timezone.utc).isoformat()
            self._save_config()
            logger.info("Created Stitch project: %s", project_id)

        # Step C — Generate screen from text
        gen_result = await self._call_stitch_tool("generate_screen_from_text", {
            "project_id": project_id,
            "prompt": prompt,
            "device": device,
            "page_name": page_name,
        })

        if "error" in gen_result:
            result["error"] = f"generate_screen_from_text failed: {gen_result['error']}"
            return result

        screen_id = (
            gen_result.get("screen_id")
            or gen_result.get("screenId")
            or gen_result.get("id")
        )

        if not screen_id:
            result["error"] = "generate_screen_from_text returned no screen_id"
            return result

        result["screen_id"] = screen_id

        # Step D — Get screen exports (HTML + screenshot)
        export_result = await self._call_stitch_tool("get_screen", {
            "project_id": project_id,
            "screen_id": screen_id,
        })

        if "error" in export_result:
            result["error"] = f"get_screen failed: {export_result['error']}"
            return result

        # Extract HTML content
        html_content = (
            export_result.get("html")
            or export_result.get("htmlCode", {}).get("content")
            or export_result.get("content")
            or export_result.get("export")
        )
        result["html_content"] = html_content

        # Extract screenshot PNG (may be base64-encoded)
        screenshot_data = (
            export_result.get("screenshot")
            or export_result.get("screenshot", {}).get("data")
            if isinstance(export_result.get("screenshot"), dict)
            else export_result.get("screenshot")
        )
        if screenshot_data and isinstance(screenshot_data, str):
            try:
                result["png_bytes"] = base64.b64decode(screenshot_data)
            except Exception as exc:
                logger.warning("Failed to decode screenshot base64: %s", exc)
        elif screenshot_data and isinstance(screenshot_data, bytes):
            result["png_bytes"] = screenshot_data

        result["mcp_used"] = True
        result["raw_export"] = export_result
        return result

    # ------------------------------------------------------------------
    # Artifact saving
    # ------------------------------------------------------------------

    def _save_artifacts(self, page_name: str, html_content: str, png_content: Optional[bytes]):
        """Save HTML and PNG to queue/ directory.

        Creates the queue/ directory if it does not exist. Saves:
          - queue/{page_name}.html
          - queue/{page_name}.png  (if png_content is provided)
          - queue/{page_name}.prompt.md  (the enriched prompt for traceability)
        """
        QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        safe = self._safe_name(page_name)

        html_path = QUEUE_DIR / f"{safe}.html"
        html_path.write_text(html_content, encoding="utf-8")
        logger.info("Saved HTML artifact: %s", html_path)

        if png_content:
            png_path = QUEUE_DIR / f"{safe}.png"
            png_path.write_bytes(png_content)
            logger.info("Saved PNG artifact: %s", png_path)

    # ------------------------------------------------------------------
    # Promotion to webui
    # ------------------------------------------------------------------

    def _promote_to_webui(self, page_name: str) -> str:
        """Promote queue/{page}.html into webui/components/ as Alpine.js component.

        The promotion process:
          1. Read the queue HTML
          2. Determine the target section from SITE.md (e.g. dashboard/, messaging/)
          3. Wrap/adjust the HTML for Alpine.js x-component usage
          4. Write to webui/components/{section}/{page}-dashboard.html
          5. Return the target path (relative to PROJECT_ROOT)
        """
        safe = self._safe_name(page_name)
        source = QUEUE_DIR / f"{safe}.html"

        if not source.exists():
            raise FileNotFoundError(f"Queue file not found: {source}")

        html = source.read_text(encoding="utf-8")

        # Determine target section and file from SITE.md route mapping
        section, target_filename = self._resolve_target_path(page_name)

        target_dir = WEBUI_COMPONENTS / section
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / target_filename

        # Transform HTML for Alpine.js x-component integration:
        # - Ensure the root div has x-data attribute
        # - Inject Alpine.js store initialization if not already present
        promoted_html = self._transform_for_alpine(html, page_name)

        target_path.write_text(promoted_html, encoding="utf-8")
        logger.info("Promoted %s -> %s", source, target_path)

        # Return path relative to PROJECT_ROOT for logging/config
        return str(target_path.relative_to(PROJECT_ROOT))

    def _resolve_target_path(self, page_name: str) -> Tuple[str, str]:
        """Resolve the webui/components target section and filename for a page.

        Uses SITE.md route info when available, otherwise infers from page_name.
        Returns (section_dir, filename) e.g. ("dashboard", "command-center.html").
        """
        sitemap = self._load_sitemap()
        safe = self._safe_name(page_name)

        # Try to find the page in SITE.md route column
        # Pattern: | `key` | Label | Description | `section/filename.html` |
        for line in sitemap.splitlines():
            # Match table rows with the page key
            row_match = re.match(
                r"\|\s*`?" + re.escape(page_name) + r"`?\s*\|.*\|\s*`?([^`|]+)`?\s*\|",
                line,
            )
            if row_match:
                route = row_match.group(1).strip()
                if "/" in route:
                    parts = route.rsplit("/", 1)
                    return parts[0], parts[1]

        # Fallback: use the page name as both section and filename
        # e.g. page_name="command-center" -> section="dashboard", file="command-center.html"
        section_map = {
            "command-center": "dashboard",
            "dashboard": "dashboard",
            "messaging": "messaging",
            "voice": "voice",
            "providers": "providers",
            "tiers": "tiers",
            "prompts": "prompts",
            "evaluation": "evaluation",
            "imagegen": "image-gen",
            "image-gen": "image-gen",
            "batch": "batch",
            "training": "training",
            "uigen": "ui-gen",
            "ui-gen": "ui-gen",
            "workflows": "workflows",
            "agents": "agents",
            "tools": "tools",
            "deployment": "deployment",
            "security": "security",
            "mcp": "mcp",
            "memory": "memory",
            "settings": "settings",
        }

        section = section_map.get(safe, safe)
        filename = f"{safe}-dashboard.html" if not safe.endswith("-dashboard") else f"{safe}.html"
        return section, filename

    def _transform_for_alpine(self, html: str, page_name: str) -> str:
        """Transform raw Stitch HTML output into an Alpine.js x-component.

        Transformations applied:
          - If there is a full <html>/<head>/<body> structure, extract the <body> content
          - Ensure the outermost div has x-data and x-init attributes
          - Add module script import for the page's Alpine store (if applicable)
        """
        safe = self._safe_name(page_name)
        store_name = safe.replace("-", "")  # e.g. "commandcenter"

        # Extract body content if full HTML document
        body_match = re.search(
            r"<body[^>]*>(.*)</body>",
            html,
            re.DOTALL | re.IGNORECASE,
        )
        body_content = body_match.group(1).strip() if body_match else html

        # Check if the content already has x-data on its root element
        has_xdata = re.search(r'x-data\s*[=\s]', body_content[:500])

        if has_xdata:
            # Already Alpine-compatible, just wrap with the module import header
            inner = body_content
        else:
            # Wrap in an Alpine x-data div
            inner = (
                f'<div x-data x-init="$store.{store_name} && $store.{store_name}.init()">\n'
                f"  {body_content}\n"
                f"</div>"
            )

        # Build the final x-component HTML
        section, _ = self._resolve_target_path(page_name)
        promoted = f"""<html>

<head>
  <script type="module">
    // Auto-generated by Stitch Build Loop
    // Store import — create {section}/{safe}-store.js if needed
  </script>
</head>

<body>
  {inner}
</body>

</html>"""
        return promoted

    # ------------------------------------------------------------------
    # Sitemap management
    # ------------------------------------------------------------------

    def _page_exists_in_sitemap(self, page_name: str) -> bool:
        """Check if a page key already exists in SITE.md existing pages."""
        sitemap = self._load_sitemap()
        safe = self._safe_name(page_name)
        # Check for the page key in table rows: | `key` |
        pattern = rf"\|\s*`?{re.escape(safe)}`?\s*\|"
        return bool(re.search(pattern, sitemap))

    def _update_sitemap(self, page_name: str, route: str):
        """Add the new page to SITE.md existing pages list.

        Appends the page to the appropriate section table in SITE.md.
        If SITE.md does not exist, creates it with a minimal structure.
        """
        if not SITE_MD.exists():
            SITE_MD.write_text(
                "# SITE.md -- Sitemap + Page Inventory\n\n"
                "## Existing Pages\n\n"
                "| Key | Label | Description | Route / File |\n"
                "|-----|-------|-------------|-------------|\n",
                encoding="utf-8",
            )

        sitemap = self._load_sitemap()
        safe = self._safe_name(page_name)

        # If page already in sitemap, skip
        if self._page_exists_in_sitemap(page_name):
            logger.info("Page '%s' already exists in SITE.md, skipping update", page_name)
            return

        # Build a label from the page name
        label = page_name.replace("-", " ").replace("_", " ").title()

        # Determine which section the page belongs to
        section_key = self._classify_page_section(page_name)

        # Build the new table row
        new_row = f"| `{safe}` | {label} | Auto-generated by Stitch Build Loop | `{route}` |"

        # Try to append the row after the section header table
        section_headers = {
            "core": "### Core",
            "ai_models": "### AI & Models",
            "generation": "### Generation",
            "automation": "### Automation",
            "infrastructure": "### Infrastructure",
        }
        target_header = section_headers.get(section_key, "### Core")

        # Find the section and append after the last table row in that section
        lines = sitemap.splitlines()
        insert_idx = None
        in_target_section = False

        for i, line in enumerate(lines):
            if line.strip() == target_header:
                in_target_section = True
                continue
            if in_target_section:
                # We're in the right section; find end of its table
                if line.startswith("###") or (line.startswith("---") and i > 0):
                    # Hit next section or separator — insert before this line
                    insert_idx = i
                    break
                if line.startswith("|") and not line.startswith("|---") and not line.startswith("| Key"):
                    insert_idx = i + 1  # After the last table row seen so far

        if insert_idx is None:
            # Fallback: append before "## Planned Pages" or at end
            for i, line in enumerate(lines):
                if "## Planned Pages" in line:
                    insert_idx = i
                    break
            if insert_idx is None:
                insert_idx = len(lines)

        lines.insert(insert_idx, new_row)
        SITE_MD.write_text("\n".join(lines), encoding="utf-8")
        logger.info("Added '%s' to SITE.md", page_name)

    def _classify_page_section(self, page_name: str) -> str:
        """Classify a page name into a SITE.md section key."""
        classification = {
            "command-center": "core",
            "dashboard": "core",
            "chat": "core",
            "messaging": "core",
            "voice": "core",
            "providers": "ai_models",
            "tiers": "ai_models",
            "prompts": "ai_models",
            "evaluation": "ai_models",
            "imagegen": "generation",
            "image-gen": "generation",
            "batch": "generation",
            "training": "generation",
            "uigen": "generation",
            "ui-gen": "generation",
            "workflows": "automation",
            "agents": "automation",
            "tools": "automation",
            "deployment": "infrastructure",
            "security": "infrastructure",
            "mcp": "infrastructure",
            "memory": "infrastructure",
            "settings": "infrastructure",
        }
        safe = self._safe_name(page_name)
        return classification.get(safe, "core")

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------

    def _append_log(self, entry: dict):
        """Append structured entry to STITCH_LOG.md following the format in STITCH_RULES.md.

        Entry dict should contain:
          - page, projectId, prompt (full), screen_id, artifacts, target_paths,
            verification, issues
        """
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        # Truncate prompt to keep log readable (full prompt is in queue/*.prompt.md)
        prompt_text = entry.get("prompt", "")
        prompt_preview = prompt_text[:500] + "..." if len(prompt_text) > 500 else prompt_text

        log_entry = f"""
---

## Run: {ts}

- **Timestamp:** {ts}
- **Page:** `{entry.get('page', 'unknown')}`
- **Stitch projectId:** `{entry.get('projectId', 'N/A')}`
- **Stitch prompt (preview):**
  ```
  {prompt_preview}
  ```
- **Stitch screen id:** `{entry.get('screen_id', 'N/A')}`
- **Saved artifacts:**
  - `queue/{self._safe_name(entry.get('page', 'unknown'))}.html`
  - `queue/{self._safe_name(entry.get('page', 'unknown'))}.png`
- **Integration target path(s):** `{entry.get('target_path', 'N/A')}`
- **MCP used:** {entry.get('mcp_used', False)}
- **Verification:** {entry.get('verification', 'pending')}
- **Known issues / TODO:** {entry.get('issues', 'None')}
"""

        try:
            # Remove the "(No runs yet)" placeholder on first real run
            if STITCH_LOG.exists():
                existing = STITCH_LOG.read_text(encoding="utf-8")
                if "(No runs yet)" in existing:
                    existing = existing.replace("(No runs yet)", "")
                    STITCH_LOG.write_text(existing, encoding="utf-8")

            with STITCH_LOG.open("a", encoding="utf-8") as fh:
                fh.write(log_entry)
        except OSError as exc:
            logger.error("Failed to append to STITCH_LOG.md: %s", exc)

        # Also save the full prompt to a traceable file in queue/
        safe = self._safe_name(entry.get("page", "unknown"))
        prompt_path = QUEUE_DIR / f"{safe}.prompt.md"
        QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        try:
            prompt_path.write_text(prompt_text, encoding="utf-8")
        except OSError as exc:
            logger.warning("Failed to save prompt file: %s", exc)

    # ------------------------------------------------------------------
    # Placeholder generator (fallback when MCP is unavailable)
    # ------------------------------------------------------------------

    def _generate_placeholder_html(
        self, page_name: str, prompt: str, device: str
    ) -> str:
        """Generate a self-contained placeholder HTML when Stitch MCP is not reachable.

        Matches the styling from stitch_integration.py but includes more
        structural hints so the placeholder is useful as a layout skeleton.
        """
        width_map = {"DESKTOP": "1440px", "TABLET": "768px", "MOBILE": "375px"}
        viewport_width = width_map.get(device, "1440px")
        escaped_prompt = (
            prompt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )
        escaped_page = (
            page_name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        label = page_name.replace("-", " ").replace("_", " ").title()

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escaped_page} — Stitch Placeholder</title>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0" />
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Inter', system-ui, -apple-system, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            min-height: 100vh;
            padding: 2rem;
        }}
        .dashboard-page-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.5rem;
        }}
        .dashboard-page-header h2 {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 1.25rem;
            color: #f1f5f9;
        }}
        .placeholder-card {{
            max-width: {viewport_width};
            width: 100%;
            padding: 2rem;
            background: #1e293b;
            border-radius: 0.75rem;
            border: 1px dashed #475569;
            margin-bottom: 1rem;
        }}
        .placeholder-card h3 {{
            font-size: 1rem;
            color: #38bdf8;
            margin-bottom: 0.5rem;
        }}
        .meta {{
            font-size: 0.75rem;
            color: #64748b;
            margin-bottom: 1rem;
        }}
        .prompt-block {{
            background: #0f172a;
            padding: 1rem;
            border-radius: 0.5rem;
            font-size: 0.875rem;
            line-height: 1.6;
            white-space: pre-wrap;
            color: #94a3b8;
            max-height: 400px;
            overflow-y: auto;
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
        .widget-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }}
        .widget-card {{
            background: #1e293b;
            border-radius: 0.75rem;
            padding: 1.25rem;
            border: 1px solid #334155;
        }}
        .widget-card-title {{
            font-size: 0.75rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        .widget-card-value {{
            font-size: 1.5rem;
            font-weight: 700;
            color: #f1f5f9;
            margin-top: 0.5rem;
        }}
    </style>
</head>
<body>
    <div class="dashboard-page">
        <div class="dashboard-page-header">
            <h2>
                <span class="material-symbols-outlined">dashboard</span>
                {label}
            </h2>
            <div class="meta">
                <span class="badge badge--device">{device}</span>
                <span class="badge badge--offline">MCP Offline — Placeholder</span>
                Generated {ts}
            </div>
        </div>

        <div class="widget-grid">
            <div class="widget-card">
                <div class="widget-card-title">Status</div>
                <div class="widget-card-value">Awaiting Stitch</div>
            </div>
            <div class="widget-card">
                <div class="widget-card-title">Page</div>
                <div class="widget-card-value">{escaped_page}</div>
            </div>
            <div class="widget-card">
                <div class="widget-card-title">Device</div>
                <div class="widget-card-value">{device}</div>
            </div>
        </div>

        <div class="placeholder-card">
            <h3>Generation Prompt</h3>
            <div class="prompt-block">{escaped_prompt}</div>
        </div>
    </div>
</body>
</html>"""

    def _generate_placeholder_png(self, page_name: str) -> bytes:
        """Generate a minimal 1x1 transparent PNG as a placeholder screenshot.

        This avoids requiring PIL/Pillow. The PNG is a valid minimal file.
        """
        # Minimal valid 1x1 transparent PNG (67 bytes)
        return (
            b"\x89PNG\r\n\x1a\n"  # PNG signature
            b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
            b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
            b"\r\n\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )

    # ------------------------------------------------------------------
    # Planned pages resolution
    # ------------------------------------------------------------------

    def _get_remaining_pages(self) -> List[Dict[str, str]]:
        """Parse SITE.md to find pages that do NOT yet have webui component files.

        Returns a list of dicts: [{"key": "...", "label": "...", "route": "..."}]
        """
        sitemap = self._load_sitemap()
        remaining = []

        for line in sitemap.splitlines():
            # Match table rows: | `key` | Label | Description | `route/file.html` |
            row_match = re.match(
                r"\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*`?([^`|]*)`?\s*\|",
                line,
            )
            if not row_match:
                continue

            key = row_match.group(1).strip()
            label = row_match.group(2).strip()
            description = row_match.group(3).strip()
            route = row_match.group(4).strip()

            if not route or route == "\u2014" or route == "-":
                # No route (e.g. chat) — skip
                continue

            # Check if the webui component file already exists
            target = WEBUI_COMPONENTS / route
            if not target.exists():
                remaining.append({
                    "key": key,
                    "label": label,
                    "description": description,
                    "route": route,
                })

        return remaining

    def _build_goal_for_page(self, page_info: Dict[str, str]) -> str:
        """Build a reasonable generation goal string for a page from its SITE.md metadata."""
        key = page_info.get("key", "unknown")
        label = page_info.get("label", key.replace("-", " ").title())
        description = page_info.get("description", "")

        return (
            f"- Primary user goal: {description or f'Manage {label} functionality'}\n"
            f"- Page: {label} dashboard\n"
            f"- Data shown: Status overview, configuration, actions, logs\n"
            f"- Primary CTA: Main action button for {label}\n"
            f"- Navigation targets: All dashboard pages via tab bar\n"
            f"- Error/empty states: 'No data' placeholder cards"
        )

    # ------------------------------------------------------------------
    # Core loop execution
    # ------------------------------------------------------------------

    async def run_once(self) -> dict:
        """Execute one iteration of the build loop.

        Steps:
          1. Parse baton (next-prompt.md)
          2. Check sitemap for duplicates
          3. Build Stitch prompt
          4. Call Stitch MCP (with fallback to placeholders)
          5. Save artifacts to queue/
          6. Promote to webui/components/
          7. Update SITE.md
          8. Log the run
          9. Update baton for next iteration

        Returns a result dict with status information.
        """
        result: Dict[str, Any] = {
            "status": "unknown",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # 1. Parse baton
        baton = self._parse_baton()
        page_name = baton.get("page", "").strip()
        device = baton.get("device", "DESKTOP").upper()

        if not page_name:
            result["status"] = "no_baton"
            result["message"] = "No page specified in next-prompt.md baton"
            logger.warning(result["message"])
            return result

        if device not in VALID_DEVICES:
            device = "DESKTOP"

        result["page"] = page_name
        result["device"] = device
        logger.info("Build loop iteration: page=%s, device=%s", page_name, device)

        # 2. Check sitemap for duplicates
        safe = self._safe_name(page_name)
        queue_html = QUEUE_DIR / f"{safe}.html"
        section, target_filename = self._resolve_target_path(page_name)
        target_path = WEBUI_COMPONENTS / section / target_filename

        if target_path.exists():
            result["status"] = "duplicate"
            result["message"] = (
                f"Page '{page_name}' already exists at {target_path.relative_to(PROJECT_ROOT)}. "
                "Skipping generation."
            )
            logger.info(result["message"])
            # Even though it's a duplicate, still advance the baton
            self._advance_baton_to_next(page_name)
            return result

        # 3. Build Stitch prompt
        prompt = self._build_stitch_prompt(baton)
        result["prompt_length"] = len(prompt)

        # 4. Call Stitch MCP (with fallback)
        html_content: Optional[str] = None
        png_bytes: Optional[bytes] = None
        screen_id: Optional[str] = None
        mcp_used = False

        try:
            mcp_result = await self._call_stitch_mcp(prompt, page_name, device)
            mcp_used = mcp_result.get("mcp_used", False)
            screen_id = mcp_result.get("screen_id")

            if mcp_used and "error" not in mcp_result:
                html_content = mcp_result.get("html_content")
                png_bytes = mcp_result.get("png_bytes")
                logger.info("Stitch MCP returned HTML (%s bytes) + PNG (%s bytes)",
                            len(html_content) if html_content else 0,
                            len(png_bytes) if png_bytes else 0)
            else:
                error_msg = mcp_result.get("error", "Unknown MCP error")
                logger.warning("Stitch MCP unavailable or failed: %s — using placeholders", error_msg)
                result["mcp_error"] = error_msg

        except Exception as exc:
            logger.warning("Stitch MCP call raised exception: %s — using placeholders", exc)
            result["mcp_error"] = str(exc)

        # Fallback: generate placeholder files if MCP did not produce content
        if not html_content:
            html_content = self._generate_placeholder_html(page_name, prompt, device)
            logger.info("Generated placeholder HTML for %s", page_name)

        if not png_bytes:
            png_bytes = self._generate_placeholder_png(page_name)
            logger.info("Generated placeholder PNG for %s", page_name)

        result["mcp_used"] = mcp_used

        # 5. Save artifacts to queue/
        self._save_artifacts(page_name, html_content, png_bytes)
        result["artifacts"] = [f"queue/{safe}.html", f"queue/{safe}.png"]

        # 6. Promote to webui/components/
        try:
            promoted_path = self._promote_to_webui(page_name)
            result["promoted_to"] = promoted_path
        except Exception as exc:
            logger.error("Failed to promote %s: %s", page_name, exc)
            result["promotion_error"] = str(exc)
            promoted_path = "N/A"

        # 7. Update SITE.md
        route = f"{section}/{target_filename}"
        self._update_sitemap(page_name, route)

        # 8. Log the run
        self._append_log({
            "page": page_name,
            "projectId": self.config.get("projectId"),
            "prompt": prompt,
            "screen_id": screen_id,
            "target_path": promoted_path,
            "mcp_used": mcp_used,
            "verification": "pending",
            "issues": result.get("mcp_error", "None"),
        })

        # 9. Update stitch.json screens registry
        screens = self.config.get("screens", {})
        screens[safe] = {
            "page_name": page_name,
            "device": device,
            "generated_at": result["timestamp"],
            "screen_id": screen_id,
            "mcp_used": mcp_used,
            "promoted_to": promoted_path,
            "html_file": f"{safe}.html",
        }
        self.config["screens"] = screens
        self._save_config()

        # 10. Update baton for next iteration
        self._advance_baton_to_next(page_name)

        result["status"] = "success"
        logger.info("Build loop iteration complete: %s -> %s", page_name, promoted_path)
        return result

    def _advance_baton_to_next(self, completed_page: str):
        """Determine the next page to generate and update the baton.

        Uses SITE.md remaining pages list to find the next ungenerated page.
        If all pages are done, clears the baton.
        """
        remaining = self._get_remaining_pages()

        # Filter out the page we just completed
        safe_completed = self._safe_name(completed_page)
        remaining = [
            p for p in remaining
            if self._safe_name(p["key"]) != safe_completed
        ]

        if not remaining:
            # All pages done — write a "complete" baton
            content = """---
page: ""
device: "DESKTOP"
---

# All pages generated

All pages from SITE.md have been generated and promoted to webui/components/.
No further iterations needed.
"""
            NEXT_PROMPT.write_text(content, encoding="utf-8")
            logger.info("All pages generated. Baton cleared.")
            return

        # Pick the next page
        next_page = remaining[0]
        goal = self._build_goal_for_page(next_page)
        self._update_baton(next_page["key"], goal)
        logger.info("Baton advanced to next page: %s", next_page["key"])

    async def run_loop(self, max_iterations: int = 20):
        """Run the build loop until all pages are generated or max iterations reached.

        Each iteration calls run_once(). The loop stops when:
          - The baton has no page specified (all done)
          - max_iterations is reached
          - A critical error occurs
        """
        results: List[Dict[str, Any]] = []

        for i in range(1, max_iterations + 1):
            logger.info("=== Build Loop Iteration %d / %d ===", i, max_iterations)

            try:
                result = await self.run_once()
                results.append(result)

                status = result.get("status", "unknown")
                page = result.get("page", "N/A")

                if status == "no_baton":
                    logger.info("No baton page found — loop complete after %d iterations", i)
                    break

                if status == "success":
                    logger.info(
                        "Iteration %d: Generated '%s' -> %s",
                        i, page, result.get("promoted_to", "N/A"),
                    )
                elif status == "duplicate":
                    logger.info("Iteration %d: Skipped duplicate '%s'", i, page)
                else:
                    logger.warning("Iteration %d: Unexpected status '%s' for '%s'", i, status, page)

                # Check if there are remaining pages
                remaining = self._get_remaining_pages()
                if not remaining:
                    logger.info("All pages generated. Loop complete after %d iterations.", i)
                    break

            except KeyboardInterrupt:
                logger.info("Build loop interrupted by user at iteration %d", i)
                break
            except Exception as exc:
                logger.error("Critical error in iteration %d: %s", i, exc, exc_info=True)
                results.append({
                    "status": "error",
                    "iteration": i,
                    "error": str(exc),
                })
                break

        # Summary
        success_count = sum(1 for r in results if r.get("status") == "success")
        skip_count = sum(1 for r in results if r.get("status") == "duplicate")
        error_count = sum(1 for r in results if r.get("status") == "error")

        logger.info(
            "Build loop finished: %d total, %d success, %d skipped, %d errors",
            len(results), success_count, skip_count, error_count,
        )

        return {
            "iterations": len(results),
            "success": success_count,
            "skipped": skip_count,
            "errors": error_count,
            "results": results,
        }

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_name(name: str) -> str:
        """Sanitise a page name for filesystem use.

        Replaces non-alphanumeric characters (except hyphens and underscores)
        with underscores.
        """
        return "".join(c if (c.isalnum() or c in "-_") else "_" for c in name)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import asyncio
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    loop_runner = StitchBuildLoop()

    # Parse CLI args
    mode = "once"
    max_iter = 20

    for arg in sys.argv[1:]:
        if arg == "--loop":
            mode = "loop"
        elif arg.startswith("--max="):
            try:
                max_iter = int(arg.split("=", 1)[1])
            except ValueError:
                pass
        elif arg == "--help":
            print(
                "Usage: python stitch_build_loop.py [--loop] [--max=N]\n"
                "\n"
                "  (default)   Run one iteration of the build loop\n"
                "  --loop      Run the full loop until all pages are generated\n"
                "  --max=N     Maximum iterations for --loop mode (default: 20)\n"
            )
            sys.exit(0)

    if mode == "loop":
        summary = asyncio.run(loop_runner.run_loop(max_iterations=max_iter))
        print(json.dumps(summary, indent=2, default=str))
    else:
        result = asyncio.run(loop_runner.run_once())
        print(json.dumps(result, indent=2, default=str))
