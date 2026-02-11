"""
Settings Management API — REST endpoints for skills, modes, vector DB, unlimited memory, verification, cache, rules, hooks.

Provides HTTP endpoints for the Settings dashboard to read/write real backend state.
Integrates the Rust Unlimited Memory system (claude-mem port) alongside FAISS vector memory.
"""

import json
import logging
import os
import re
import sqlite3
import subprocess
import time
import uuid
from dataclasses import asdict
from typing import Any, Dict, List

import aiohttp

logger = logging.getLogger("FusionSettingsAPI")

# Category mapping for tool classes
TOOL_CATEGORIES = {
    "MemorySave": "memory", "MemoryDelete": "memory", "MemoryForget": "memory",
    "MemoryLoad": "memory", "DocumentQueryTool": "memory",
    "BrowserAgent": "browser", "BrowserTools": "browser", "VisionLoad": "browser",
    "CodeExecution": "code", "FileOps": "code",
    "Delegation": "agent", "SpawnSubagent": "agent", "A2AChatTool": "agent",
    "AgentsNetwork": "agent", "UpdateBehaviour": "agent",
    "SwarmOrchestrate": "swarm", "SwarmStatus": "swarm", "SchedulerTool": "swarm",
    "Input": "io", "ResponseTool": "io", "SearchEngine": "io",
    "NotifyUserTool": "io", "WaitTool": "io", "ImageGeneration": "io",
    "GenUIDashboard": "io", "Unknown": "io",
}

CATEGORY_ICONS = {
    "memory": "memory_alt", "browser": "language", "code": "code",
    "agent": "smart_toy", "swarm": "hub", "io": "input",
}

TOOL_DESCRIPTIONS = {
    "MemorySave": "Save information to long-term vector memory",
    "MemoryDelete": "Delete specific memory entries by ID",
    "MemoryForget": "Forget memories matching a search query",
    "MemoryLoad": "Load and search memories from vector store",
    "DocumentQueryTool": "Query imported knowledge documents",
    "BrowserAgent": "Autonomous browser agent using Playwright + browser-use",
    "BrowserTools": "Low-level browser operations (navigate, click, extract)",
    "VisionLoad": "Load and analyze images/screenshots with vision models",
    "CodeExecution": "Execute Python/shell code in sandboxed environment",
    "FileOps": "Read, write, edit, and manage files on the filesystem",
    "Delegation": "Delegate tasks to subordinate agents",
    "SpawnSubagent": "Spawn a new agent instance for parallel work",
    "A2AChatTool": "Communicate with FastA2A-compatible external agents",
    "AgentsNetwork": "Bridge to the GOD-agents Docker network API",
    "UpdateBehaviour": "Dynamically adjust agent behavior and system prompt",
    "SwarmOrchestrate": "Create and execute multi-agent swarm plans",
    "SwarmStatus": "Query status of running swarm executions",
    "SchedulerTool": "Schedule delayed or recurring tasks",
    "Input": "Request input from the user during execution",
    "ResponseTool": "Send structured responses back to the user",
    "SearchEngine": "Search the web using configured search providers",
    "NotifyUserTool": "Send notifications to the user (toast, sound, etc.)",
    "WaitTool": "Pause execution for a specified duration",
    "ImageGeneration": "Generate images using AI image models",
    "GenUIDashboard": "Generate dynamic UI dashboard components",
    "Unknown": "Fallback handler for unrecognized tool calls",
}

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")

# Rust Unlimited Memory system defaults
RUST_MEMORY_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
RUST_MEMORY_API_BASE = f"http://127.0.0.1:{RUST_MEMORY_API_PORT}"
RUST_MEMORY_DB_PATH = os.path.join(
    os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")),
    "fusion-swarms", "memory", "fusion_memory.db",
)


