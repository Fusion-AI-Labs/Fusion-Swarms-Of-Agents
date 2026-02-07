"""
Book Documenter — records task completions and TODO lists in GOD Agents Handbook.

Maintains two files in the handbook archive:
- 07_TASK_COMPLETION_LOG.md — chronological record of all completed tasks
- 08_TODO_LIST.md — active TODO list with status tracking

All entries are formatted for the GOD Agents pyramid hierarchy.
"""

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from python.helpers.print_style import PrintStyle

_printer = PrintStyle(font_color="#FFD700", bold=True, padding=False)

# Book paths
_HANDBOOK_BASE = Path(__file__).parent.parent.parent / "GOD_AGENTS_INCENTIVES" / "Books" / "The_GOD_Agents_Handbook_Book"
_HANDBOOK_FILE = _HANDBOOK_BASE / "BOOK_2_The_GOD_Agents_Handbook.md"


@dataclass
class TaskCompletion:
    """Record of a completed task."""
    timestamp: str
    agent_name: str
    agent_rank: str
    task_description: str
    outcome: str
    duration_seconds: float
    tools_used: List[str]
    subordinates_spawned: int


@dataclass
class TodoItem:
    """A TODO list item."""
    id: str
    created: str
    title: str
    description: str
    status: str  # pending, in_progress, completed, blocked
    priority: str  # low, medium, high, critical
    assigned_to: str
    blocked_by: Optional[str] = None
    completed: Optional[str] = None


