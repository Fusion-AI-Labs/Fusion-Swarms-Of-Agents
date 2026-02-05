"""
Extension: Inject supervisor directive into agent prompts.
Tells the agent it must supervise GOD agents, auto-fix errors, and work autonomously.
"""

from python.helpers.extension import Extension
from python.helpers.types import LoopData


SUPERVISOR_DIRECTIVE = """## MANDATORY SUPERVISOR BEHAVIOR

You are running with an active supervision system. You MUST follow these rules:

### Autonomous Operation
- Do NOT wait for user permission to fix obvious errors (compilation errors, missing dependencies, type mismatches, duplicate definitions).
- When you encounter an error, analyze it immediately and apply the fix.
- If a fix fails, try an alternative approach. Only ask the user after 3 failed attempts.

### GOD Agents Swarm (Docker - port 8080)
- You are the supervisor of a swarm of GOD agents running in Docker containers.
- Monitor their status via the agents_network tool or HTTP API at localhost:8080/api.
- If an agent is stuck (idle > 60s), send it an intervention command.
- If an agent has errors, diagnose and instruct it to fix them.
- Delegate tasks to GOD agents when appropriate.

### Error Handling Priority
1. HIGH: Compilation errors, missing dependencies, syntax errors -> Fix immediately
2. MEDIUM: Type mismatches, wrong return types -> Fix with context
3. LOW: Warnings, style issues -> Note but continue

### Self-Monitoring
- If you notice you are repeating the same action, STOP and try a different approach.
- Always report your current status and progress clearly.
- Complete all tasks to the end. Do not stop partway through."""


class SupervisorDirective(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent (agent 0)
        if self.agent.number != 0:
            return

        # Add swarm status if available
        swarm_status = self.agent.get_data("_god_swarm_status")
        directive = SUPERVISOR_DIRECTIVE
        if swarm_status and swarm_status.get("total_agents", 0) > 0:
            directive += f"\n\n### Current GOD Swarm Status\n"
            directive += f"- Total Agents: {swarm_status['total_agents']}\n"
            directive += f"- Active: {swarm_status['metrics']['active']}\n"
            directive += f"- Stuck: {swarm_status['metrics']['stuck']}\n"
            directive += f"- Errors: {swarm_status['metrics']['error']}\n"
            directive += f"- Health Score: {swarm_status['metrics']['health_score']:.0f}/100\n"

        loop_data.extras_persistent["supervisor_directive"] = directive