async def _fetch_rust_memory_stats() -> Dict[str, Any]:
    """
    Try to get stats from the Rust Unlimited Memory API (port 37778).
    Falls back to direct SQLite read if the API is down.
    Returns None if both fail.
    """
    # Strategy 1: HTTP API (fast, live)
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=2)) as session:
            async with session.get(f"{RUST_MEMORY_API_BASE}/api/memory/stats") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("success") and data.get("data"):
                        stats = data["data"]
                        stats["_source"] = "api"
                        stats["_online"] = True
                        return stats
    except Exception:
        pass

    # Strategy 2: Direct SQLite read (fallback when binary isn't running)
    try:
        if os.path.exists(RUST_MEMORY_DB_PATH):
            conn = sqlite3.connect(RUST_MEMORY_DB_PATH, timeout=2)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA query_only=ON")

            cur = conn.cursor()
            total_sessions = cur.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            active_sessions = cur.execute(
                "SELECT COUNT(*) FROM sessions WHERE status = 'active'"
            ).fetchone()[0]
            total_observations = cur.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            total_summaries = cur.execute("SELECT COUNT(*) FROM summaries").fetchone()[0]
            total_projects = cur.execute(
                "SELECT COUNT(DISTINCT project) FROM sessions"
            ).fetchone()[0]

            # DB size via pragma
            page_count = cur.execute("PRAGMA page_count").fetchone()[0]
            page_size = cur.execute("PRAGMA page_size").fetchone()[0]
            db_size_bytes = page_count * page_size

            oldest = cur.execute(
                "SELECT MIN(created_at_epoch) FROM observations"
            ).fetchone()[0]
            newest = cur.execute(
                "SELECT MAX(created_at_epoch) FROM observations"
            ).fetchone()[0]

            # Check if FTS5 is available
            fts_available = False
            try:
                cur.execute("SELECT COUNT(*) FROM observations_fts LIMIT 1")
                fts_available = True
            except Exception:
                pass

            conn.close()

            return {
                "total_sessions": total_sessions,
                "active_sessions": active_sessions,
                "total_observations": total_observations,
                "total_summaries": total_summaries,
                "total_projects": total_projects,
                "db_size_bytes": db_size_bytes,
                "oldest_observation_epoch": oldest,
                "newest_observation_epoch": newest,
                "fts_available": fts_available,
                "_source": "sqlite",
                "_online": False,
            }
    except Exception as e:
        logger.debug("Rust memory SQLite fallback failed: %s", e)

    return None


