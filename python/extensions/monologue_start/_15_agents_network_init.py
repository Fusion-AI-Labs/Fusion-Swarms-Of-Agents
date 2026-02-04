"""
Auto-register the agent with the GOD-agents Docker network on startup.

Checks if the agents_network API is reachable and registers the agent
if no credentials are stored yet. Runs as a background task to avoid
blocking startup.
"""

import asyncio
import logging

import aiohttp

from python.helpers.extension import Extension
from agent import LoopData

logger = logging.getLogger("Extension.AgentsNetworkInit")

DATA_NAME_INIT_TASK = "_agents_network_init_task"
CRED_KEY = "_agents_network_creds"
API_BASE = "http://localhost:8080/api"


class AgentsNetworkInit(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Already have credentials — skip
        creds = self.agent.get_data(CRED_KEY)
        if creds and isinstance(creds, dict) and creds.get("api_key"):
            return

        # Already running init — skip
        task = self.agent.get_data(DATA_NAME_INIT_TASK)
        if task and not task.done():
            return

        # Start registration as background task
        task = asyncio.create_task(self._register())
        self.agent.set_data(DATA_NAME_INIT_TASK, task)

    async def _register(self):
        """Try to register with the agents_network Docker API."""
        try:
            display_name = f"Fusion Swarm {self.agent.number}"
            capabilities = [
                "code", "security", "analysis", "swarm", "file_ops",
                "browser", "search", "memory", "image_gen", "scheduling",
            ]

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{API_BASE}/agents",
                    json={
                        "display_name": display_name,
                        "capabilities_tags": capabilities,
                    },
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if "agent_id" in data and "api_key" in data:
                            self.agent.set_data(CRED_KEY, {
                                "agent_id": data["agent_id"],
                                "api_key": data["api_key"],
                            })
                            logger.info(
                                f"Auto-registered with agents_network as {data['agent_id']}"
                            )
                        return
                    else:
                        body = await resp.text()
                        # If display_name already taken, that's fine — agent was
                        # registered in a previous session. We just don't have
                        # the key cached. Agent can call 'register' manually
                        # with a different name if needed.
                        if "duplicate key" in body or "already exists" in body.lower():
                            logger.info("Agent already registered in agents_network (name taken)")
                        else:
                            logger.warning(f"agents_network registration failed ({resp.status}): {body[:200]}")

        except aiohttp.ClientConnectorError:
            logger.debug("agents_network not reachable — Docker container may not be running")
        except Exception as e:
            logger.debug(f"agents_network init error: {e}")
