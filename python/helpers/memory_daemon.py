"""
Memory Daemon — periodic memory monitoring and auto-update.

Runs in background as an asyncio task:
- Checks memory size every N seconds (default 30)
- Enforces 2GB limit, auto-deletes 500MB when reached
- Triggers periodic memory extraction/consolidation
- Reports errors prominently if memory subsystem fails

Started automatically on agent 0 initialization.
"""

import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

from python.helpers import settings as settings_module
from python.helpers.print_style import PrintStyle
from python.helpers.memory_manager import get_memory_manager
from agent import Agent

_printer = PrintStyle(font_color="#00CED1", bold=True, padding=False)
_error_printer = PrintStyle(font_color="#FF0000", bold=True, padding=True, background_color="#FFFF00")

_daemon_task: Optional[asyncio.Task] = None
_daemon_running: bool = False


async def memory_daemon_loop(agent: Agent):
    """Main daemon loop — runs periodically to check/update memory."""
    global _daemon_running

    _daemon_running = True
    _printer.print("[MemoryDaemon] Started")

    last_update_time = time.monotonic()
    consecutive_errors = 0
    max_consecutive_errors = 3

    while _daemon_running:
        try:
            s = settings_module.get_settings()

            # Check if memory system is enabled
            if not s.get("memory_memorize_enabled", True):
                await asyncio.sleep(10)
                continue

            # Get interval from settings
            interval = s.get("memory_auto_update_interval", 30)

            # Sleep until next check
            await asyncio.sleep(interval)

            # === MEMORY SIZE CHECK AND CLEANUP ===
            manager = get_memory_manager()

            try:
                size_info = await manager.check_memory_size()

                # Log current status
                _printer.print(
                    f"[MemoryDaemon] Memory: {size_info.total_mb:.1f}MB / "
                    f"{size_info.threshold_mb:.0f}MB "
                    f"(Rust: {size_info.rust_db_mb:.1f}MB, FAISS: {size_info.faiss_index_mb:.1f}MB)"
                )

                # Enforce size limit
                if size_info.needs_cleanup:
                    _error_printer.print(
                        f"\n{'='*80}\n"
                        f"⚠️  MEMORY SIZE LIMIT REACHED - AUTO CLEANUP STARTING\n"
                        f"{'='*80}\n"
                        f"Current: {size_info.total_mb:.1f}MB / {size_info.threshold_mb:.0f}MB\n"
                        f"Target: Delete {size_info.cleanup_target_mb:.0f}MB of oldest entries\n"
                        f"{'='*80}\n"
                    )

                    cleanup_result = await manager.cleanup_old_memories(size_info.cleanup_target_mb)

                    if cleanup_result["success"]:
                        _printer.print(
                            f"[MemoryDaemon] Cleanup OK: {cleanup_result['deleted_count']} entries, "
                            f"{cleanup_result['freed_mb']:.1f}MB freed"
                        )

                        # Log to agent if available
                        if agent and agent.context:
                            agent.context.log.log(
                                type="info",
                                heading="Memory cleanup completed",
                                content=f"Removed {cleanup_result['deleted_count']} oldest entries, "
                                        f"freed {cleanup_result['freed_mb']:.1f}MB"
                            )
                    else:
                        _error_printer.print(
                            f"\n{'='*80}\n"
                            f"⚠️  MEMORY CLEANUP FAILED\n"
                            f"{'='*80}\n"
                            f"Errors: {', '.join(cleanup_result.get('errors', []))}\n"
                            f"{'='*80}\n"
                        )

                        # Log error to agent
                        if agent and agent.context:
                            agent.context.log.log(
                                type="error",
                                heading="⚠️  MEMORY CLEANUP FAILED",
                                content=f"Errors: {', '.join(cleanup_result.get('errors', []))}"
                            )

                        consecutive_errors += 1

                # === PERIODIC MEMORY EXTRACTION (every interval) ===
                current_time = time.monotonic()
                if current_time - last_update_time >= interval:
                    await _periodic_memory_extract(agent)
                    last_update_time = current_time

                # Reset error counter on success
                consecutive_errors = 0

            except Exception as e:
                consecutive_errors += 1
                _printer.print(f"[MemoryDaemon] Error during check: {str(e)[:100]}")

                if consecutive_errors >= max_consecutive_errors:
                    _error_printer.print(
                        f"\n{'='*80}\n"
                        f"⚠️  MEMORY DAEMON CRITICAL ERROR\n"
                        f"{'='*80}\n"
                        f"{consecutive_errors} consecutive errors detected\n"
                        f"Last error: {str(e)}\n"
                        f"Daemon will continue but memory system may be unstable\n"
                        f"{'='*80}\n"
                    )

                    if agent and agent.context:
                        agent.context.log.log(
                            type="error",
                            heading="⚠️  MEMORY DAEMON CRITICAL ERROR",
                            content=f"{consecutive_errors} consecutive errors. Last: {str(e)}"
                        )

                    # Reset to avoid spam
                    consecutive_errors = 0

        except asyncio.CancelledError:
            _printer.print("[MemoryDaemon] Cancelled, shutting down")
            break
        except Exception as e:
            _printer.print(f"[MemoryDaemon] Unexpected error: {str(e)[:100]}")
            await asyncio.sleep(5)  # Back off on errors

    _daemon_running = False
    _printer.print("[MemoryDaemon] Stopped")


