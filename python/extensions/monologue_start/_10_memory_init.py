from python.helpers.extension import Extension
from agent import LoopData
from python.helpers import memory, settings
import asyncio

DATA_NAME_MEMORY_INIT_TASK = "_memory_init_task"


class MemoryInit(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        set = settings.get_settings()
        if not set["memory_recall_enabled"] and not set["memory_memorize_enabled"]:
            return

        # Check if memory is already cached — if so, no init needed
        memory_subdir = memory.get_agent_memory_subdir(self.agent)
        if memory.Memory.index.get(memory_subdir) is not None:
            return

        # Check if a background init task is already running
        task = self.agent.get_data(DATA_NAME_MEMORY_INIT_TASK)
        if task and not task.done():
            return

        # Start memory init as a background task so it doesn't block startup
        task = asyncio.create_task(self._init_memory())
        self.agent.set_data(DATA_NAME_MEMORY_INIT_TASK, task)

    async def _init_memory(self):
        try:
            await memory.Memory.get(self.agent)
        except Exception:
            pass  # non-critical, memory tools will retry on demand