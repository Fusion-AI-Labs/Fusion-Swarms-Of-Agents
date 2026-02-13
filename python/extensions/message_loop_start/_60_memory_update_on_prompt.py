"""
Memory Update On Prompt — triggered when user sends a message.

Saves current conversation state to memory BEFORE processing the new prompt.
This ensures the agent has up-to-date context from previous interactions.
"""

import asyncio
from python.helpers import settings
from python.helpers.extension import Extension
from python.helpers.memory_manager import get_memory_manager
from agent import LoopData


class MemoryUpdateOnPrompt(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        """Trigger memory update when user sends a prompt."""

        # Only run for agent 0 (main agent)
        if self.agent.number != 0:
            return

        set = settings.get_settings()

        # Check if feature is enabled
        if not set.get("memory_auto_update_on_prompt", True):
            return

        # Check if memory system is enabled
        if not set.get("memory_memorize_enabled", True):
            return

        # Check memory size and cleanup if needed (non-blocking)
        asyncio.create_task(self._check_and_cleanup())

        # Trigger memory extraction (fire and forget, don't block message processing)
        asyncio.create_task(self._extract_and_save())

    async def _check_and_cleanup(self):
        """Check memory size and cleanup if needed."""
        try:
            manager = get_memory_manager()
            await manager.enforce_size_limit()
        except Exception as e:
            # Silently fail, don't block message processing
            from python.helpers.print_style import PrintStyle
            PrintStyle(font_color="red").print(
                f"[MemoryUpdateOnPrompt] Size check failed: {str(e)[:100]}"
            )

    async def _extract_and_save(self):
        """Extract memories from current history and save."""
        try:
            from python.helpers.memory import Memory
            from python.helpers.archivist import get_archivist, MemoryArchivist

            # Only proceed if we have history (use .counter, History has no len())
            if not self.agent.history or self.agent.history.counter < 2:
                return

            # Extract memories using archivist
            archivist = get_archivist()
            system = self.agent.read_prompt("memory.memories_sum.sys.md")
            msgs_text = self.agent.concat_messages(self.agent.history)

            memories_json = await archivist.extract_memories(
                system=system,
                message=msgs_text,
                callback=None  # No streaming for background update
            )

            if not memories_json:
                return

            # Parse and save to Rust DB
            from python.helpers.dirty_json import DirtyJson
            memories = DirtyJson.parse_string(memories_json)

            if not isinstance(memories, list):
                if isinstance(memories, (str, dict)):
                    memories = [memories]
                else:
                    return

            if not memories:
                return

            # Save to Rust DB (guaranteed persistence)
            rust_ok = await MemoryArchivist.check_rust_available()
            if rust_ok:
                session_id = self.agent.get_data("_rust_session_id") or ""
                for memory in memories:
                    txt = f"{memory}"
                    await MemoryArchivist.save_to_rust(
                        text=txt,
                        obs_type="discovery",
                        title=txt[:80] if txt else "Auto-update",
                        session_id=session_id,
                    )

        except Exception as e:
            # Silently fail, don't block message processing
            from python.helpers.print_style import PrintStyle
            PrintStyle(font_color="yellow").print(
                f"[MemoryUpdateOnPrompt] Extract failed: {str(e)[:100]}"
            )
