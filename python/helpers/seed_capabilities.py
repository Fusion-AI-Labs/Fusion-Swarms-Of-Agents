"""
Seed Capability Knowledge — posts knowledge MD files to Rust memory DB.

Reads 13 knowledge files from knowledge/custom/main/ and POSTs each to
the Rust memory API (port 37778) with obs_type="system" so agents can
answer capability questions via the recall extension.

Called once at server startup after _ensure_rust_memory() confirms the
Rust API is reachable. Idempotent: skips if system observations already
exist in the database.

Concept tag mapping per file enables targeted search by the recall system.
"""

import os
import glob
from typing import Optional

from python.helpers.print_style import PrintStyle

# Rust memory API config (matches archivist.py)
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"

_printer = PrintStyle(font_color="#FFD700", bold=True, padding=False)

# ── Concept tag mapping: filename → concept tags ──────────────────────
KNOWLEDGE_CONCEPTS: dict[str, list[str]] = {
    "capabilities_overview.md": ["capabilities", "features", "overview"],
    "architecture_and_infrastructure.md": ["architecture", "infrastructure", "design"],
    "api_endpoints.md": ["api", "endpoints", "routes"],
    "providers_and_models.md": ["providers", "models", "llm"],
    "codebase_key_files.md": ["codebase", "files", "structure"],
    "system_self_awareness.md": ["self-awareness", "identity", "system"],
    "voice_and_speech_system.md": ["voice", "speech", "tts", "stt"],
    "cli_monitor_and_daemons.md": ["cli-monitor", "daemon", "monitoring"],
    "genui_and_webui_components.md": ["genui", "webui", "components"],
    "swarm_orchestration.md": ["swarm", "orchestration", "multi-agent"],
    "GOD_AGENTS_PLAN.md": ["god-agents", "plan", "pyramid"],
    "god_agents_operations.md": ["god-agents", "operations", "api"],
    "supervisor_operations.md": ["supervisor", "operations", "management"],
}

# All system observations share this concept for easy lookup
_SYSTEM_CONCEPT = "system-capability"


def _extract_title(content: str, filename: str) -> str:
    """Extract title from first # heading, fallback to filename."""
    for line in content.split("\n"):
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()[:120]
    # Fallback: clean up filename
    return filename.replace(".md", "").replace("_", " ").title()[:120]


async def check_already_seeded() -> Optional[int]:
    """Check how many system observations already exist in Rust memory.

    Returns the count, or None if the API is unreachable.
    """
    try:
        import aiohttp
        params = {"query": _SYSTEM_CONCEPT, "obs_type": "system", "limit": 50}
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=2)
        ) as session:
            async with session.get(
                f"{_RUST_API_BASE}/api/memory/search", params=params
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("success") and data.get("data"):
                        obs = data["data"].get("observations", [])
                        return len(obs)
                    return 0
    except Exception:
        return None


async def seed_knowledge_to_rust(
    knowledge_dir: Optional[str] = None,
    force: bool = False,
) -> dict:
    """Read knowledge MD files and POST them to Rust memory as system observations.

    Args:
        knowledge_dir: Path to knowledge/custom/main/. Auto-detected if None.
        force: If True, skip idempotency check and re-seed all files.

    Returns:
        Dict with results: {"seeded": int, "skipped": int, "failed": int, "already_seeded": bool}
    """
    from python.helpers.archivist import MemoryArchivist

    result = {"seeded": 0, "skipped": 0, "failed": 0, "already_seeded": False, "errors": []}

    # Step 1: Check Rust API availability
    rust_ok = await MemoryArchivist.check_rust_available()
    if not rust_ok:
        _printer.print("[Seed] Rust memory API not available — skipping capability seeding")
        result["errors"].append("Rust API unreachable")
        return result

    # Step 2: Idempotency check (skip if already seeded)
    if not force:
        existing_count = await check_already_seeded()
        if existing_count is None:
            _printer.print("[Seed] Could not check existing seeds — Rust search failed")
            result["errors"].append("Idempotency check failed")
            return result
        if existing_count >= len(KNOWLEDGE_CONCEPTS):
            _printer.print(
                f"[Seed] Already seeded ({existing_count} system observations exist) — skipping"
            )
            result["already_seeded"] = True
            return result
        if existing_count > 0:
            _printer.print(
                f"[Seed] Partial seed detected ({existing_count}/{len(KNOWLEDGE_CONCEPTS)}) — re-seeding all"
            )

    # Step 3: Resolve knowledge directory
    if knowledge_dir is None:
        # Auto-detect relative to project root
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        knowledge_dir = os.path.join(project_root, "knowledge", "custom", "main")

    if not os.path.isdir(knowledge_dir):
        _printer.print(f"[Seed] Knowledge directory not found: {knowledge_dir}")
        result["errors"].append(f"Directory not found: {knowledge_dir}")
        return result

    # Step 4: Find and process MD files
    md_files = sorted(glob.glob(os.path.join(knowledge_dir, "*.md")))
    if not md_files:
        _printer.print(f"[Seed] No .md files found in {knowledge_dir}")
        result["errors"].append("No MD files found")
        return result

    _printer.print(f"[Seed] Found {len(md_files)} knowledge files — seeding to Rust memory...")

    # Step 5: Read each file and POST to Rust
    for filepath in md_files:
        filename = os.path.basename(filepath)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            if not content.strip():
                _printer.print(f"[Seed] Skipping empty file: {filename}")
                result["skipped"] += 1
                continue

            title = _extract_title(content, filename)
            concepts = KNOWLEDGE_CONCEPTS.get(filename, ["knowledge"])
            # Always include the system-capability concept for idempotency searches
            if _SYSTEM_CONCEPT not in concepts:
                concepts = concepts + [_SYSTEM_CONCEPT]

            saved = await MemoryArchivist.save_to_rust(
                text=content,
                obs_type="system",
                title=title,
                session_id="seed-capabilities",
                concepts=concepts,
            )

            if saved:
                result["seeded"] += 1
                _printer.print(f"[Seed] OK: {filename} ({len(content)} bytes)")
            else:
                result["failed"] += 1
                result["errors"].append(f"Save failed: {filename}")
                _printer.print(f"[Seed] FAILED: {filename}")

        except Exception as e:
            result["failed"] += 1
            result["errors"].append(f"{filename}: {str(e)[:80]}")
            _printer.print(f"[Seed] ERROR reading {filename}: {str(e)[:80]}")

    # Step 6: Summary
    _printer.print(
        f"[Seed] Complete: {result['seeded']} seeded, "
        f"{result['skipped']} skipped, {result['failed']} failed"
    )
    return result
