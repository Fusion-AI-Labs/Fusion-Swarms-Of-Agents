"""
Start Memory Daemon — launches the memory monitoring daemon on agent 0 init.

The daemon runs in background and:
- Monitors memory size every N seconds
- Auto-cleans when 2GB limit is reached
- Extracts memories periodically
- Reports errors prominently
"""

from python.helpers.extension import Extension
from python.helpers import settings
from agent import Agent


class StartMemoryDaemon(Extension):

    async def execute(self, **kwargs):
        """Start memory daemon for agent 0."""

        # Only run for agent 0 (main agent)
        if self.agent.number != 0:
            return

        set = settings.get_settings()

        # Check if memory system is enabled
        if not set.get("memory_memorize_enabled", True):
            return

        # Start the daemon
        from python.helpers.memory_daemon import start_memory_daemon
        start_memory_daemon(self.agent)
