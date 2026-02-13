"""
Mark the response log item as finished and deactivate progress.

This fires after the monologue completes. It:
1. Sets progress_active=False (signals frontend the agent is done)
2. Sets `finished=True` in the response log kvps (signals frontend auto-TTS)
   with update_progress="none" so _update_progress_from_item doesn't
   reset progress_active back to True.

Both signals are emitted via the socket `log_update` event, enabling
the frontend to auto-play TTS when the speech toggle is on.
"""

from python.helpers.extension import Extension
from agent import LoopData


class MarkResponseFinished(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Step 1: Deactivate progress FIRST
        self.agent.context.log.set_progress("Done", active=False)

        # Step 2: Mark response as finished with update_progress="none"
        # so _update_progress_from_item doesn't reset progress_active to True.
        # The socket emit from this update carries progress_active=False + finished=True.
        # Check both persistent and temporary — _20_live_response stores in persistent
        log_item = loop_data.params_persistent.get("log_item_response") or loop_data.params_temporary.get("log_item_response")
        if log_item:
            log_item.update(finished=True, update_progress="none")
