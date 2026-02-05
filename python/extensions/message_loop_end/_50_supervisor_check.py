"""
Extension: Supervisor check at end of each message loop iteration.
Updates activity and checks GOD agents swarm health.
"""

from python.helpers.extension import Extension
from python.helpers.print_style import PrintStyle


class SupervisorCheck(Extension):
    async def execute(self, **kwargs):
        # Update self-supervisor activity
        self_sup = self.agent.get_data("_self_supervisor")
        if self_sup:
            self_sup.on_response("")

        # Check GOD agents swarm status periodically
        god_sup = self.agent.get_data("_god_agents_supervisor")
        if god_sup and god_sup.enabled:
            status = god_sup.get_status()
            # Store latest swarm status on agent data for other extensions to use
            self.agent.set_data("_god_swarm_status", status)

            # If swarm health is critical, inject intervention
            if status["metrics"]["health_score"] < 30 and status["total_agents"] > 0:
                PrintStyle(font_color="red", bold=True, padding=False).print(
                    f"[Supervisor] CRITICAL: GOD swarm health at {status['metrics']['health_score']:.0f}%"
                )
