"""
Document Task Completion — logs completed tasks to GOD Agents Handbook.

Triggered at monologue_end (after agent completes a response turn).
Records task details, tools used, outcome, and performance metrics.
"""

import time
import asyncio
from python.helpers import settings
from python.helpers.extension import Extension
from python.helpers.book_documenter import get_book_documenter
from agent import LoopData


class DocumentTaskCompletion(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        """Document task completion in the handbook."""

        # Only run for agent 0 (main agent)
        if self.agent.number != 0:
            return

        set = settings.get_settings()

        # Check if feature is enabled
        if not set.get("memory_memorize_enabled", True):
            return

        # Fire and forget - don't block next user interaction
        asyncio.create_task(self._document_completion(loop_data))

    async def _document_completion(self, loop_data: LoopData):
        """Extract task info and write to handbook."""
        try:
            documenter = get_book_documenter()

            # Extract task information from agent state
            agent_name = self.agent.agent_name or f"Fusion Swarms Agent {self.agent.number + 1}"
            agent_rank = "R4 (Assistant Supervisor)"  # Claude's rank in the pyramid

            # Get task description from last user message
            # History.output() returns list[OutputMessage] where OutputMessage = {"ai": bool, "content": ...}
            task_description = "Routine task"
            if self.agent.history and self.agent.history.counter > 0:
                output_msgs = self.agent.history.output()
                for msg in reversed(output_msgs):
                    if not msg.get("ai", True):  # ai=False means user message
                        content = msg.get("content", "")
                        if isinstance(content, str):
                            task_description = content[:200]
                        elif isinstance(content, list):
                            text_parts = [
                                item.get("text", "")
                                for item in content
                                if isinstance(item, dict) and item.get("type") == "text"
                            ]
                            task_description = " ".join(text_parts)[:200]
                        break

            # Get outcome from last assistant message
            outcome = "Completed"
            if self.agent.history and self.agent.history.counter > 0:
                output_msgs = self.agent.history.output()
                for msg in reversed(output_msgs):
                    if msg.get("ai", False):  # ai=True means assistant message
                        content = msg.get("content", "")
                        if isinstance(content, str):
                            outcome = content[:200] if content else "Completed"
                        elif isinstance(content, list):
                            text_parts = [
                                item.get("text", "")
                                for item in content
                                if isinstance(item, dict) and item.get("type") == "text"
                            ]
                            outcome = " ".join(text_parts)[:200] if text_parts else "Completed"
                        break

            # Extract tools used from loop data
            tools_used = []
            if hasattr(loop_data, "tool_calls") and loop_data.tool_calls:
                for tool_call in loop_data.tool_calls:
                    if isinstance(tool_call, dict):
                        tool_name = tool_call.get("name") or tool_call.get("function", {}).get("name")
                        if tool_name and tool_name not in tools_used:
                            tools_used.append(tool_name)

            # Count subordinates
            subordinates = 0
            try:
                sub = self.agent.data.get("_subordinate")
                while sub:
                    subordinates += 1
                    sub = sub.data.get("_subordinate") if hasattr(sub, 'data') else None
            except Exception:
                pass

            # Calculate duration (rough estimate from message loop)
            duration = getattr(loop_data, "duration", 0.0)
            if not duration:
                duration = time.monotonic() - getattr(self.agent, "_loop_start_time", time.monotonic())

            # Log to handbook
            await documenter.log_task_completion(
                agent_name=agent_name,
                agent_rank=agent_rank,
                task_description=task_description,
                outcome=outcome,
                duration_seconds=duration,
                tools_used=tools_used,
                subordinates_spawned=subordinates
            )

        except Exception as e:
            from python.helpers.print_style import PrintStyle
            PrintStyle(font_color="yellow").print(
                f"[DocumentTaskCompletion] Failed: {str(e)[:100]}"
            )
