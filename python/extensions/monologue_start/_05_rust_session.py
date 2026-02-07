import uuid
import asyncio
from python.helpers.extension import Extension
from agent import LoopData

DATA_NAME_SESSION_ID = "_rust_session_id"


class RustSession(Extension):
    """Manages session lifecycle with the Rust unlimited memory API.

    On the first iteration of the root agent, creates a new session via
    POST /api/memory/sessions so that all observations during this
    conversation are grouped under a single session ID.

    Fire-and-forget: if the Rust API is unavailable the agent continues
    without blocking.
    """

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only the root agent creates sessions
        if self.agent.number != 0:
            return

        # Only on the first iteration
        if loop_data.iteration != 0:
            return

        # If a session was already created (e.g. re-entry), skip
        if self.agent.get_data(DATA_NAME_SESSION_ID):
            return

        # Fire-and-forget: launch session creation without blocking
        asyncio.create_task(self._create_session(loop_data))

    async def _create_session(self, loop_data: LoopData):
        try:
            from python.extensions.message_loop_prompts_after._50_recall_memories import (
                _check_rust_available,
                _RUST_API_BASE,
            )

            if not await _check_rust_available():
                return

            import aiohttp

            session_id = str(uuid.uuid4())

            # Extract user prompt text
            user_prompt = ""
            if loop_data.user_message:
                user_prompt = loop_data.user_message.output_text()[:2000]

            payload = {
                "session_id": session_id,
                "project": "fusion-swarms",
                "agent_name": getattr(self.agent.config, "name", "agent-0"),
                "agent_number": self.agent.number,
                "user_prompt": user_prompt,
            }

            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/sessions",
                    json=payload,
                ) as resp:
                    if resp.status in (200, 201):
                        self.agent.set_data(DATA_NAME_SESSION_ID, session_id)

        except Exception:
            pass  # non-critical — Rust memory is optional