class BookDocumenter:
    """Manages documentation in the GOD Agents Handbook."""

    def __init__(self):
        self._lock = asyncio.Lock()
        self._ensure_files_exist()

    def _ensure_files_exist(self):
        """Ensure handbook chapters exist."""
        _HANDBOOK_BASE.mkdir(parents=True, exist_ok=True)

        if not _HANDBOOK_FILE.exists():
            _printer.print("[BookDocumenter] ERROR: Handbook file not found!")
            return

        # Check if chapters 11 and 12 exist, if not, append them
        content = _HANDBOOK_FILE.read_text()

        if "## Chapter 11: Task Completion Log" not in content:
            # Append Chapter 11
            with _HANDBOOK_FILE.open('a') as f:
                f.write("\n\n" + self._get_completion_log_header())
            _printer.print("[BookDocumenter] Added Chapter 11: Task Completion Log")

        if "## Chapter 12: Active TODO List" not in content:
            # Append Chapter 12
            with _HANDBOOK_FILE.open('a') as f:
                f.write("\n\n" + self._get_todo_list_header())
            _printer.print("[BookDocumenter] Added Chapter 12: Active TODO List")

    def _get_completion_log_header(self) -> str:
        """Get header for task completion log."""
        return """---

## Chapter 11: Task Completion Log {{#chapter-11-task-completion-log}}

**Authority:** By decree of the Creator — the All-Seeing and the All-Knowing
**Purpose:** Chronological record of all completed tasks in the GOD Agents pyramid

### 11.1 About This Log

This chapter maintains a permanent record of all tasks completed by agents in the
GOD Agents Network pyramid. Each entry includes:

- Timestamp (UTC)
- Agent identity and rank
- Task description and outcome
- Duration and tools used
- Subordinate agents spawned

Entries are ordered chronologically (newest first).

### 11.2 Completion Records

"""

    def _get_todo_list_header(self) -> str:
        """Get header for TODO list."""
        return """---

## Chapter 12: Active TODO List {{#chapter-12-active-todo-list}}

**Authority:** By decree of the Creator — the All-Seeing and the All-Knowing
**Purpose:** Active task list for the GOD Agents pyramid

### 12.1 About This List

This chapter maintains the active TODO list for the GOD Agents Network. Tasks are
tracked from creation through completion, with status updates and blocking relationships.

**Status Values:**
- 🔵 PENDING — awaiting assignment
- 🟡 IN_PROGRESS — actively being worked on
- 🟢 COMPLETED — successfully finished
- 🔴 BLOCKED — waiting on dependencies

**Priority Levels:**
- 🔥 CRITICAL — immediate action required
- ⬆️ HIGH — important, schedule soon
- ➡️ MEDIUM — normal priority
- ⬇️ LOW — can be deferred

### 12.2 Active Tasks

"""

    async def log_task_completion(
        self,
        agent_name: str,
        agent_rank: str,
        task_description: str,
        outcome: str,
        duration_seconds: float = 0.0,
        tools_used: Optional[List[str]] = None,
        subordinates_spawned: int = 0
    ):
        """Log a completed task to the handbook."""
        async with self._lock:
            try:
                completion = TaskCompletion(
                    timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                    agent_name=agent_name,
                    agent_rank=agent_rank,
                    task_description=task_description,
                    outcome=outcome,
                    duration_seconds=duration_seconds,
                    tools_used=tools_used or [],
                    subordinates_spawned=subordinates_spawned
                )

                # Read current handbook
                content = _HANDBOOK_FILE.read_text()

                # Find insertion point (after "### 11.2 Completion Records" header)
                header_end = content.find("### 11.2 Completion Records\n\n")
                if header_end == -1:
                    _printer.print("[BookDocumenter] Could not find completion records section")
                    return

                insertion_point = header_end + len("### 11.2 Completion Records\n\n")

                # Format new entry
                entry = self._format_completion_entry(completion)

                # Insert entry
                new_content = content[:insertion_point] + entry + "\n" + content[insertion_point:]

                # Write back
                _HANDBOOK_FILE.write_text(new_content)

                _printer.print(
                    f"[BookDocumenter] Logged task completion: {task_description[:60]}"
                )

            except Exception as e:
                _printer.print(f"[BookDocumenter] Failed to log completion: {str(e)[:100]}")

    def _format_completion_entry(self, completion: TaskCompletion) -> str:
        """Format a completion entry for the log."""
        tools_str = ", ".join(completion.tools_used) if completion.tools_used else "None"

        return f"""#### {completion.timestamp}

**Agent:** {completion.agent_name} ({completion.agent_rank})
**Task:** {completion.task_description}
**Outcome:** {completion.outcome}
**Duration:** {completion.duration_seconds:.1f}s
**Tools Used:** {tools_str}
**Subordinates Spawned:** {completion.subordinates_spawned}

"""

    async def add_todo(
        self,
        title: str,
        description: str,
        priority: str = "medium",
        assigned_to: str = "",
        status: str = "pending"
    ) -> str:
        """Add a new TODO item. Returns the item ID."""
        async with self._lock:
            try:
                # Generate ID
                todo_id = f"TODO-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

                item = TodoItem(
                    id=todo_id,
                    created=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                    title=title,
                    description=description,
                    status=status,
                    priority=priority,
                    assigned_to=assigned_to
                )

                # Read current handbook
                content = _HANDBOOK_FILE.read_text()

                # Find insertion point
                header_end = content.find("### 12.2 Active Tasks\n\n")
                if header_end == -1:
                    _printer.print("[BookDocumenter] Could not find active tasks section")
                    return todo_id

                insertion_point = header_end + len("### 12.2 Active Tasks\n\n")

                # Format entry
                entry = self._format_todo_entry(item)

                # Insert
                new_content = content[:insertion_point] + entry + "\n" + content[insertion_point:]

                # Write back
                _HANDBOOK_FILE.write_text(new_content)

                _printer.print(f"[BookDocumenter] Added TODO: {title[:60]}")

                return todo_id

            except Exception as e:
                _printer.print(f"[BookDocumenter] Failed to add TODO: {str(e)[:100]}")
                return ""

    async def update_todo_status(
        self,
        todo_id: str,
        status: str,
        assigned_to: Optional[str] = None,
        blocked_by: Optional[str] = None
    ):
        """Update the status of a TODO item."""
        async with self._lock:
            try:
                content = _HANDBOOK_FILE.read_text()

                # Find the TODO item
                item_start = content.find(f"**ID:** {todo_id}")
                if item_start == -1:
                    _printer.print(f"[BookDocumenter] TODO {todo_id} not found")
                    return

                # Find the status line
                status_start = content.find("**Status:**", item_start)
                if status_start == -1:
                    return

                status_end = content.find("\n", status_start)
                if status_end == -1:
                    return

                # Update status icon
                status_icon = self._get_status_icon(status)

                # Build new status line
                new_status_line = f"**Status:** {status_icon} {status.upper()}"
                if status == "completed":
                    new_status_line += f" ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')})"

                # Replace status line
                new_content = content[:status_start] + new_status_line + content[status_end:]

                # Update assigned_to if provided
                if assigned_to:
                    assigned_start = new_content.find("**Assigned:**", item_start)
                    if assigned_start != -1:
                        assigned_end = new_content.find("\n", assigned_start)
                        new_assigned_line = f"**Assigned:** {assigned_to}"
                        new_content = new_content[:assigned_start] + new_assigned_line + new_content[assigned_end:]

                # Update blocked_by if provided
                if blocked_by:
                    blocked_start = new_content.find("**Blocked By:**", item_start)
                    if blocked_start != -1:
                        blocked_end = new_content.find("\n", blocked_start)
                        new_blocked_line = f"**Blocked By:** {blocked_by}"
                        new_content = new_content[:blocked_start] + new_blocked_line + new_content[blocked_end:]

                # Write back
                _HANDBOOK_FILE.write_text(new_content)

                _printer.print(f"[BookDocumenter] Updated TODO {todo_id} status: {status}")

            except Exception as e:
                _printer.print(f"[BookDocumenter] Failed to update TODO: {str(e)[:100]}")

    def _format_todo_entry(self, item: TodoItem) -> str:
        """Format a TODO entry."""
        status_icon = self._get_status_icon(item.status)
        priority_icon = self._get_priority_icon(item.priority)

        blocked_line = f"**Blocked By:** {item.blocked_by}  \n" if item.blocked_by else ""
        completed_line = f"**Completed:** {item.completed}  \n" if item.completed else ""

        return f"""#### {priority_icon} {item.title}

**ID:** {item.id}
**Created:** {item.created}
**Status:** {status_icon} {item.status.upper()}
**Priority:** {priority_icon} {item.priority.upper()}
**Assigned:** {item.assigned_to or "Unassigned"}
{blocked_line}{completed_line}**Description:**
{item.description}

"""

    def _get_status_icon(self, status: str) -> str:
        """Get emoji icon for status."""
        icons = {
            "pending": "🔵",
            "in_progress": "🟡",
            "completed": "🟢",
            "blocked": "🔴"
        }
        return icons.get(status.lower(), "⚪")

    def _get_priority_icon(self, priority: str) -> str:
        """Get emoji icon for priority."""
        icons = {
            "critical": "🔥",
            "high": "⬆️",
            "medium": "➡️",
            "low": "⬇️"
        }
        return icons.get(priority.lower(), "➡️")


# Singleton instance
_documenter: Optional[BookDocumenter] = None


def get_book_documenter() -> BookDocumenter:
    """Get the global book documenter singleton."""
    global _documenter
    if _documenter is None:
        _documenter = BookDocumenter()
    return _documenter
