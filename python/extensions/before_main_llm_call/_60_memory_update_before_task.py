"""
Memory Update Before Task — triggered before calling the main LLM.

Ensures memory is current before the agent starts generating a response.
Also checks memory size limits and triggers cleanup if needed.
"""

import asyncio
from python.helpers import settings
from python.helpers.extension import Extension
from python.helpers.memory_manager import get_memory_manager
from agent import LoopData


class MemoryUpdateBeforeTask(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        """Trigger memory size check and optional update before main LLM call."""

        # Only run for agent 0 (main agent)
        if self.agent.number != 0:
            return

        set = settings.get_settings()

        # Check if feature is enabled
        if not set.get("memory_auto_update_on_task_start", True):
            return

        # Check memory size and cleanup if needed (this is critical, so we await it)
        try:
            manager = get_memory_manager()
            cleaned_up = await manager.enforce_size_limit()

            if cleaned_up:
                # If cleanup occurred, log it
                self.agent.context.log.log(
                    type="info",
                    heading="Memory cleanup completed",
                    content="Memory size limit reached. Oldest entries removed."
                )

        except Exception as e:
            # Log error prominently
            self.agent.context.log.log(
                type="error",
                heading="⚠️  MEMORY MANAGER ERROR",
                content=f"Failed to check/cleanup memory: {str(e)}"
            )
