"""
Extension Hook: Cortex Router
Hook Point: message_loop_prompts_before (order 67)

Selects model for agent call based on rank and context.
Stores selection in agent.data["cortex_selected_model"]
"""

import logging

from python.helpers.extension import Extension
from python.helpers.cortex.router import CortexRouter, RoutingContext

logger = logging.getLogger(__name__)


class Extension67CortexRouter(Extension):
    """Cortex Router extension - selects model before prompt construction."""

    def __init__(self, agent=None, **kwargs):
        super().__init__(agent=agent, **kwargs)
        self.router = CortexRouter()
        logger.info("Extension _67_cortex_router loaded")

    async def execute(self, loop_data=None, **kwargs):
        """
        Execute router selection.

        Sets agent.data with:
        - cortex_selected_model: str
        - cortex_confidence: float
        - cortex_fallback: str
        - cortex_tier: str
        """
        agent = kwargs.get("agent")
        if not agent:
            return

        # Only run for main agent (number == 0)
        if agent.number != 0:
            return

        try:
            # Extract agent rank from agent.data or default to R0
            agent_rank = agent.get_data("god_agent_rank", 0)
            pyramid_id = agent.get_data("pyramid_id")

            # Build routing context
            context = RoutingContext(
                agent_rank=agent_rank,
                pyramid_id=pyramid_id,
                task_description=None,  # Could extract from message
                cost_budget=None,  # Use rank default
                previous_failures=agent.get_data("cortex_previous_failures", []),
            )

            # Route
            selection = self.router.route(context)

            # Store in agent.data
            agent.set_data("cortex_selected_model", selection.model_name)
            agent.set_data("cortex_confidence", selection.confidence)
            agent.set_data("cortex_fallback", selection.fallback_model)
            agent.set_data("cortex_tier", selection.tier)
            agent.set_data("cortex_estimated_cost", selection.estimated_cost)

            logger.info(
                f"Router selected {selection.model_name} "
                f"(confidence={selection.confidence:.1f}%) for R{agent_rank}"
            )

        except Exception as e:
            logger.error(f"Router extension error: {e}", exc_info=True)
            # Don't block agent loop on router failure
