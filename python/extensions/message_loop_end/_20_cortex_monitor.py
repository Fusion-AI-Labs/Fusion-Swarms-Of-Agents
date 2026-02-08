"""
Cortex Monitor extension — records tool-call outcomes after each iteration.

Reads the _cortex_last_outcome flag set by process_tools() in agent.py
and feeds it to the CortexMonitor singleton, which in turn updates the
persistent ModelCapabilityRegistry.

Numbered _20_ to run early in message_loop_end, after history organization.
"""

from python.helpers.extension import Extension
from python.helpers.cortex.monitor import get_monitor

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from agent import LoopData


class CortexMonitorExtension(Extension):
    async def execute(self, loop_data: "LoopData" = None, **kwargs):
        try:
            outcome = self.agent.get_data("_cortex_last_outcome")
            if not outcome:
                return

            model_name = self.agent.config.chat_model.name
            monitor = get_monitor()
            monitor.record(model_name, outcome, self.agent)

            # Clear the flag for the next iteration
            self.agent.set_data("_cortex_last_outcome", None)

        except Exception:
            # Never break the agent loop
            pass
