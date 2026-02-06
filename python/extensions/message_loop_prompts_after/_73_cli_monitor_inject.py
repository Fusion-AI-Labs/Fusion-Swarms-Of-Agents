"""
Extension: Inject CLI Monitor advice/alerts into the agent's prompt.
Reads daemon advice from agent data and adds it as temporary extras.
"""

from python.helpers.extension import Extension
from python.helpers.types import LoopData


class CLIMonitorInject(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent
        if self.agent.number != 0:
            return

        daemon = self.agent.get_data("_cli_monitor_daemon")
        if not daemon:
            from python.cli_monitor.daemon import CLIMonitorDaemon
            daemon = CLIMonitorDaemon.get_instance()
        if not daemon:
            return

        advice = self.agent.get_data("_cli_monitor_advice")
        if advice:
            loop_data.extras_temporary["cli_monitor_advice"] = (
                f"## CLI Monitor Alert\n{advice}"
            )
            self.agent.set_data("_cli_monitor_advice", None)  # Clear after injection
