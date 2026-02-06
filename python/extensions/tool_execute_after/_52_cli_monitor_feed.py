"""
Extension: Feed tool execution events to the CLI Monitor daemon.
Hooks into tool_execute_after to record traffic and detect errors.
"""

import time
from python.helpers.extension import Extension


class CLIMonitorFeed(Extension):
    async def execute(self, **kwargs):
        daemon = self.agent.get_data("_cli_monitor_daemon")
        if not daemon or not daemon.running:
            # Fallback to singleton
            from python.cli_monitor.daemon import CLIMonitorDaemon
            daemon = CLIMonitorDaemon.get_instance()
        if not daemon or not daemon.running:
            return

        tool_name = kwargs.get("tool_name", "")
        response = str(kwargs.get("response", ""))[:2000]

        event = {
            "type": "tool_exec",
            "tool_name": tool_name,
            "response": response,
            "data": response,
            "timestamp": time.time(),
            "direction": "out",
        }

        try:
            daemon.event_queue.put_nowait(event)
        except Exception:
            pass  # Queue full or daemon stopping, don't block the agent
