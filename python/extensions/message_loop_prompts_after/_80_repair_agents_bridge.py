"""
Extension: GOD Agents Repair Bridge — Activates Docker agents for repair assistance
ONLY when the self-repair engine detects errors needing escalation.

Unlike the old supervisor directive (which forced GOD Agents behavior on every message),
this extension is CONDITIONAL. It only injects GOD Agents instructions when:
1. The self-repair engine is in repair/escalation mode, OR
2. The user explicitly mentions GOD agents, Docker agents, or swarm repair

This ensures GOD Agents participate in repairs and learning WITHOUT taking over
the agent's primary job of answering the user.
"""

import os
import asyncio
import urllib.request
import urllib.error
from python.helpers.extension import Extension
from agent import LoopData


# GOD Agents API
GOD_AGENTS_API = os.environ.get("GOD_AGENTS_API", "http://localhost:8080/api")

# Keywords that indicate user wants GOD Agents involvement
GOD_AGENT_KEYWORDS = [
    "god agent", "docker agent", "swarm repair", "agents network",
    "repair agent", "docker worker", "pyramid", "god_agent",
]


REPAIR_BRIDGE_DIRECTIVE = """## GOD Agents Repair Network (ACTIVATED)

Docker-based repair agents are available at localhost:8080. Use them for:

1. **Error Diagnosis**: Create a task for a GOD agent to analyze the error
   - agents_network create_task with tag="repair" and description of the error
2. **Fix Verification**: After you fix something, assign a verification task
   - agents_network create_task with tag="verify"
3. **Pattern Learning**: GOD agents track solutions in the pyramid knowledge base
   - Solutions discovered by GOD agents are shared across the network

### Quick Repair Workflow
```
Step 1: agents_network create_task {"title": "Fix: <error>", "tag": "repair", "description": "<error details>"}
Step 2: agents_network list_tasks {"status": "completed", "tag": "repair"} (check for solutions)
Step 3: Apply fix → agents_network create_task {"title": "Verify: <fix>", "tag": "verify"}
```

### Available if GOD Agents are running. If not, use subordinates (call_subordinate) instead.
"""


class RepairAgentsBridge(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent (agent 0)
        if self.agent.number != 0:
            return

        should_activate = False

        # Condition 1: Self-repair engine is in repair/escalation mode
        try:
            from python.extensions.message_loop_start._20_self_repair_engine import is_repair_mode
            if is_repair_mode(self.agent):
                should_activate = True
        except Exception:
            pass

        # Condition 2: User explicitly mentions GOD agents/repair
        if not should_activate and loop_data.user_message:
            user_text = loop_data.user_message.output_text().lower()
            if any(kw in user_text for kw in GOD_AGENT_KEYWORDS):
                should_activate = True

        if not should_activate:
            return

        # Check if GOD Agents API is actually reachable before injecting
        god_agents_alive = await self._check_god_agents()
        if not god_agents_alive:
            # GOD Agents not running — don't inject, let subordinates handle it
            return

        # Inject repair bridge directive
        loop_data.extras_persistent["_repair_agents"] = REPAIR_BRIDGE_DIRECTIVE

        # Optionally add current swarm status
        status = await self._get_swarm_status()
        if status:
            loop_data.extras_persistent["_repair_agents"] += (
                f"\n### Current GOD Agents Status\n"
                f"- Agents: {status.get('total', 'unknown')}\n"
                f"- Active tasks: {status.get('active_tasks', 'unknown')}\n"
            )

    async def _check_god_agents(self) -> bool:
        """Quick health check for GOD Agents API."""
        try:
            req = urllib.request.Request(
                f"{GOD_AGENTS_API}/agents",
                method="GET",
            )
            # Run in thread to avoid blocking event loop
            def _do_check():
                try:
                    urllib.request.urlopen(req, timeout=1.5)
                    return True
                except Exception:
                    return False
            return await asyncio.to_thread(_do_check)
        except Exception:
            return False

    async def _get_swarm_status(self) -> dict:
        """Get summary status from GOD Agents API."""
        try:
            def _fetch():
                req = urllib.request.Request(
                    f"{GOD_AGENTS_API}/agents",
                    method="GET",
                )
                resp = urllib.request.urlopen(req, timeout=2)
                import json
                data = json.loads(resp.read())
                agents = data if isinstance(data, list) else data.get("agents", [])
                return {
                    "total": len(agents),
                    "active_tasks": sum(
                        1 for a in agents
                        if isinstance(a, dict) and a.get("status") == "active"
                    ),
                }
            return await asyncio.to_thread(_fetch)
        except Exception:
            return {}
