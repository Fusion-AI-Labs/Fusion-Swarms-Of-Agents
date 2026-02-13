"""
Parse TODO From Message — extracts TODO items from user messages.

Looks for patterns like:
- "TODO: ..."
- "Add to TODO: ..."
- "Task: ..." (at start of message)
- "Need to: ..."

Automatically adds these to the GOD Agents Handbook TODO list.
"""

import re
import asyncio
from python.helpers import settings
from python.helpers.extension import Extension
from python.helpers.book_documenter import get_book_documenter
from agent import LoopData


class ParseTodoFromMessage(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        """Check user message for TODO items and add them."""

        # Only run for agent 0 (main agent)
        if self.agent.number != 0:
            return

        set = settings.get_settings()

        # Check if feature is enabled
        if not set.get("memory_memorize_enabled", True):
            return

        # Fire and forget
        asyncio.create_task(self._parse_and_add_todos())

    async def _parse_and_add_todos(self):
        """Extract TODO items from last user message."""
        try:
            # Get last user message
            if not self.agent.history or self.agent.history.counter < 1:
                return

            # Get messages via History.output() which returns list[OutputMessage]
            # OutputMessage = {"ai": bool, "content": MessageContent}
            output_msgs = self.agent.history.output()
            if not output_msgs:
                return

            last_message = None
            for msg in reversed(output_msgs):
                if not msg.get("ai", True):  # ai=False means user message
                    last_message = msg
                    break

            if not last_message:
                return

            # Extract text content
            content = last_message.get("content", "")
            if isinstance(content, list):
                # Handle list-based content
                text_parts = [
                    item.get("text", "")
                    for item in content
                    if isinstance(item, dict) and item.get("type") == "text"
                ]
                content = " ".join(text_parts)

            if not isinstance(content, str) or not content:
                return

            # Look for TODO patterns
            todos = self._extract_todos(content)

            if not todos:
                return

            # Add to handbook
            documenter = get_book_documenter()

            for todo in todos:
                await documenter.add_todo(
                    title=todo["title"],
                    description=todo["description"],
                    priority=todo.get("priority", "medium"),
                    assigned_to="Claude (R4 Assistant Supervisor)",
                    status="pending"
                )

        except Exception as e:
            from python.helpers.print_style import PrintStyle
            PrintStyle(font_color="yellow").print(
                f"[ParseTodoFromMessage] Failed: {str(e)[:100]}"
            )

    def _extract_todos(self, text: str) -> list:
        """Extract TODO items from text using pattern matching."""
        todos = []

        # Pattern 1: "TODO: ..." or "Todo: ..."
        pattern1 = r'(?:TODO|Todo|todo):\s*(.+?)(?:\n|$)'
        matches = re.finditer(pattern1, text, re.IGNORECASE)
        for match in matches:
            task = match.group(1).strip()
            if task:
                todos.append({
                    "title": task[:100],
                    "description": task,
                    "priority": self._detect_priority(task)
                })

        # Pattern 2: "Task: ..." at start of line
        pattern2 = r'^Task:\s*(.+?)(?:\n|$)'
        matches = re.finditer(pattern2, text, re.IGNORECASE | re.MULTILINE)
        for match in matches:
            task = match.group(1).strip()
            if task and not any(t["title"] == task[:100] for t in todos):
                todos.append({
                    "title": task[:100],
                    "description": task,
                    "priority": self._detect_priority(task)
                })

        # Pattern 3: "Need to: ..."
        pattern3 = r'(?:Need to|need to|I need to):\s*(.+?)(?:\n|$)'
        matches = re.finditer(pattern3, text, re.IGNORECASE)
        for match in matches:
            task = match.group(1).strip()
            if task and not any(t["title"] == task[:100] for t in todos):
                todos.append({
                    "title": task[:100],
                    "description": task,
                    "priority": self._detect_priority(task)
                })

        # Pattern 4: Numbered list items (1. ..., 2. ..., etc.)
        # Only if message starts with a list or explicitly says "TODO list:"
        if re.search(r'(?:TODO list|Task list|To-?do:|Tasks?:)', text, re.IGNORECASE):
            pattern4 = r'^\d+\.\s*(.+?)(?:\n|$)'
            matches = re.finditer(pattern4, text, re.MULTILINE)
            for match in matches:
                task = match.group(1).strip()
                if task and not any(t["title"] == task[:100] for t in todos):
                    todos.append({
                        "title": task[:100],
                        "description": task,
                        "priority": self._detect_priority(task)
                    })

        return todos

    def _detect_priority(self, text: str) -> str:
        """Detect priority from text keywords."""
        text_lower = text.lower()

        if any(word in text_lower for word in ["urgent", "critical", "asap", "immediately", "emergency"]):
            return "critical"
        elif any(word in text_lower for word in ["important", "high priority", "soon"]):
            return "high"
        elif any(word in text_lower for word in ["low priority", "later", "eventually", "nice to have"]):
            return "low"
        else:
            return "medium"