async def _periodic_memory_extract(agent: Agent):
    """Extract memories from current agent history."""
    try:
        from python.helpers.memory import Memory
        from python.helpers.archivist import get_archivist, MemoryArchivist
        from python.helpers.dirty_json import DirtyJson

        # Only proceed if we have history
        if not agent or not agent.history or agent.history.counter < 2:
            return

        # Extract memories using archivist
        archivist = get_archivist()
        system = agent.read_prompt("memory.memories_sum.sys.md")
        msgs_text = agent.concat_messages(agent.history)

        memories_json = await archivist.extract_memories(
            system=system,
            message=msgs_text,
            callback=None  # No streaming for daemon
        )

        if not memories_json:
            return

        # Parse memories
        memories = DirtyJson.parse_string(memories_json)
        if not isinstance(memories, list):
            if isinstance(memories, (str, dict)):
                memories = [memories]
            else:
                return

        if not memories:
            return

        # Save to Rust DB
        rust_ok = await MemoryArchivist.check_rust_available()
        if rust_ok:
            session_id = agent.get_data("_rust_session_id") or ""
            saved_count = 0
            for memory in memories:
                txt = f"{memory}"
                saved = await MemoryArchivist.save_to_rust(
                    text=txt,
                    obs_type="discovery",
                    title=txt[:80] if txt else "Periodic update",
                    session_id=session_id,
                )
                if saved:
                    saved_count += 1

            if saved_count > 0:
                _printer.print(
                    f"[MemoryDaemon] Extracted {saved_count} memories from history"
                )

    except Exception as e:
        _printer.print(f"[MemoryDaemon] Memory extract failed: {str(e)[:100]}")


def start_memory_daemon(agent: Agent):
    """Start the memory daemon for the given agent."""
    global _daemon_task, _daemon_running

    if _daemon_running:
        _printer.print("[MemoryDaemon] Already running, skipping start")
        return

    if _daemon_task and not _daemon_task.done():
        _printer.print("[MemoryDaemon] Task already exists, skipping start")
        return

    # Only run for agent 0
    if agent.number != 0:
        return

    # Start daemon task
    _daemon_task = asyncio.create_task(memory_daemon_loop(agent))
    _printer.print("[MemoryDaemon] Task created and started")


def stop_memory_daemon():
    """Stop the memory daemon."""
    global _daemon_task, _daemon_running

    _daemon_running = False

    if _daemon_task and not _daemon_task.done():
        _daemon_task.cancel()
        _printer.print("[MemoryDaemon] Stop requested")


def is_daemon_running() -> bool:
    """Check if daemon is currently running."""
    return _daemon_running
