"""
Memory Manager — size monitoring, cleanup, and health checks.

Enforces the 2GB memory limit. When threshold is reached, deletes 500MB
of oldest entries from both Rust DB and FAISS (if enabled).

Provides health status and error alerting for memory subsystems.
"""

import os
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass

from python.helpers.print_style import PrintStyle

# Rust memory API config
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"

_printer = PrintStyle(font_color="#FF4500", bold=True, padding=True)
_warn_printer = PrintStyle(font_color="#FF0000", bold=True, padding=True, background_color="#FFFF00")


@dataclass
class MemorySizeInfo:
    """Memory size breakdown."""
    rust_db_mb: float = 0.0
    faiss_index_mb: float = 0.0
    total_mb: float = 0.0
    threshold_mb: float = 2048.0
    cleanup_target_mb: float = 500.0
    at_limit: bool = False
    needs_cleanup: bool = False


@dataclass
class MemoryHealth:
    """Memory subsystem health status."""
    rust_available: bool = False
    faiss_available: bool = False
    size_info: Optional[MemorySizeInfo] = None
    errors: list = None
    last_check: str = ""

    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class MemoryManager:
    """Manages memory size limits, cleanup, and health monitoring."""

    def __init__(self):
        self._last_cleanup_time: float = 0
        self._cleanup_in_progress: bool = False

    async def check_memory_size(self) -> MemorySizeInfo:
        """Check current memory usage across all storage backends."""
        from python.helpers import settings as settings_module

        s = settings_module.get_settings()
        threshold_mb = float(s.get("memory_max_size_mb", 2048))
        cleanup_mb = float(s.get("memory_cleanup_size_mb", 500))

        info = MemorySizeInfo(
            threshold_mb=threshold_mb,
            cleanup_target_mb=cleanup_mb
        )

        # Check Rust DB size (SQLite file)
        try:
            rust_db_path = self._get_rust_db_path()
            if rust_db_path and rust_db_path.exists():
                size_bytes = rust_db_path.stat().st_size
                info.rust_db_mb = size_bytes / (1024 * 1024)
        except Exception as e:
            _printer.print(f"[MemoryManager] Failed to check Rust DB size: {e}")

        # Check FAISS index size (if enabled)
        try:
            faiss_disabled = os.environ.get("FAISS_DISABLED", "0") == "1"
            if not faiss_disabled:
                faiss_path = self._get_faiss_index_path()
                if faiss_path and faiss_path.exists():
                    size_bytes = faiss_path.stat().st_size
                    info.faiss_index_mb = size_bytes / (1024 * 1024)
        except Exception as e:
            _printer.print(f"[MemoryManager] Failed to check FAISS size: {e}")

        # Calculate totals
        info.total_mb = info.rust_db_mb + info.faiss_index_mb
        info.at_limit = info.total_mb >= threshold_mb
        info.needs_cleanup = info.total_mb >= threshold_mb

        return info

    async def cleanup_old_memories(self, target_mb: float = 500.0) -> Dict[str, Any]:
        """Delete oldest memories to free up target_mb of space.

        Returns:
            dict with keys: success, deleted_count, freed_mb, errors
        """
        if self._cleanup_in_progress:
            return {
                "success": False,
                "error": "Cleanup already in progress",
                "deleted_count": 0,
                "freed_mb": 0.0
            }

        self._cleanup_in_progress = True
        result = {
            "success": False,
            "deleted_count": 0,
            "freed_mb": 0.0,
            "errors": []
        }

        try:
            # Cleanup Rust DB
            rust_result = await self._cleanup_rust_db(target_mb)
            result["deleted_count"] += rust_result.get("deleted_count", 0)
            result["freed_mb"] += rust_result.get("freed_mb", 0.0)
            if rust_result.get("errors"):
                result["errors"].extend(rust_result["errors"])

            # Cleanup FAISS (if enabled)
            faiss_disabled = os.environ.get("FAISS_DISABLED", "0") == "1"
            if not faiss_disabled:
                faiss_result = await self._cleanup_faiss_index(target_mb)
                result["deleted_count"] += faiss_result.get("deleted_count", 0)
                result["freed_mb"] += faiss_result.get("freed_mb", 0.0)
                if faiss_result.get("errors"):
                    result["errors"].extend(faiss_result["errors"])

            result["success"] = result["deleted_count"] > 0 or result["freed_mb"] > 0
            self._last_cleanup_time = asyncio.get_event_loop().time()

            _printer.print(
                f"[MemoryManager] Cleanup completed: {result['deleted_count']} entries, "
                f"{result['freed_mb']:.1f}MB freed"
            )

        except Exception as e:
            result["errors"].append(f"Cleanup failed: {str(e)}")
            _printer.print(f"[MemoryManager] Cleanup error: {e}")

        finally:
            self._cleanup_in_progress = False

        return result

    async def _cleanup_rust_db(self, target_mb: float) -> Dict[str, Any]:
        """Delete oldest entries from Rust DB to free target_mb."""
        result = {"deleted_count": 0, "freed_mb": 0.0, "errors": []}

        try:
            import aiohttp

            # Calculate how many entries to delete (rough estimate)
            # Assume average entry size ~5KB
            avg_entry_kb = 5
            entries_to_delete = int((target_mb * 1024) / avg_entry_kb)

            payload = {
                "limit": entries_to_delete,
                "order": "oldest"  # Delete oldest first
            }

            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/cleanup",
                    json=payload
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        result["deleted_count"] = data.get("deleted_count", 0)
                        result["freed_mb"] = data.get("freed_mb", 0.0)
                    else:
                        result["errors"].append(f"Rust cleanup API returned {resp.status}")

        except Exception as e:
            result["errors"].append(f"Rust DB cleanup failed: {str(e)}")

        return result

    async def _cleanup_faiss_index(self, target_mb: float) -> Dict[str, Any]:
        """Delete oldest entries from FAISS index to free target_mb."""
        result = {"deleted_count": 0, "freed_mb": 0.0, "errors": []}

        try:
            from python.helpers.memory import Memory
            from agent import Agent, AgentContext

            # Get first available agent context
            contexts = AgentContext.all()
            if not contexts:
                result["errors"].append("No agent context available for FAISS cleanup")
                return result

            agent = contexts[0].root_agent
            if not agent:
                result["errors"].append("No root agent available for FAISS cleanup")
                return result

            db = await Memory.get(agent)

            # Get oldest documents
            # Estimate: target_mb * 1024KB / 5KB per entry
            entries_to_delete = int((target_mb * 1024) / 5)

            # Query all documents, sorted by timestamp
            docs = await db.search_similarity_threshold(
                query="",  # Empty query to get all
                limit=entries_to_delete,
                threshold=0.0,  # Get everything
            )

            if docs:
                # Sort by timestamp (oldest first)
                docs_sorted = sorted(
                    docs,
                    key=lambda d: d.metadata.get('timestamp', '0000-00-00 00:00:00')
                )

                # Get IDs to delete
                ids_to_delete = [
                    doc.metadata.get('id')
                    for doc in docs_sorted[:entries_to_delete]
                    if doc.metadata.get('id')
                ]

                if ids_to_delete:
                    await db.delete_documents_by_ids(ids_to_delete)
                    result["deleted_count"] = len(ids_to_delete)
                    # Rough estimate of freed space
                    result["freed_mb"] = len(ids_to_delete) * 0.005  # 5KB per entry

        except Exception as e:
            result["errors"].append(f"FAISS cleanup failed: {str(e)}")

        return result

    async def get_memory_health(self) -> MemoryHealth:
        """Get comprehensive memory subsystem health status."""
        health = MemoryHealth(
            last_check=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        )

        # Check Rust availability
        try:
            from python.helpers.archivist import MemoryArchivist
            health.rust_available = await MemoryArchivist.check_rust_available()
        except Exception as e:
            health.errors.append(f"Rust health check failed: {str(e)}")

        # Check FAISS availability
        try:
            faiss_disabled = os.environ.get("FAISS_DISABLED", "0") == "1"
            if not faiss_disabled:
                from python.helpers.memory import Memory
                from agent import AgentContext
                contexts = AgentContext.all()
                if contexts and contexts[0].root_agent:
                    db = await Memory.get(contexts[0].root_agent)
                    health.faiss_available = db is not None
            else:
                health.faiss_available = False  # Intentionally disabled
        except Exception as e:
            health.errors.append(f"FAISS health check failed: {str(e)}")

        # Get size info
        try:
            health.size_info = await self.check_memory_size()
        except Exception as e:
            health.errors.append(f"Size check failed: {str(e)}")

        return health

    async def enforce_size_limit(self) -> bool:
        """Check size and cleanup if needed. Returns True if cleanup occurred."""
        size_info = await self.check_memory_size()

        if size_info.needs_cleanup:
            _warn_printer.print(
                f"\n{'='*80}\n"
                f"⚠️  MEMORY SIZE LIMIT REACHED\n"
                f"{'='*80}\n"
                f"Current: {size_info.total_mb:.1f}MB / {size_info.threshold_mb:.0f}MB\n"
                f"Rust DB: {size_info.rust_db_mb:.1f}MB\n"
                f"FAISS: {size_info.faiss_index_mb:.1f}MB\n"
                f"Starting cleanup: {size_info.cleanup_target_mb:.0f}MB\n"
                f"{'='*80}\n"
            )

            result = await self.cleanup_old_memories(size_info.cleanup_target_mb)

            if result["success"]:
                _printer.print(
                    f"[MemoryManager] Cleanup successful: "
                    f"{result['deleted_count']} entries, {result['freed_mb']:.1f}MB freed"
                )
            else:
                _warn_printer.print(
                    f"\n{'='*80}\n"
                    f"⚠️  MEMORY CLEANUP FAILED\n"
                    f"{'='*80}\n"
                    f"Errors: {', '.join(result['errors'])}\n"
                    f"{'='*80}\n"
                )

            return True

        return False

    def _get_rust_db_path(self) -> Optional[Path]:
        """Get path to Rust SQLite DB."""
        try:
            # Default path: data/memory/fusion_memory.db
            base = Path(__file__).parent.parent.parent / "data" / "memory"
            db_path = base / "fusion_memory.db"
            return db_path if db_path.exists() else None
        except Exception:
            return None

    def _get_faiss_index_path(self) -> Optional[Path]:
        """Get path to FAISS index file."""
        try:
            # Default path: memory/default/index.faiss
            base = Path(__file__).parent.parent.parent / "memory" / "default"
            index_path = base / "index.faiss"
            return index_path if index_path.exists() else None
        except Exception:
            return None


# Singleton instance
_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get the global memory manager singleton."""
    global _manager
    if _manager is None:
        _manager = MemoryManager()
    return _manager
