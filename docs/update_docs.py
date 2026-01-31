#!/usr/bin/env python3
"""
Documentation Auto-Update Script for Fusion Swarms Of Agents

Run this script after making changes to automatically update documentation.
Can be integrated with git hooks for automatic updates on commit.

Usage:
    python docs/update_docs.py [--changes "description of changes"]
    python docs/update_docs.py --task "Task description" --status completed
    python docs/update_docs.py --todo "New todo item" --priority high
"""

import argparse
import os
import re
from datetime import datetime
from pathlib import Path

DOCS_DIR = Path(__file__).parent
ROOT_DIR = DOCS_DIR.parent
HANDOFF_FILE = DOCS_DIR / "Handoff_v1.md"
TASKS_FILE = DOCS_DIR / "tasks.md"
TODO_FILE = DOCS_DIR / "todo.md"

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_date():
    return datetime.now().strftime("%Y-%m-%d")

def update_last_updated(file_path: Path):
    """Update the 'Last Updated' line in a markdown file."""
    content = file_path.read_text()

    # Pattern to match "Last Updated: YYYY-MM-DD" or similar
    pattern = r'\*\*Last Updated:\*\* \d{4}-\d{2}-\d{2}.*'
    replacement = f'**Last Updated:** {get_date()}'

    if re.search(pattern, content):
        content = re.sub(pattern, replacement, content)
    else:
        # Add after first heading if not found
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('# '):
                lines.insert(i + 1, f'\n{replacement}\n')
                break
        content = '\n'.join(lines)

    file_path.write_text(content)
    print(f"Updated timestamp in {file_path.name}")

def add_task_entry(description: str, status: str = "COMPLETED", files: str = ""):
    """Add a completed task entry to tasks.md."""
    content = TASKS_FILE.read_text()

    # Find the current session section or create one
    date = get_date()
    session_header = f"## Session {date}"

    if session_header not in content:
        # Find where to insert (after "## Session" pattern or after first ----)
        insert_pos = content.find("## Session")
        if insert_pos == -1:
            insert_pos = content.find("---\n") + 4

        new_section = f"\n{session_header}\n\n"
        content = content[:insert_pos] + new_section + content[insert_pos:]

    # Find the session section and add the task
    session_pos = content.find(session_header)
    next_section = content.find("\n## ", session_pos + len(session_header))
    if next_section == -1:
        next_section = len(content)

    # Create task entry
    task_entry = f"\n### Task: {description}\n**Status:** {status.upper()}\n"
    if files:
        task_entry += f"**Files:** `{files}`\n"
    task_entry += f"\n- [x] {description}\n"

    # Insert before next section
    content = content[:next_section] + task_entry + content[next_section:]

    TASKS_FILE.write_text(content)
    update_last_updated(TASKS_FILE)
    print(f"Added task: {description}")

def add_todo_entry(description: str, priority: str = "MEDIUM"):
    """Add a new TODO entry to todo.md."""
    content = TODO_FILE.read_text()

    # Find the priority section
    priority_map = {
        "critical": "## CRITICAL Priority",
        "high": "## HIGH Priority",
        "medium": "## MEDIUM Priority",
        "low": "## LOW Priority"
    }

    section_header = priority_map.get(priority.lower(), "## MEDIUM Priority")

    if section_header not in content:
        # Add section if it doesn't exist
        content += f"\n\n{section_header}\n"

    # Find the section and add the todo
    section_pos = content.find(section_header)
    next_section = content.find("\n## ", section_pos + len(section_header))
    if next_section == -1:
        next_section = len(content)

    # Create todo entry
    todo_entry = f"\n### {description}\n**Priority:** {priority.upper()}\n**Status:** NOT STARTED\n\n- [ ] {description}\n"

    # Insert after section header
    insert_pos = content.find("\n", section_pos) + 1
    content = content[:insert_pos] + todo_entry + content[insert_pos:]

    TODO_FILE.write_text(content)
    update_last_updated(TODO_FILE)
    print(f"Added TODO: {description} (Priority: {priority})")

def update_handoff(changes: str):
    """Add a change note to the handoff document."""
    content = HANDOFF_FILE.read_text()

    # Update the last updated line
    update_last_updated(HANDOFF_FILE)

    # Find the "Recent Changes" section and add the note
    changes_section = "## Recent Changes"
    if changes_section in content:
        section_pos = content.find(changes_section)
        next_section = content.find("\n## ", section_pos + len(changes_section))
        if next_section == -1:
            next_section = len(content)

        # Add change note
        timestamp = get_timestamp()
        change_note = f"\n**{timestamp}:** {changes}\n"

        # Insert after section header's content begins
        insert_pos = content.find("\n\n", section_pos) + 2
        content = content[:insert_pos] + change_note + content[insert_pos:]

        HANDOFF_FILE.write_text(content)
        print(f"Added change note to handoff: {changes}")

def add_modified_file(filepath: str, change_type: str, description: str):
    """Add a file to the 'Files Modified' table in handoff."""
    content = HANDOFF_FILE.read_text()

    # Find the files modified table
    table_header = "| File | Change Type | Description |"
    if table_header in content:
        # Find the end of the table
        table_start = content.find(table_header)
        table_end = content.find("\n\n", table_start)
        if table_end == -1:
            table_end = len(content)

        # Add new row
        new_row = f"\n| `{filepath}` | {change_type} | {description} |"
        content = content[:table_end] + new_row + content[table_end:]

        HANDOFF_FILE.write_text(content)
        print(f"Added file to handoff: {filepath}")

def main():
    parser = argparse.ArgumentParser(description="Update Fusion Swarms Of Agents documentation")
    parser.add_argument("--changes", help="Description of changes for handoff")
    parser.add_argument("--task", help="Task description to add to tasks.md")
    parser.add_argument("--status", default="completed", help="Task status")
    parser.add_argument("--files", default="", help="Files modified (for task)")
    parser.add_argument("--todo", help="TODO item to add")
    parser.add_argument("--priority", default="medium", help="TODO priority")
    parser.add_argument("--file-modified", nargs=3, metavar=("PATH", "TYPE", "DESC"),
                        help="Add modified file to handoff")
    parser.add_argument("--update-timestamps", action="store_true",
                        help="Update all timestamps")

    args = parser.parse_args()

    if args.update_timestamps:
        update_last_updated(HANDOFF_FILE)
        update_last_updated(TASKS_FILE)
        update_last_updated(TODO_FILE)
        print("All timestamps updated")

    if args.changes:
        update_handoff(args.changes)

    if args.task:
        add_task_entry(args.task, args.status, args.files)

    if args.todo:
        add_todo_entry(args.todo, args.priority)

    if args.file_modified:
        add_modified_file(*args.file_modified)

    if not any([args.changes, args.task, args.todo, args.file_modified, args.update_timestamps]):
        parser.print_help()

if __name__ == "__main__":
    main()
