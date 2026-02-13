from python.helpers.tool import Tool, Response
from python.extensions.system_prompt._10_system_prompt import (
    get_tools_prompt,
)


class Unknown(Tool):
    async def execute(self, **kwargs):
        # --- TOOL-NOT-FOUND CIRCUIT BREAKER ---
        # Track consecutive unknown tool calls. Without this counter,
        # weak models (e.g. local Ollama) retry non-existent tools forever,
        # causing 10-minute loops. After 2 strikes, force break_loop=True.
        if not hasattr(self.agent, '_unknown_tool_count'):
            self.agent._unknown_tool_count = 0
            self.agent._unknown_tool_names = set()

        self.agent._unknown_tool_count += 1
        self.agent._unknown_tool_names.add(self.name)

        tools = get_tools_prompt(self.agent)

        if self.agent._unknown_tool_count >= 2:
            failed = ", ".join(sorted(self.agent._unknown_tool_names))
            self.agent._unknown_tool_count = 0
            self.agent._unknown_tool_names = set()
            return Response(
                message=(
                    f"FATAL: You have tried {len(self.agent._unknown_tool_names) + 1} non-existent tools "
                    f"({failed}, {self.name}). STOP trying tools that don't exist. "
                    f"Use ONLY the 'response' tool to report your result to the user NOW.\n\n"
                    f"{tools}"
                ),
                break_loop=True,
            )

        return Response(
            message=self.agent.read_prompt(
                "fw.tool_not_found.md", tool_name=self.name, tools_prompt=tools
            ),
            break_loop=False,
        )
