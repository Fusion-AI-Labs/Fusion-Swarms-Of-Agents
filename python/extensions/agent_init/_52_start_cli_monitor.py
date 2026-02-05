"""
Extension: Start CLI Monitor daemon on agent 0 init.
Launches the background monitoring loop that watches for errors,
dispatches fixes, and maintains the Operations Book.
"""

import asyncio
from python.helpers.extension import Extension
from python.helpers.print_style import PrintStyle
from python.helpers import settings as settings_module

# Module-level flag to prevent multiple starts
_cli_monitor_started = False


class StartCLIMonitor(Extension):
    async def execute(self, **kwargs):
        global _cli_monitor_started

        # Only start for agent 0 and only once
        if self.agent.number != 0 or _cli_monitor_started:
            return

        cfg = settings_module.get_settings()
        if not cfg.get("cli_monitor_enabled", True):
            PrintStyle(font_color="gray", padding=False).print(
                "[CLI Monitor] Disabled in settings, skipping startup."
            )
            return

        _cli_monitor_started = True

        try:
            from python.cli_monitor.daemon import CLIMonitorDaemon

            daemon = CLIMonitorDaemon(self.agent)
            self.agent.set_data("_cli_monitor_daemon", daemon)
            asyncio.create_task(daemon.start())
        except Exception as e:
            PrintStyle().error(f"[CLI Monitor] Failed to start daemon: {e}")
            _cli_monitor_started = False
