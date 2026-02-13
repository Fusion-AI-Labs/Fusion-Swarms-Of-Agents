"""
Auto-register the agent with the GOD-agents Docker network on startup.

Checks if the agents_network API is reachable and registers the agent
if no credentials are stored yet. Runs as a background task to avoid
blocking startup.
"""

import asyncio
import json
import logging
import time
import urllib.request
import urllib.error

from python.helpers.extension import Extension
from agent import LoopData

logger = logging.getLogger("Extension.AgentsNetworkInit")

DATA_NAME_INIT_TASK = "_agents_network_init_task"
CRED_KEY = "_agents_network_creds"
API_BASE = "http://localhost:8080/api"


class AgentsNetworkInit(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Already have credentials -- skip
        creds = self.agent.get_data(CRED_KEY)
        if creds and isinstance(creds, dict) and creds.get("api_key"):
            return

        # Already running init -- skip
        task = self.agent.get_data(DATA_NAME_INIT_TASK)
        if task and not task.done():
            return

        # Start registration as background task
        task = asyncio.create_task(self._register())
        self.agent.set_data(DATA_NAME_INIT_TASK, task)

    async def _register(self):
        """Try to register with the agents_network Docker API."""
        try:
            import uuid
            display_name = f"FusionSwarmAgent{self.agent.number + 1}_{uuid.uuid4().hex[:8]}"
            capabilities = [
                "code", "security", "analysis", "swarm", "file_ops",
                "browser", "search", "memory", "image_gen", "scheduling",
            ]

            payload = json.dumps({
                "display_name": display_name,
                "capabilities_tags": capabilities,
            }).encode()

            def _do_register():
                req = urllib.request.Request(
                    f"{API_BASE}/agents",
                    data=payload,
                    method='POST',
                )
                req.add_header('Content-Type', 'application/json')
                try:
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        if resp.status == 200:
                            return json.loads(resp.read().decode())
                except urllib.error.HTTPError as e:
                    body = e.read().decode()[:200]
                    if "duplicate key" in body or "already exists" in body.lower():
                        logger.info("Agent already registered in agents_network (name taken)")
                    else:
                        logger.warning(f"agents_network registration failed ({e.code}): {body}")
                except urllib.error.URLError:
                    logger.debug("agents_network not reachable -- Docker container may not be running")
                except Exception as e:
                    logger.debug(f"agents_network init error: {e}")
                return None

            data = await asyncio.to_thread(_do_register)
            if data and "agent_id" in data and "api_key" in data:
                self.agent.set_data(CRED_KEY, {
                    "agent_id": data["agent_id"],
                    "api_key": data["api_key"],
                })
                logger.info(f"Auto-registered with agents_network as {data['agent_id']}")

                # Share the API key with the GOD agents supervisor if running
                god_sup = self.agent.get_data("_god_agents_supervisor")
                if god_sup:
                    god_sup.api_key = data["api_key"]
                    logger.info("Shared API key with GOD Agents Supervisor")

        except Exception as e:
            logger.debug(f"agents_network init error: {e}")
