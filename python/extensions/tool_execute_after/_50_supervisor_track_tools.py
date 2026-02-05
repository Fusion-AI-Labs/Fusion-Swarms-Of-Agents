"""
Extension: Track tool calls for stuck detection and error monitoring.
Hooks into tool_execute_after to update the self-supervisor.
"""

from python.helpers.extension import Extension


class SupervisorTrackTools(Extension):
    async def execute(self, **kwargs):
        supervisor = self.agent.get_data("_self_supervisor")
        if not supervisor:
            return

        tool_name = kwargs.get("tool_name", "")
        response = kwargs.get("response", "")

        # Update activity tracker
        supervisor.on_tool_call(tool_name, {"response_preview": str(response)[:200]})

        # Check response for errors
        resp_str = str(response)
        if any(kw in resp_str.lower() for kw in ["error", "failed", "traceback", "exception"]):
            result = supervisor.on_error(resp_str, {"tool": tool_name})
            if result and result.get("auto_fixed"):
                from python.helpers.print_style import PrintStyle
                PrintStyle(font_color="green", bold=True, padding=False).print(
                    f"[Supervisor] Auto-fixed {result.get('fix_type')} error from {tool_name}"
                )
