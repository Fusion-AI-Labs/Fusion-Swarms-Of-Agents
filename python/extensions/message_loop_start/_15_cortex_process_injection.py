"""
Cortex Injection Processor — checks for externally queued tool calls at the
start of each message loop iteration.

If a queued injection exists, it is stored on the agent's data so that
process_tools() can pick it up instead of parsing the LLM response.

Numbered _15_ to run early in message_loop_start, right after iteration_no.
"""

import logging
from python.helpers.extension import Extension

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from agent import LoopData

logger = logging.getLogger("ModelCortex")


class CortexProcessInjection(Extension):
    async def execute(self, loop_data: "LoopData" = None, **kwargs):
        try:
            # Only process for the root agent (agent 0)
            if self.agent.number != 0:
                return

            # Import the module-level queue directly (no Flask context needed)
            from python.api.cortex_inject_v1 import cortex_injection_queue

            if not cortex_injection_queue:
                return

            # Try both context-specific and default queues
            context_id = self.agent.context.id if self.agent.context else "_default"
            injections = cortex_injection_queue.get(context_id) or cortex_injection_queue.get("_default")
            if not injections:
                return

            # Pop the first queued injection
            injection = injections.pop(0)
            self.agent.set_data("_cortex_injected_tool", injection)

            logger.info(
                f"Cortex injection consumed: {injection.get('tool_name')} "
                f"for agent {self.agent.agent_name}"
            )

        except Exception:
            # Never break the agent loop
            pass
