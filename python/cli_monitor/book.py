"""
The Book — persistent documentation system for the CLI Monitor.
Maintains a structured JSON data store and auto-generates a readable Markdown book.
"""

import json
import os
import time
import uuid
from typing import Optional

from python.helpers import files


BOOK_PATH = "docs/Book/CLI_Providers_Agentics_Book.md"
DATA_PATH = "data/cli_monitor/book.json"

# Dedup: don't re-log the same problem within this many seconds
DEDUP_COOLDOWN_SECONDS = 300  # 5 minutes

# Chapter definitions
CHAPTERS = [
    {"id": "ch1", "title": "Python Environment Errors",
     "description": "Import errors, module issues, venv problems, numpy/CUDA conflicts."},
    {"id": "ch2", "title": "Docker & Infrastructure",
     "description": "Container issues, port conflicts, database migrations, compose problems."},
    {"id": "ch3", "title": "Agent Behavior & Performance",
     "description": "Loop errors, misformat retries, stuck detection, model failures."},
    {"id": "ch4", "title": "API & Network Issues",
     "description": "Connection errors, rate limits, auth failures, timeouts."},
    {"id": "ch5", "title": "Memory & Knowledge System",
     "description": "FAISS search issues, embedding errors, knowledge import problems."},
    {"id": "ch6", "title": "UI & Frontend Issues",
     "description": "CSRF errors, rendering problems, WebSocket disconnections."},
    {"id": "ch7", "title": "Provider & Model Issues",
     "description": "Model unavailability, context limits, provider API changes."},
    {"id": "ch8", "title": "Miscellaneous",
     "description": "Uncategorized issues and general notes."},
]


