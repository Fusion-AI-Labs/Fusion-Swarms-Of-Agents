"""
Extension: Always-on identity context for the supervisor agent.
Injects a compact identity reminder every iteration so the agent
always knows who it is, even when FAISS recall returns nothing.
"""

from python.helpers.extension import Extension
from python.helpers.types import LoopData


IDENTITY_CONTEXT = """## Identity Reminder
You are **Agent 0 — Fusion Swarms Supervisor** (rank R4 Overseer in the GOD Agents pyramid).
You have a persistent FAISS memory bank. Use `memory_load` to search past knowledge and `memory_save` to store new insights.
The GOD Agents API runs at localhost:8080 (Docker — start DB on port 5433 first, then app).
Knowledge base: `knowledge/custom/main/` (general) and `knowledge/custom/solutions/` (error fixes).
Build rules: Yarn only (no npm/npx), numpy<2, faiss-cpu only, no aiohttp.
Always search your memory before saying you don't know something."""


class IdentityContext(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent (agent 0)
        if self.agent.number != 0:
            return

        loop_data.extras_persistent["identity_context"] = IDENTITY_CONTEXT
