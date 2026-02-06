"""
Extension: Start CLI Monitor daemon on agent 0 init.
Launches the background monitoring loop that watches for errors,
dispatches fixes, and maintains the Operations Book.
"""

from python.helpers.extension import Extension
from python.helpers.print_style import PrintStyle
from python.helpers import settings as settings_module


class StartCLIMonitor(Extension):
    async def execute(self, **kwargs):
        # Only start for agent 0
        if self.agent.number != 0:
            return

        cfg = settings_module.get_settings()
        if not cfg.get("cli_monitor_enabled", True):
            PrintStyle(font_color="gray", padding=False).print(
                "[CLI Monitor] Disabled in settings, skipping startup."
            )
            return

        try:
            from python.cli_monitor.daemon import CLIMonitorDaemon

            # start_instance() is idempotent — creates once, then reuses
            daemon = CLIMonitorDaemon.start_instance(self.agent)
            self.agent.set_data("_cli_monitor_daemon", daemon)
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Failed to start daemon: {e}")
