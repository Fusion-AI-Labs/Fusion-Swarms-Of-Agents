"""
Extension: Inject CLI Monitor advice/alerts into the agent's prompt.
Reads daemon advice from agent data and adds it as structured directives.
Supports three directive types: structured_directive, todo_directive, todo_suggestion.
Critical/high severity uses persistent extras; medium/low uses temporary.
"""

import json

from python.helpers.extension import Extension
from python.helpers.types import LoopData


class CLIMonitorInject(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only inject for the main agent
        if self.agent.number != 0:
            return

        daemon = self.agent.get_data("_cli_monitor_daemon")
        if not daemon:
            from python.cli_monitor.daemon import CLIMonitorDaemon
            daemon = CLIMonitorDaemon.get_instance()
        if not daemon:
            return

        advice = self.agent.get_data("_cli_monitor_advice")
        if not advice:
            return

        # Clear after reading
        self.agent.set_data("_cli_monitor_advice", None)

        # Try to parse as structured JSON
        directive = None
        if isinstance(advice, str):
            try:
                directive = json.loads(advice)
            except (json.JSONDecodeError, TypeError):
                pass

        if directive and isinstance(directive, dict):
            dtype = directive.get("type", "")

            if dtype == "structured_directive":
                content = self._format_structured_directive(directive)
                severity = directive.get("severity", "medium")
                if severity in ("critical", "high"):
                    loop_data.extras_persistent["cli_monitor_directive"] = content
                else:
                    loop_data.extras_temporary["cli_monitor_directive"] = content

            elif dtype == "todo_directive":
                content = self._format_todo_directive(directive)
                loop_data.extras_temporary["cli_monitor_todo"] = content

            elif dtype == "todo_suggestion":
                content = self._format_todo_suggestion(directive)
                loop_data.extras_temporary["cli_monitor_todo"] = content

            else:
                # Unknown structured type — render as plain
                loop_data.extras_temporary["cli_monitor_advice"] = (
                    f"## CLI Monitor Alert\n{json.dumps(directive, indent=2)}"
                )
        else:
            # Plain text fallback
            loop_data.extras_temporary["cli_monitor_advice"] = (
                f"## CLI Monitor Alert\n{advice}"
            )

    def _format_structured_directive(self, d: dict) -> str:
        """Format a structured error directive as rich markdown."""
        lines = ["## CLI Monitor Directive\n"]

        severity = d.get("severity", "medium").upper()
        lines.append(f"**Severity**: {severity}\n")
        lines.append(f"**Error**: {d.get('error', 'Unknown')}\n")

        root_cause = d.get("root_cause", "")
        if root_cause:
            lines.append(f"**Root Cause**: {root_cause}\n")

        action = d.get("immediate_action", "")
        if action:
            lines.append(f"**Action Required**: {action}\n")

        fix_desc = d.get("fix_description", "")
        if fix_desc:
            lines.append(f"**Fix**: {fix_desc}\n")

        commands = d.get("commands", [])
        if commands:
            lines.append("**Commands to run**:")
            for cmd in commands[:5]:
                lines.append(f"```\n{cmd}\n```")

        code_changes = d.get("code_changes", "")
        if code_changes:
            lines.append(f"**Code changes**:\n```\n{code_changes}\n```")

        risk = d.get("risk_level", "")
        safe = d.get("safe_to_auto_apply", False)
        if risk:
            lines.append(f"\n*Risk: {risk} | Auto-apply safe: {safe}*")

        return "\n".join(lines)

    def _format_todo_directive(self, d: dict) -> str:
        """Format a TODO directive for complex tasks."""
        lines = ["## CLI Monitor — TODO Directive\n"]
        lines.append(f"**Task**: {d.get('todo', 'Unknown')}\n")
        lines.append(f"**Type**: {d.get('task_type', '?')} | **Complexity**: {d.get('complexity', '?')}\n")

        directive = d.get("directive", "")
        if directive:
            lines.append(f"**Directive**: {directive}\n")

        plan = d.get("action_plan", "")
        if plan:
            lines.append(f"**Action Plan**:\n{plan}\n")

        return "\n".join(lines)

    def _format_todo_suggestion(self, d: dict) -> str:
        """Format a TODO suggestion for simple resolved tasks."""
        lines = ["## CLI Monitor — TODO Resolved\n"]
        lines.append(f"**Task**: {d.get('todo', 'Unknown')}\n")
        lines.append(f"**Type**: {d.get('task_type', '?')}\n")

        plan = d.get("action_plan", "")
        if plan:
            lines.append(f"**What was done**: {plan}\n")

        return "\n".join(lines)
