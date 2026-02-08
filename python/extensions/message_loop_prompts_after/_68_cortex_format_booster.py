"""
Cortex Format Booster extension — injects few-shot tool-call examples into
the prompt for models that need format assistance.

Numbered _68_ to run after memory recall (_50_) and datetime (_60_) but
before agent info (_70_).

Also sets _cortex_needs_translation flag so the Response Translator
(Component 3) knows when to activate.
"""

from python.helpers.extension import Extension
from python.helpers.cortex.format_booster import build_fewshot_injection, should_translate

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from agent import LoopData


class CortexFormatBooster(Extension):
    async def execute(self, loop_data: "LoopData" = None, **kwargs):
        try:
            if loop_data is None:
                return

            iteration = loop_data.iteration
            injection = build_fewshot_injection(self.agent, iteration)

            if injection:
                loop_data.extras_temporary["cortex_format_examples"] = injection

            # Flag for the response translator
            self.agent.set_data("_cortex_needs_translation", should_translate(self.agent))

        except Exception:
            # Never break the agent loop
            pass
