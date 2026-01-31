"""
Spawn Subagent Tool - Allows agents to spawn specialized subagents.

This tool provides agents the ability to delegate tasks to focused
subagent types: verifier, explorer, code_reviewer, browser.
"""

from python.helpers.tool import Tool, Response
from python.subagents.base_subagent import get_subagent, list_subagents
import json


class SpawnSubagent(Tool):

    async def execute(self, **kwargs) -> Response:
        subagent_type = self.args.get("type", self.method or "")
        task = self.args.get("task", self.args.get("message", ""))

        if not subagent_type:
            # List available subagents
            available = list_subagents()
            return Response(
                message=f"Available subagents:\n{json.dumps(available, indent=2)}\n\nUsage: spawn_subagent with type='<name>' and task='<description>'",
                break_loop=False,
            )

        subagent = get_subagent(subagent_type, agent=self.agent, config=self.args)
        if not subagent:
            available = list_subagents()
            names = [s["name"] for s in available]
            return Response(
                message=f"Unknown subagent type: {subagent_type}. Available: {', '.join(names)}",
                break_loop=False,
            )

        if not task:
            return Response(
                message=f"No task provided for {subagent_type} subagent. Provide a 'task' parameter.",
                break_loop=False,
            )

        try:
            # Extract additional kwargs for the subagent
            sub_kwargs = {k: v for k, v in self.args.items() if k not in ("type", "task", "message")}
            result = await subagent.execute(task, **sub_kwargs)
            return Response(
                message=result.to_text(),
                break_loop=False,
            )
        except Exception as e:
            return Response(
                message=f"Subagent {subagent_type} failed: {e}",
                break_loop=False,
            )
