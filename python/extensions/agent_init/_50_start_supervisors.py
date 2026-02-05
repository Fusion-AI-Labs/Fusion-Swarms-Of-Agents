"""
Extension: Start GOD Agents Supervisor and Self-Supervisor on agent init.
Hooks into agent_init to launch background supervision loops.
Uses a module-level flag to ensure supervisors start only once.
"""

import asyncio
from python.helpers.extension import Extension
from python.helpers.print_style import PrintStyle

# Module-level flag to prevent multiple supervisor starts
_supervisors_started = False


class StartSupervisors(Extension):
    async def execute(self, **kwargs):
        global _supervisors_started

        # Only start supervisors once, for agent 0
        if self.agent.number != 0 or _supervisors_started:
            return

        _supervisors_started = True
        printer = PrintStyle(font_color="cyan", bold=True, padding=False)

        # --- Self-Supervisor ---
        try:
            from python.helpers.self_supervisor import SelfSupervisor

            supervisor = SelfSupervisor(self.agent)
            self.agent.set_data("_self_supervisor", supervisor)
            asyncio.create_task(supervisor.start())
            printer.print("[Supervisor] Self-Supervision system initialized")
        except Exception as e:
            PrintStyle().error(f"[Supervisor] Failed to start Self-Supervisor: {e}")

        # --- GOD Agents Swarm Supervisor ---
        try:
            from python.helpers.god_agents_supervisor import GODAgentsSwarmSupervisor

            god_supervisor = GODAgentsSwarmSupervisor(
                api_base="http://localhost:8080/api",
                api_key=None,
            )
            self.agent.set_data("_god_agents_supervisor", god_supervisor)
            asyncio.create_task(god_supervisor.start())
            printer.print("[Supervisor] GOD Agents Swarm Supervisor initialized")
        except Exception as e:
            PrintStyle().error(f"[Supervisor] Failed to start GOD Agents Supervisor: {e}")
