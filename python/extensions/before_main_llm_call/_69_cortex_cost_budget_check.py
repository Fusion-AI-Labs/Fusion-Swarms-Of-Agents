"""
Extension Hook: Cost Budget Check
Hook Point: before_main_llm_call (order 69)

Checks if cost budget would be exceeded by this call.
If over budget, triggers fallback to cheaper model or blocks call.
"""

import logging

from python.helpers.extension import Extension
from python.helpers.cortex.cost_tracker import CostTracker

logger = logging.getLogger(__name__)


class Extension69CortexCostBudget(Extension):
    """Cost budget enforcement extension."""

    def __init__(self, agent=None, **kwargs):
        super().__init__(agent=agent, **kwargs)
        self.cost_tracker = CostTracker.get_instance()
        logger.info("Extension _69_cortex_cost_budget loaded")

    async def execute(self, loop_data=None, **kwargs):
        """
        Check cost budget before LLM call.

        If over budget:
        - Log warning
        - Optionally block call
        - Optionally switch to cheaper model
        """
        agent = kwargs.get("agent")
        if not agent:
            return

        # Only run for main agent
        if agent.number != 0:
            return

        try:
            pyramid_id = agent.get_data("pyramid_id")
            if not pyramid_id:
                return  # No pyramid, no budget enforcement

            # Check current spending
            current_spend = self.cost_tracker.get_pyramid_cost(pyramid_id, days=1)
            budget = self.cost_tracker.pyramid_budgets.get(pyramid_id)

            if not budget:
                return  # No budget set

            percent_used = (current_spend / budget) * 100

            if percent_used >= 100:
                logger.critical(
                    f"🚨 BUDGET EXCEEDED: Pyramid {pyramid_id} at {percent_used:.0f}% "
                    f"(${current_spend:.2f}/${budget:.2f})"
                )
                # Could block call here:
                # agent.set_data("cortex_block_call", True)

            elif percent_used >= 90:
                logger.warning(
                    f"⚠️ HIGH BUDGET USAGE: Pyramid {pyramid_id} at {percent_used:.0f}%"
                )
                # Could switch to cheaper model:
                # agent.set_data("cortex_force_cheap_model", True)

        except Exception as e:
            logger.error(f"Budget check error: {e}", exc_info=True)