def _new_id(prefix: str = "e") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Book:
    def __init__(self):
        self._data: dict | None = None

    @property
    def data(self) -> dict:
        if self._data is None:
            self._data = self._load()
        return self._data

    def _load(self) -> dict:
        """Load book data from JSON, or create default structure."""
        abs_path = files.get_abs_path(DATA_PATH)
        if os.path.exists(abs_path):
            try:
                content = files.read_file(abs_path)
                return json.loads(content)
            except (json.JSONDecodeError, Exception):
                pass
        return self._create_default()

    def _create_default(self) -> dict:
        """Create default book structure with empty chapters."""
        return {
            "chapters": [
                {
                    "id": ch["id"],
                    "title": ch["title"],
                    "description": ch["description"],
                    "entries": [],
                }
                for ch in CHAPTERS
            ],
            "todos": [],
            "metadata": {
                "created": time.time(),
                "last_updated": time.time(),
                "version": 1,
            },
        }

    def _save(self):
        """Persist data to JSON and optionally regenerate markdown."""
        self.data["metadata"]["last_updated"] = time.time()
        abs_path = files.get_abs_path(DATA_PATH)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        content = json.dumps(self.data, indent=2)
        files.write_file(abs_path, content)

    def _get_chapter(self, chapter_id: str) -> dict | None:
        for ch in self.data["chapters"]:
            if ch["id"] == chapter_id:
                return ch
        return None

    def _is_duplicate(self, description: str, chapter_id: str) -> bool:
        """Return True if an identical open problem exists within the cooldown window."""
        now = time.time()
        # Normalize: strip variable numbers for pattern matching
        # e.g. "Agent idle for 189s" -> "Agent idle for"
        # e.g. "swarm health critically low: 0.0/100" -> "swarm health critically low:"
        import re
        norm = re.sub(r'\d+\.?\d*', '', description).strip()

        chapter = self._get_chapter(chapter_id)
        if not chapter:
            return False

        for entry in chapter["entries"]:
            if entry["type"] != "problem" or entry["status"] != "open":
                continue
            entry_norm = re.sub(r'\d+\.?\d*', '', entry.get("content", "")).strip()
            if entry_norm == norm:
                age = now - entry.get("timestamp", 0)
                if age < DEDUP_COOLDOWN_SECONDS:
                    return True
        return False

    def bulk_resolve_stale(self, reason: str = "Bulk-resolved: stale monitoring noise") -> int:
        """Mark all open problems as resolved. Returns count of resolved entries."""
        count = 0
        for ch in self.data["chapters"]:
            for entry in ch["entries"]:
                if entry["type"] == "problem" and entry["status"] == "open":
                    entry["status"] = "fixed"
                    entry["fix_applied"] = reason
                    entry["agent_used"] = "cli_monitor_cleanup"
                    count += 1
        if count > 0:
            self._save()
        return count

    def add_problem(self, error_or_desc, context: str = "") -> str:
        """Add a problem entry. Returns entry ID."""
        # Accept ErrorReport objects or plain strings
        if hasattr(error_or_desc, "description"):
            description = error_or_desc.description
            chapter_id = getattr(error_or_desc, "context", {}).get("chapter", "ch8")
            severity = getattr(error_or_desc, "severity", "medium")
            raw_text = getattr(error_or_desc, "raw_text", "")
            signature = getattr(error_or_desc, "signature", "")
        else:
            description = str(error_or_desc)
            chapter_id = "ch8"
            severity = "medium"
            raw_text = context
            signature = ""

        # If it's an anomaly dict
        if isinstance(error_or_desc, dict):
            description = error_or_desc.get("message", str(error_or_desc))
            severity = error_or_desc.get("severity", "medium")
            chapter_id = "ch3"  # Agent behavior for anomalies

        # --- Dedup: skip if an identical open problem was logged recently ---
        if self._is_duplicate(description, chapter_id):
            return ""

        entry_id = _new_id("prob")
        entry = {
            "id": entry_id,
            "type": "problem",
            "content": description,
            "timestamp": time.time(),
            "status": "open",
            "severity": severity,
            "related_error": signature,
            "raw_text": raw_text[:500],
            "fix_applied": "",
            "agent_used": "",
        }

        chapter = self._get_chapter(chapter_id)
        if chapter:
            chapter["entries"].append(entry)
        else:
            # Fallback to misc
            misc = self._get_chapter("ch8")
            if misc:
                misc["entries"].append(entry)

        self._save()
        return entry_id

    def add_solution(self, problem_id: str, fix: str, agent: str | dict = "") -> str:
        """Add a solution linked to a problem. Returns solution entry ID."""
        agent_name = agent if isinstance(agent, str) else (
            f"{agent.get('provider', '?')}/{agent.get('model', '?')}" if agent else ""
        )
        solution_id = _new_id("sol")

        # Find the problem and mark it fixed
        for ch in self.data["chapters"]:
            for entry in ch["entries"]:
                if entry["id"] == problem_id:
                    entry["status"] = "fixed"
                    entry["fix_applied"] = fix[:500]
                    entry["agent_used"] = agent_name

                    # Add solution entry in the same chapter
                    sol_entry = {
                        "id": solution_id,
                        "type": "solution",
                        "content": fix,
                        "timestamp": time.time(),
                        "status": "fixed",
                        "related_error": entry.get("related_error", ""),
                        "problem_id": problem_id,
                        "agent_used": agent_name,
                    }
                    ch["entries"].append(sol_entry)
                    self._save()
                    return solution_id

        self._save()
        return solution_id

    def add_todo(self, description: str, priority: str = "medium",
                 chapter: str = "ch8"):
        """Add a TODO item."""
        todo_id = _new_id("todo")
        self.data["todos"].append({
            "id": todo_id,
            "description": description,
            "priority": priority,
            "status": "pending",
            "chapter": chapter,
            "created": time.time(),
            "resolved": None,
            "resolution": "",
        })
        self._save()
        return todo_id

    def get_pending_todos(self) -> list[dict]:
        """Get all pending TODOs, sorted by priority."""
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        pending = [t for t in self.data["todos"] if t["status"] == "pending"]
        pending.sort(key=lambda t: priority_order.get(t["priority"], 9))
        return pending

    def mark_todo_done(self, todo_id: str, resolution: str = ""):
        """Mark a TODO as done."""
        for todo in self.data["todos"]:
            if todo["id"] == todo_id:
                todo["status"] = "done"
                todo["resolved"] = time.time()
                todo["resolution"] = resolution
                self._save()
                return True
        return False

    def get_chapter(self, chapter_id: str) -> dict | None:
        return self._get_chapter(chapter_id)

    def get_all(self) -> dict:
        """Returns the full book data for the UI."""
        return self.data

    def search(self, query: str) -> list[dict]:
        """Search all entries for matching text."""
        query_lower = query.lower()
        results = []
        for ch in self.data["chapters"]:
            for entry in ch["entries"]:
                text = f"{entry.get('content', '')} {entry.get('related_error', '')} {entry.get('raw_text', '')}"
                if query_lower in text.lower():
                    results.append({**entry, "chapter_id": ch["id"], "chapter_title": ch["title"]})
        return results

    def get_stats(self) -> dict:
        """Summary stats for the dashboard."""
        total_entries = sum(len(ch["entries"]) for ch in self.data["chapters"])
        problems = sum(
            1 for ch in self.data["chapters"]
            for e in ch["entries"] if e["type"] == "problem"
        )
        solutions = sum(
            1 for ch in self.data["chapters"]
            for e in ch["entries"] if e["type"] == "solution"
        )
        open_problems = sum(
            1 for ch in self.data["chapters"]
            for e in ch["entries"] if e["type"] == "problem" and e["status"] == "open"
        )
        pending_todos = len(self.get_pending_todos())

        return {
            "total_entries": total_entries,
            "problems": problems,
            "solutions": solutions,
            "open_problems": open_problems,
            "pending_todos": pending_todos,
            "total_todos": len(self.data["todos"]),
            "chapters": len(self.data["chapters"]),
        }

    def regenerate_markdown(self):
        """Rebuild Book.md from JSON data."""
        lines = []
        lines.append("# Fusion Swarms CLI Monitor — Operations Book\n")
        lines.append(f"*Auto-generated at {time.strftime('%Y-%m-%d %H:%M:%S UTC')}*\n")

        # Table of Contents
        lines.append("## Table of Contents\n")
        for ch in self.data["chapters"]:
            entry_count = len(ch["entries"])
            lines.append(f"- [{ch['title']}](#{ch['id']}) ({entry_count} entries)")
        lines.append(f"- [Pending TODOs](#todos) ({len(self.get_pending_todos())} items)")
        lines.append("")

        # Chapters
        for ch in self.data["chapters"]:
            lines.append(f"## {ch['title']} {{#{ch['id']}}}\n")
            lines.append(f"*{ch['description']}*\n")

            problems = [e for e in ch["entries"] if e["type"] == "problem"]
            solutions = [e for e in ch["entries"] if e["type"] == "solution"]

            if not problems and not solutions:
                lines.append("*No entries yet.*\n")
                continue

            for prob in problems:
                status_icon = "X" if prob["status"] == "fixed" else "!"
                ts = time.strftime('%Y-%m-%d %H:%M', time.gmtime(prob["timestamp"]))
                lines.append(f"### [{status_icon}] {prob['content'][:100]}")
                lines.append(f"- **Status**: {prob['status']} | **Severity**: {prob.get('severity', '?')} | **Time**: {ts}")
                if prob.get("fix_applied"):
                    lines.append(f"- **Fix**: {prob['fix_applied'][:200]}")
                if prob.get("agent_used"):
                    lines.append(f"- **Agent**: {prob['agent_used']}")
                lines.append("")

        # TODOs
        lines.append("## Pending TODOs {#todos}\n")
        pending = self.get_pending_todos()
        if pending:
            for todo in pending:
                ts = time.strftime('%Y-%m-%d %H:%M', time.gmtime(todo["created"]))
                lines.append(f"- [ ] **[{todo['priority'].upper()}]** {todo['description']} *(ch: {todo['chapter']}, {ts})*")
        else:
            lines.append("*No pending TODOs.*")
        lines.append("")

        # Done TODOs
        done = [t for t in self.data["todos"] if t["status"] == "done"]
        if done:
            lines.append("## Completed TODOs\n")
            for todo in done[-20:]:  # Last 20
                lines.append(f"- [x] {todo['description']} — {todo.get('resolution', '')}")
            lines.append("")

        # Footer
        stats = self.get_stats()
        lines.append("---")
        lines.append(f"*Book stats: {stats['total_entries']} entries, "
                      f"{stats['problems']} problems, {stats['solutions']} solutions, "
                      f"{stats['open_problems']} open, {stats['pending_todos']} TODOs pending.*")

        md_content = "\n".join(lines)
        abs_path = files.get_abs_path(BOOK_PATH)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        files.write_file(abs_path, md_content)
