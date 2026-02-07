import asyncio
from python.helpers.extension import Extension
from agent import LoopData
from python.extensions.message_loop_prompts_after._50_recall_memories import (
    DATA_NAME_TASK as DATA_NAME_TASK_MEMORIES,
    DATA_NAME_ITER as DATA_NAME_ITER_MEMORIES,
    _RUST_AVAILABLE,
)
from python.helpers import settings

class RecallWait(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):

        set = settings.get_settings()

        task = self.agent.get_data(DATA_NAME_TASK_MEMORIES)
        iter = self.agent.get_data(DATA_NAME_ITER_MEMORIES) or 0

        if task and not task.done():
            # When Rust memory is available, search is instant (<100ms)
            # so we can wait a shorter time. FAISS fallback needs more.
            wait_timeout = 0.5 if _RUST_AVAILABLE else 2.0

            # On iteration 0, wait so the first response has knowledge
            if loop_data.iteration == 0:
                try:
                    await asyncio.wait_for(asyncio.shield(task), timeout=wait_timeout)
                except asyncio.TimeoutError:
                    pass  # Still not ready — fall through to delay message

            if not task.done():
                delay_text = self.agent.read_prompt("memory.recall_delay_msg.md")
                loop_data.extras_temporary["memory_recall_delayed"] = delay_text
                return

        if task and task.done():
            # Propagate any exception from the completed task
            try:
                await task
            except Exception:
                pass  # Don't let recall errors block the response
