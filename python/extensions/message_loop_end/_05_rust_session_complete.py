import asyncio
import os

from python.helpers.extension import Extension
from agent import LoopData

# Rust unlimited memory API config — matches _50_recall_memories.py
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"

DATA_NAME_TASK = "_rust_session_complete_task"


async def _complete_rust_session(session_id: str) -> None:
    """Fire-and-forget: mark the Rust memory session as completed.

    Uses POST /api/memory/sessions/{session_id}/complete to properly
    set the session status to 'completed' in the Rust database.
    """
    try:
        import aiohttp

        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=2)
        ) as session:
            async with session.post(
                f"{_RUST_API_BASE}/api/memory/sessions/{session_id}/complete"
            ) as resp:
                _ = resp.status
    except Exception:
        pass


class RustSessionComplete(Extension):
    """Mark the Rust memory session as completed when the agent loop ends.

    Runs only for the root agent (number == 0).  If the agent stored a
    ``_rust_session_id`` during its conversation, we POST a lightweight
    "session completed" observation so the Rust memory timeline accurately
    reflects that the session is no longer active.

    The work is kicked off via ``asyncio.create_task`` and does **not** block
    the loop teardown.
    """

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only the root agent manages the session lifecycle.
        if self.agent.number != 0:
            return

        session_id = self.agent.get_data("_rust_session_id")
        if not session_id:
            return

        # Don't duplicate if we already fired the completion task.
        existing = self.agent.get_data(DATA_NAME_TASK)
        if existing and not existing.done():
            return

        # Fire-and-forget — non-blocking, 2 s timeout inside the helper.
        task = asyncio.create_task(_complete_rust_session(session_id))
        self.agent.set_data(DATA_NAME_TASK, task)