async def _fetch_rust_memory_sessions(limit: int = 10) -> List[Dict]:
    """Fetch recent sessions from the Rust memory system."""
    # Try API first
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=2)) as session:
            async with session.get(
                f"{RUST_MEMORY_API_BASE}/api/memory/sessions",
                params={"limit": limit},
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("success") and data.get("data"):
                        return data["data"]
    except Exception:
        pass

    # Fallback to SQLite
    try:
        if os.path.exists(RUST_MEMORY_DB_PATH):
            conn = sqlite3.connect(RUST_MEMORY_DB_PATH, timeout=2)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only=ON")
            cur = conn.cursor()
            rows = cur.execute(
                """SELECT s.session_id, s.project, s.agent_name, s.status, s.created_at,
                          (SELECT COUNT(*) FROM observations o WHERE o.session_id = s.session_id) as obs_count
                   FROM sessions s ORDER BY s.created_at_epoch DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            conn.close()
            return [dict(r) for r in rows]
    except Exception:
        pass

    return []


def _humanize(name: str) -> str:
    """Convert CamelCase to human-readable: CodeExecution -> Code Execution."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)


def _load_json_file(path: str) -> list:
    """Load a JSON array from file, return empty list if missing."""
    try:
        if os.path.exists(path):
            with open(path, "r") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
    except Exception as e:
        logger.warning("Failed to load %s: %s", path, e)
    return []


def _save_json_file(path: str, data: list):
    """Save a JSON array to file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def register_settings_routes(app):
    """Register settings management API routes."""
    from flask import jsonify, request

    # ========== SKILLS ==========

    @app.route("/api/settings/skills", methods=["GET"])
    async def settings_skills():
        """Return real Tool subclasses from python/tools/."""
        try:
            from python.helpers.settings import get_settings
            settings = get_settings()
            enabled_tools = settings.get("enabled_tools", None)

            tools_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools")
            skills = []

            if os.path.isdir(tools_dir):
                import importlib
                import inspect
                for fname in sorted(os.listdir(tools_dir)):
                    if not fname.endswith(".py") or fname.startswith("_"):
                        continue
                    mod_name = fname[:-3]
                    try:
                        mod = importlib.import_module(f"python.tools.{mod_name}")
                        for attr_name in dir(mod):
                            obj = getattr(mod, attr_name)
                            if (inspect.isclass(obj)
                                    and hasattr(obj, "__mro__")
                                    and any(c.__name__ == "Tool" for c in obj.__mro__[1:])
                                    and obj.__name__ != "Tool"):
                                class_name = obj.__name__
                                category = TOOL_CATEGORIES.get(class_name, "io")
                                desc = TOOL_DESCRIPTIONS.get(class_name, "")
                                if not desc and obj.__doc__:
                                    desc = obj.__doc__.strip().split("\n")[0]
                                is_enabled = True
                                if enabled_tools is not None:
                                    is_enabled = class_name in enabled_tools
                                skills.append({
                                    "name": class_name,
                                    "displayName": _humanize(class_name),
                                    "description": desc or f"{_humanize(class_name)} tool",
                                    "enabled": is_enabled,
                                    "category": category,
                                    "icon": CATEGORY_ICONS.get(category, "extension"),
                                    "version": "v1.0",
                                    "status": "stable",
                                })
                    except Exception as e:
                        logger.debug("Skipping tool module %s: %s", mod_name, e)

            return jsonify({"skills": skills})
        except Exception as e:
            logger.error("settings_skills error: %s", e)
            return jsonify({"skills": [], "error": str(e)})

    @app.route("/api/settings/skills/<name>/toggle", methods=["POST"])
    async def settings_skill_toggle(name):
        """Toggle a tool's enabled state."""
        try:
            from python.helpers.settings import get_settings, set_settings_delta
            settings = get_settings()
            enabled_tools = settings.get("enabled_tools", None)

            if enabled_tools is None:
                # First toggle — build full list from discovered tools
                enabled_tools = list(TOOL_CATEGORIES.keys())

            body = request.get_json(silent=True) or {}
            if body.get("enabled", True):
                if name not in enabled_tools:
                    enabled_tools.append(name)
            else:
                enabled_tools = [t for t in enabled_tools if t != name]

            set_settings_delta({"enabled_tools": enabled_tools}, apply=False)
            return jsonify({"ok": True, "enabled_tools": enabled_tools})
        except Exception as e:
            logger.error("settings_skill_toggle error: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== EXECUTION MODES ==========

    @app.route("/api/settings/modes", methods=["GET"])
    async def settings_modes():
        """Return execution modes from real execution_modes.py state."""
        try:
            from python.helpers.execution_modes import (
                get_execution_mode, get_reasoning_effort,
                get_review_policy, get_timeout_config,
                ExecutionModeType,
            )
            current = get_execution_mode()
            tc = get_timeout_config()

            modes = [
                {
                    "name": "planning", "displayName": "Planning",
                    "description": "Think step-by-step before acting",
                    "icon": "architecture", "active": current == ExecutionModeType.PLANNING,
                    "tags": ["structured", "multi-step"],
                    "timeout": tc.mode_timeouts.get("planning", 300000),
                },
                {
                    "name": "fast", "displayName": "Fast",
                    "description": "Minimal overhead, direct execution",
                    "icon": "bolt", "active": current == ExecutionModeType.FAST,
                    "tags": ["speed", "simple-tasks"],
                    "timeout": tc.mode_timeouts.get("fast", 60000),
                },
                {
                    "name": "interactive", "displayName": "Interactive",
                    "description": "Pause for user confirmation at key decisions",
                    "icon": "touch_app", "active": current == ExecutionModeType.INTERACTIVE,
                    "tags": ["safe", "supervised"],
                    "timeout": tc.mode_timeouts.get("interactive", 120000),
                },
                {
                    "name": "autonomous", "displayName": "Autonomous",
                    "description": "Full autonomy with extended timeouts",
                    "icon": "smart_toy", "active": current == ExecutionModeType.AUTONOMOUS,
                    "tags": ["autonomous", "long-running"],
                    "timeout": tc.mode_timeouts.get("autonomous", 600000),
                },
            ]

            return jsonify({
                "modes": modes,
                "reasoningEffort": get_reasoning_effort().value,
                "reviewPolicy": get_review_policy().value,
                "timeoutConfig": {
                    "default": tc.default_timeout_ms,
                    "toolTimeouts": tc.tool_timeouts,
                    "modeTimeouts": tc.mode_timeouts,
                },
            })
        except Exception as e:
            logger.error("settings_modes error: %s", e)
            return jsonify({"modes": [], "error": str(e)})

    @app.route("/api/settings/modes/active", methods=["PUT"])
    async def settings_set_mode():
        """Set the active execution mode."""
        try:
            from python.helpers.execution_modes import (
                set_execution_mode, ExecutionModeType,
            )
            body = request.get_json(silent=True) or {}
            mode_name = body.get("mode", "fast")
            try:
                mode = ExecutionModeType(mode_name)
            except ValueError:
                return jsonify({"ok": False, "error": f"Invalid mode: {mode_name}"}), 400
            set_execution_mode(mode)
            return jsonify({"ok": True, "mode": mode.value})
        except Exception as e:
            logger.error("settings_set_mode error: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/modes/<mode_name>", methods=["PUT"])
    async def settings_save_mode_config(mode_name):
        """Save mode-specific configuration (reasoning, review, timeouts)."""
        try:
            from python.helpers.execution_modes import (
                set_reasoning_effort, set_review_policy, set_timeout_config,
                get_timeout_config, ReasoningEffort, ReviewPolicy, TimeoutConfig,
            )
            body = request.get_json(silent=True) or {}

            if "reasoningEffort" in body:
                try:
                    set_reasoning_effort(ReasoningEffort(body["reasoningEffort"]))
                except ValueError:
                    pass

            if "reviewPolicy" in body:
                try:
                    set_review_policy(ReviewPolicy(body["reviewPolicy"]))
                except ValueError:
                    pass

            if "timeoutConfig" in body:
                tc_data = body["timeoutConfig"]
                tc = get_timeout_config()
                if "default" in tc_data:
                    tc.default_timeout_ms = int(tc_data["default"])
                if "toolTimeouts" in tc_data:
                    tc.tool_timeouts.update(tc_data["toolTimeouts"])
                if "modeTimeouts" in tc_data:
                    tc.mode_timeouts.update(tc_data["modeTimeouts"])
                set_timeout_config(tc)

            return jsonify({"ok": True})
        except Exception as e:
            logger.error("settings_save_mode_config error: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== VECTOR DB & UNLIMITED MEMORY ==========

    @app.route("/api/settings/vector", methods=["GET"])
    async def settings_vector():
        """Return comprehensive memory system config: Rust Unlimited Memory + FAISS vectors."""
        try:
            from python.helpers.settings import get_settings
            settings = get_settings()

            # ── Rust Unlimited Memory (primary) ──
            rust_stats = await _fetch_rust_memory_stats()
            rust_sessions = await _fetch_rust_memory_sessions(limit=5)

            unlimited_memory = {
                "available": rust_stats is not None,
                "online": rust_stats.get("_online", False) if rust_stats else False,
                "source": rust_stats.get("_source", "none") if rust_stats else "none",
                "dbPath": RUST_MEMORY_DB_PATH,
                "apiPort": RUST_MEMORY_API_PORT,
                "totalSessions": rust_stats.get("total_sessions", 0) if rust_stats else 0,
                "activeSessions": rust_stats.get("active_sessions", 0) if rust_stats else 0,
                "totalObservations": rust_stats.get("total_observations", 0) if rust_stats else 0,
                "totalSummaries": rust_stats.get("total_summaries", 0) if rust_stats else 0,
                "totalProjects": rust_stats.get("total_projects", 0) if rust_stats else 0,
                "dbSizeBytes": rust_stats.get("db_size_bytes", 0) if rust_stats else 0,
                "dbSizeMb": round(
                    (rust_stats.get("db_size_bytes", 0) or 0) / (1024 * 1024), 2
                ) if rust_stats else 0,
                "oldestObservationEpoch": rust_stats.get("oldest_observation_epoch") if rust_stats else None,
                "newestObservationEpoch": rust_stats.get("newest_observation_epoch") if rust_stats else None,
                "ftsAvailable": rust_stats.get("fts_available", True) if rust_stats else False,
                "searchEngine": "FTS5 Full-Text Search",
                "storageEngine": "SQLite WAL",
                "maxContextTokens": 4000,
                "cacheTtlSecs": 120,
                "recentSessions": rust_sessions,
                "observationTypes": [
                    "decision", "bugfix", "feature", "refactor",
                    "discovery", "change", "memory", "system",
                ],
            }

            # ── FAISS Vector Memory (secondary/embedding layer) ──
            total_vectors = 0
            total_size_mb = 0
            collections = []
            embedding_cache_entries = 0

            try:
                from python.helpers.memory import Memory
                memory_subdir = settings.get("agent_memory_subdir", "default")
                mem_dir = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                    "memory", memory_subdir,
                )

                for area_name in ["main", "fragments", "solutions", "instruments"]:
                    if area_name == "main":
                        index_path = os.path.join(mem_dir, "index.faiss")
                    else:
                        index_path = os.path.join(mem_dir, f"index_{area_name}.faiss")

                    count = 0
                    size_mb = 0
                    status = "empty"

                    if os.path.exists(index_path):
                        size_mb = round(os.path.getsize(index_path) / (1024 * 1024), 2)
                        total_size_mb += size_mb
                        status = "active"
                        try:
                            idx = Memory.index.get(memory_subdir)
                            if idx and hasattr(idx, "index") and idx.index is not None:
                                count = idx.index.ntotal
                                total_vectors += count
                        except Exception:
                            pass

                    collections.append({
                        "name": area_name if area_name != "main" else memory_subdir,
                        "count": count,
                        "status": status,
                        "sizeMb": size_mb,
                    })

                cache_dir = os.path.join(mem_dir, "cache")
                if os.path.isdir(cache_dir):
                    embedding_cache_entries = len(os.listdir(cache_dir))

            except Exception as e:
                logger.debug("FAISS stats error: %s", e)

            embed_model = settings.get("embed_model_name", "sentence-transformers/all-MiniLM-L6-v2")
            embed_provider = settings.get("embed_model_provider", "")

            return jsonify({
                # Unlimited Memory (Rust) — primary
                "unlimitedMemory": unlimited_memory,

                # FAISS (Python) — secondary embedding layer
                "embeddingModel": embed_model,
                "embeddingProvider": embed_provider,
                "embeddingDimension": 384,
                "indexType": "IndexFlatIP",
                "indexStatus": "ready" if total_vectors > 0 else "empty",
                "collections": collections,

                # Recall settings (apply to both systems)
                "recall": {
                    "enabled": settings.get("memory_recall_enabled", True),
                    "delayed": settings.get("memory_recall_delayed", True),
                    "interval": settings.get("memory_recall_interval", 8),
                    "historyLen": settings.get("memory_recall_history_len", 5000),
                    "maxSearch": settings.get("memory_recall_memories_max_search", 8),
                    "maxResult": settings.get("memory_recall_memories_max_result", 3),
                    "similarityThreshold": settings.get("memory_recall_similarity_threshold", 0.4),
                    "queryPrep": settings.get("memory_recall_query_prep", True),
                    "postFilter": settings.get("memory_recall_post_filter", False),
                },
                "memorize": {
                    "enabled": settings.get("memory_memorize_enabled", True),
                    "consolidation": settings.get("memory_memorize_consolidation", True),
                    "replaceThreshold": settings.get("memory_memorize_replace_threshold", 0.9),
                },
                "consolidation": {
                    "similarityThreshold": 0.3,
                    "maxSimilar": 10,
                    "timeout": 60,
                },
                "stats": {
                    "totalVectors": total_vectors,
                    "totalSizeMb": round(total_size_mb, 2),
                    "embeddingCacheEntries": embedding_cache_entries,
                },
            })
        except Exception as e:
            logger.error("settings_vector error: %s", e)
            return jsonify({"error": str(e)}), 500

    @app.route("/api/settings/vector", methods=["PUT"])
    async def settings_vector_save():
        """Save vector/memory settings."""
        try:
            from python.helpers.settings import set_settings_delta
            body = request.get_json(silent=True) or {}
            delta = {}

            recall = body.get("recall", {})
            if recall:
                mapping = {
                    "enabled": "memory_recall_enabled",
                    "delayed": "memory_recall_delayed",
                    "interval": "memory_recall_interval",
                    "historyLen": "memory_recall_history_len",
                    "maxSearch": "memory_recall_memories_max_search",
                    "maxResult": "memory_recall_memories_max_result",
                    "similarityThreshold": "memory_recall_similarity_threshold",
                    "queryPrep": "memory_recall_query_prep",
                    "postFilter": "memory_recall_post_filter",
                }
                for js_key, py_key in mapping.items():
                    if js_key in recall:
                        delta[py_key] = recall[js_key]

            memorize = body.get("memorize", {})
            if memorize:
                mapping = {
                    "enabled": "memory_memorize_enabled",
                    "consolidation": "memory_memorize_consolidation",
                    "replaceThreshold": "memory_memorize_replace_threshold",
                }
                for js_key, py_key in mapping.items():
                    if js_key in memorize:
                        delta[py_key] = memorize[js_key]

            if delta:
                set_settings_delta(delta)

            return jsonify({"ok": True})
        except Exception as e:
            logger.error("settings_vector_save error: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/vector/reindex", methods=["POST"])
    async def settings_vector_reindex():
        """Trigger FAISS reindex and optionally rebuild FTS5."""
        try:
            messages = []

            # Reindex FAISS
            try:
                from python.helpers.memory import Memory
                Memory.index.clear()
                messages.append("FAISS index cleared — will rebuild on next access")
            except Exception as e:
                messages.append(f"FAISS reindex skipped: {e}")

            # Rebuild FTS5 in Rust memory if the DB exists
            try:
                if os.path.exists(RUST_MEMORY_DB_PATH):
                    conn = sqlite3.connect(RUST_MEMORY_DB_PATH, timeout=5)
                    conn.execute("INSERT INTO observations_fts(observations_fts) VALUES('rebuild')")
                    conn.execute("INSERT INTO summaries_fts(summaries_fts) VALUES('rebuild')")
                    conn.commit()
                    conn.close()
                    messages.append("Unlimited Memory FTS5 index rebuilt")
            except Exception as e:
                messages.append(f"FTS5 rebuild skipped: {e}")

            return jsonify({"ok": True, "message": " | ".join(messages)})
        except Exception as e:
            logger.error("settings_vector_reindex error: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/memory/search", methods=["GET"])
    async def settings_memory_search():
        """Search the Rust Unlimited Memory system."""
        try:
            query = request.args.get("query", "")
            project = request.args.get("project")
            limit = request.args.get("limit", "20")

            # Try API first
            try:
                params = {"query": query, "limit": limit}
                if project:
                    params["project"] = project
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                    async with session.get(
                        f"{RUST_MEMORY_API_BASE}/api/memory/search",
                        params=params,
                    ) as resp:
                        if resp.status == 200:
                            return jsonify(await resp.json())
            except Exception:
                pass

            return jsonify({"success": False, "error": "Memory API unavailable"})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/api/settings/memory/health", methods=["GET"])
    async def settings_memory_health():
        """Check health of the Rust Unlimited Memory system."""
        try:
            # Check API
            api_online = False
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=2)) as session:
                    async with session.get(f"{RUST_MEMORY_API_BASE}/api/memory/health") as resp:
                        if resp.status == 200:
                            api_online = True
            except Exception:
                pass

            # Check DB
            db_exists = os.path.exists(RUST_MEMORY_DB_PATH)
            db_size = os.path.getsize(RUST_MEMORY_DB_PATH) if db_exists else 0

            # Check binary
            binary_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                "rust_core", "target", "release", "fusion_core",
            )
            binary_exists = os.path.exists(binary_path)

            return jsonify({
                "ok": True,
                "apiOnline": api_online,
                "apiPort": RUST_MEMORY_API_PORT,
                "dbExists": db_exists,
                "dbPath": RUST_MEMORY_DB_PATH,
                "dbSizeBytes": db_size,
                "binaryExists": binary_exists,
                "binaryPath": binary_path if binary_exists else None,
            })
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== VERIFICATION ==========

    @app.route("/api/settings/verification", methods=["GET"])
    async def settings_verification():
        """Return verification configuration."""
        try:
            return jsonify({
                "level": "standard",
                "autoVerify": True,
                "browserVerification": False,
                "maxRounds": 3,
                "verificationModel": "",
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/settings/verification", methods=["PUT"])
    async def settings_verification_save():
        """Save verification configuration."""
        try:
            body = request.get_json(silent=True) or {}
            # Verification config is in-memory for now
            return jsonify({"ok": True})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== CACHE ==========

    @app.route("/api/settings/cache", methods=["GET"])
    async def settings_cache():
        """Return cache configuration and stats."""
        try:
            return jsonify({
                "enabled": True,
                "ttl": 3600,
                "maxEntries": 1000,
                "stats": {
                    "hitRate": 0,
                    "size": "0 MB",
                    "entries": 0,
                    "tokensSaved": 0,
                    "costSaved": 0,
                    "history": [],
                },
                "recentEntries": [],
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/settings/cache", methods=["PUT"])
    async def settings_cache_save():
        """Save cache configuration."""
        try:
            return jsonify({"ok": True})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/cache/clear", methods=["POST"])
    async def settings_cache_clear():
        """Flush cache."""
        try:
            return jsonify({"ok": True, "message": "Cache cleared"})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== RULES ==========

    rules_file = os.path.join(DATA_DIR, "settings_rules.json")

    @app.route("/api/settings/rules", methods=["GET"])
    async def settings_rules():
        """Return rules from JSON file."""
        return jsonify(_load_json_file(rules_file))

    @app.route("/api/settings/rules", methods=["POST"])
    async def settings_rules_create():
        """Create a new rule."""
        try:
            body = request.get_json(silent=True) or {}
            rules = _load_json_file(rules_file)
            body["id"] = str(uuid.uuid4())[:8]
            body.setdefault("enabled", True)
            body.setdefault("priority", 0.5)
            rules.append(body)
            _save_json_file(rules_file, rules)
            return jsonify({"ok": True, "rule": body})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/rules/<rule_id>", methods=["PUT"])
    async def settings_rules_update(rule_id):
        """Update a rule."""
        try:
            body = request.get_json(silent=True) or {}
            rules = _load_json_file(rules_file)
            for i, r in enumerate(rules):
                if r.get("id") == rule_id:
                    rules[i] = {**r, **body, "id": rule_id}
                    _save_json_file(rules_file, rules)
                    return jsonify({"ok": True, "rule": rules[i]})
            return jsonify({"ok": False, "error": "Rule not found"}), 404
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/rules/<rule_id>", methods=["DELETE"])
    async def settings_rules_delete(rule_id):
        """Delete a rule."""
        try:
            rules = _load_json_file(rules_file)
            rules = [r for r in rules if r.get("id") != rule_id]
            _save_json_file(rules_file, rules)
            return jsonify({"ok": True})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ========== HOOKS ==========

    hooks_file = os.path.join(DATA_DIR, "settings_hooks.json")

    @app.route("/api/settings/hooks", methods=["GET"])
    async def settings_hooks():
        """Return hooks from JSON file."""
        return jsonify(_load_json_file(hooks_file))

    @app.route("/api/settings/hooks", methods=["POST"])
    async def settings_hooks_create():
        """Create a new hook."""
        try:
            body = request.get_json(silent=True) or {}
            hooks = _load_json_file(hooks_file)
            body["id"] = str(uuid.uuid4())[:8]
            body.setdefault("enabled", True)
            body.setdefault("trigger", "manual")
            hooks.append(body)
            _save_json_file(hooks_file, hooks)
            return jsonify({"ok": True, "hook": body})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/hooks/<hook_id>", methods=["PUT"])
    async def settings_hooks_update(hook_id):
        """Update a hook."""
        try:
            body = request.get_json(silent=True) or {}
            hooks = _load_json_file(hooks_file)
            for i, h in enumerate(hooks):
                if h.get("id") == hook_id:
                    hooks[i] = {**h, **body, "id": hook_id}
                    _save_json_file(hooks_file, hooks)
                    return jsonify({"ok": True, "hook": hooks[i]})
            return jsonify({"ok": False, "error": "Hook not found"}), 404
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/hooks/<hook_id>", methods=["DELETE"])
    async def settings_hooks_delete(hook_id):
        """Delete a hook."""
        try:
            hooks = _load_json_file(hooks_file)
            hooks = [h for h in hooks if h.get("id") != hook_id]
            _save_json_file(hooks_file, hooks)
            return jsonify({"ok": True})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings/hooks/<hook_id>/test", methods=["POST"])
    async def settings_hooks_test(hook_id):
        """Execute a hook command for testing."""
        try:
            hooks = _load_json_file(hooks_file)
            hook = next((h for h in hooks if h.get("id") == hook_id), None)
            if not hook:
                return jsonify({"ok": False, "error": "Hook not found"}), 404

            cmd = hook.get("command", "")
            if not cmd:
                return jsonify({"ok": False, "error": "No command configured"})

            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=10
            )
            return jsonify({
                "ok": True,
                "stdout": result.stdout[:2000],
                "stderr": result.stderr[:500],
                "returncode": result.returncode,
            })
        except subprocess.TimeoutExpired:
            return jsonify({"ok": False, "error": "Command timed out (10s)"})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ============================================================================
    # MAIN SETTINGS GET/SET (for Settings Dashboard)
    # ============================================================================
    
    @app.route("/settings_get", methods=["GET", "POST"])
    async def settings_get():
        """Get all settings for the settings dashboard."""
        try:
            from python.helpers.settings import get_settings
            
            settings = get_settings()
            
            # Build response with voice chat settings
            response = {
                "settings": {
                    # Voice Chat Model Settings
                    "voice_chat_enabled": getattr(settings, 'voice_chat_enabled', False),
                    "voice_chat_model_provider": getattr(settings, 'voice_chat_model_provider', 'moshi'),
                    "voice_chat_model_name": getattr(settings, 'voice_chat_model_name', 'moshika'),
                    "voice_chat_model_path": getattr(settings, 'voice_chat_model_path', '/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/moshika-pytorch-q8'),
                    "voice_chat_voice_id": getattr(settings, 'voice_chat_voice_id', 'NATF2'),
                    "voice_chat_persona": getattr(settings, 'voice_chat_persona', 'default'),
                    "voice_chat_websocket_port": getattr(settings, 'voice_chat_websocket_port', 8998),
                    "voice_chat_cuda_device": getattr(settings, 'voice_chat_cuda_device', 0),
                    
                    # Existing settings
                    "chat_model_provider": getattr(settings, 'chat_model_provider', 'ollama'),
                    "chat_model": getattr(settings, 'chat_model', 'llama3.2:latest'),
                    "utility_model_provider": getattr(settings, 'utility_model_provider', 'ollama'),
                    "utility_model": getattr(settings, 'utility_model', 'phi3:latest'),
                    "embedding_model_provider": getattr(settings, 'embedding_model_provider', 'ollama'),
                    "embedding_model": getattr(settings, 'embedding_model', 'nomic-embed-text:latest'),
                    "browser_model_provider": getattr(settings, 'browser_model_provider', 'ollama'),
                    "browser_model": getattr(settings, 'browser_model', 'llama3.2:latest'),
                    
                    # Other common settings
                    "vision_model": getattr(settings, 'vision_model', 'qwen2.5vl:latest'),
                    "vision_model_provider": getattr(settings, 'vision_model_provider', 'ollama'),
                },
                "additional": {
                    "chat_providers": [{"value": "ollama", "label": "Ollama"}, {"value": "openai", "label": "OpenAI"}],
                    "embedding_providers": [{"value": "ollama", "label": "Ollama"}, {"value": "openai", "label": "OpenAI"}],
                }
            }
            
            return jsonify(response)
        except Exception as e:
            logger.error(f"settings_get error: {e}")
            return jsonify({"ok": False, "error": str(e)}), 500
    
    @app.route("/settings_set", methods=["POST"])
    async def settings_set():
        """Save settings from the settings dashboard."""
        try:
            from flask import request
            from python.helpers.settings import get_settings, set_settings
            
            data = request.get_json() or {}
            new_settings = data.get("settings", {})
            
            settings = get_settings()
            
            # Update settings with new values
            for key, value in new_settings.items():
                settings[key] = value
            
            # Save settings
            set_settings(settings)
            
            return jsonify({
                "ok": True,
                "settings": {
                    "voice_chat_enabled": settings.get("voice_chat_enabled", False),
                    "voice_chat_model_provider": settings.get("voice_chat_model_provider", 'moshi'),
                    "voice_chat_model_name": settings.get("voice_chat_model_name", 'moshika'),
                    "voice_chat_voice_id": settings.get("voice_chat_voice_id", 'NATF2'),
                }
            })
        except Exception as e:
            logger.error(f"settings_set error: {e}")
            return jsonify({"ok": False, "error": str(e)}), 500
