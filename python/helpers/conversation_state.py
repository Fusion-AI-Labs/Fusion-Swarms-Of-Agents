"""
Conversation State Engine — CONV-001 through CONV-006.

Thread-based conversation management with CRUD operations,
item management, context compaction, branching, response linking,
and export/import.
"""

import copy
import hashlib
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionConversation")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ConversationItem:
    """A single item (message) in a conversation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    role: str = "user"           # user, assistant, system, tool
    content: str = ""
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    previous_item_id: Optional[str] = None   # CONV-005: response linking


@dataclass
class ConversationThread:
    """A conversation thread containing ordered items."""
    id: str = field(default_factory=lambda: f"thread_{uuid.uuid4().hex[:10]}")
    title: str = ""
    items: List[ConversationItem] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    parent_thread_id: Optional[str] = None   # CONV-004: branching
    branch_point_item_id: Optional[str] = None
    compacted: bool = False
    compaction_summary: Optional[str] = None


# ---------------------------------------------------------------------------
# CONV-001: Conversation CRUD
# ---------------------------------------------------------------------------

class ConversationStore:
    """
    In-memory conversation state engine with full CRUD,
    item management, compaction, branching, and export.
    """

    def __init__(self, storage_dir: Optional[str] = None):
        self._threads: Dict[str, ConversationThread] = {}
        self._storage_dir = storage_dir

    # --- CONV-001: CRUD ---

    def create(self, title: str = "", metadata: Optional[Dict] = None) -> ConversationThread:
        """Create a new conversation thread."""
        thread = ConversationThread(
            title=title or f"Conversation {len(self._threads) + 1}",
            metadata=metadata or {},
        )
        self._threads[thread.id] = thread
        return thread

    def get(self, thread_id: str) -> Optional[ConversationThread]:
        """Retrieve a conversation thread."""
        return self._threads.get(thread_id)

    def update(self, thread_id: str, title: Optional[str] = None,
               metadata: Optional[Dict] = None) -> Optional[ConversationThread]:
        """Update thread metadata."""
        thread = self._threads.get(thread_id)
        if not thread:
            return None
        if title is not None:
            thread.title = title
        if metadata is not None:
            thread.metadata.update(metadata)
        thread.updated_at = datetime.now(timezone.utc).isoformat()
        return thread

    def delete(self, thread_id: str) -> bool:
        """Delete a conversation thread."""
        if thread_id in self._threads:
            del self._threads[thread_id]
            return True
        return False

    def list_threads(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List all conversation threads."""
        threads = sorted(self._threads.values(), key=lambda t: t.updated_at, reverse=True)
        return [
            {
                "id": t.id, "title": t.title,
                "item_count": len(t.items),
                "created_at": t.created_at,
                "updated_at": t.updated_at,
                "parent_thread_id": t.parent_thread_id,
            }
            for t in threads[offset:offset + limit]
        ]

    # --- CONV-002: Item Management ---

    def add_item(self, thread_id: str, role: str, content: str,
                 previous_item_id: Optional[str] = None,
                 metadata: Optional[Dict] = None) -> Optional[ConversationItem]:
        """Add an item to a conversation thread."""
        thread = self._threads.get(thread_id)
        if not thread:
            return None

        # CONV-005: Response linking
        if previous_item_id is None and thread.items:
            previous_item_id = thread.items[-1].id

        item = ConversationItem(
            role=role,
            content=content,
            previous_item_id=previous_item_id,
            metadata=metadata or {},
        )
        thread.items.append(item)
        thread.updated_at = datetime.now(timezone.utc).isoformat()
        return item

    def remove_item(self, thread_id: str, item_id: str) -> bool:
        """Remove an item from a conversation thread."""
        thread = self._threads.get(thread_id)
        if not thread:
            return False
        before = len(thread.items)
        thread.items = [i for i in thread.items if i.id != item_id]
        if len(thread.items) < before:
            thread.updated_at = datetime.now(timezone.utc).isoformat()
            return True
        return False

    def reorder_items(self, thread_id: str, item_ids: List[str]) -> bool:
        """Reorder items within a thread by providing the desired ID order."""
        thread = self._threads.get(thread_id)
        if not thread:
            return False
        items_by_id = {i.id: i for i in thread.items}
        new_order = []
        for iid in item_ids:
            if iid in items_by_id:
                new_order.append(items_by_id[iid])
        # Append any items not in the provided list at the end
        remaining = [i for i in thread.items if i.id not in set(item_ids)]
        thread.items = new_order + remaining
        thread.updated_at = datetime.now(timezone.utc).isoformat()
        return True

    def get_items(self, thread_id: str, limit: int = 100,
                  before_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get items from a thread, optionally paginated."""
        thread = self._threads.get(thread_id)
        if not thread:
            return []

        items = thread.items
        if before_id:
            idx = next((i for i, item in enumerate(items) if item.id == before_id), None)
            if idx is not None:
                items = items[:idx]

        return [
            {
                "id": i.id, "role": i.role, "content": i.content,
                "created_at": i.created_at,
                "previous_item_id": i.previous_item_id,
                "metadata": i.metadata,
            }
            for i in items[-limit:]
        ]

    # --- CONV-003: Context Compaction ---

    async def compact(self, thread_id: str, keep_recent: int = 10) -> Optional[str]:
        """Summarize old messages to fit context window."""
        thread = self._threads.get(thread_id)
        if not thread or len(thread.items) <= keep_recent:
            return None

        old_items = thread.items[:-keep_recent]
        recent_items = thread.items[-keep_recent:]

        # Build summary text from old items
        old_text = "\n".join(
            f"{i.role}: {i.content[:200]}" for i in old_items
        )

        # Try to use LLM for summarization
        summary = await self._summarize(old_text)
        if not summary:
            # Fallback: simple truncation
            summary = f"[Summary of {len(old_items)} earlier messages: " + old_text[:500] + "...]"

        # Replace old items with a single summary item
        summary_item = ConversationItem(
            role="system",
            content=f"[Context Summary]\n{summary}",
            metadata={"compacted": True, "original_count": len(old_items)},
        )
        thread.items = [summary_item] + recent_items
        thread.compacted = True
        thread.compaction_summary = summary
        thread.updated_at = datetime.now(timezone.utc).isoformat()
        return summary

    async def _summarize(self, text: str) -> Optional[str]:
        """Use LLM to summarize conversation history."""
        try:
            from python.providers.failover import get_provider_manager
            from python.providers.base import GenerationConfig, UnifiedMessage

            pm = get_provider_manager()
            msgs = [UnifiedMessage(
                role="user",
                content=f"Summarize this conversation concisely, preserving key facts and decisions:\n\n{text}",
            )]
            cfg = GenerationConfig(max_tokens=300, temperature=0.3)
            resp = await pm.generate(msgs, cfg)
            return resp.text
        except Exception as e:
            logger.warning(f"LLM summarization failed: {e}")
            return None

    # --- CONV-004: Branching ---

    def branch(self, thread_id: str, at_item_id: Optional[str] = None,
               title: Optional[str] = None) -> Optional[ConversationThread]:
        """Fork a conversation at a specific point."""
        source = self._threads.get(thread_id)
        if not source:
            return None

        # Determine branch point
        if at_item_id:
            idx = next((i for i, item in enumerate(source.items) if item.id == at_item_id), None)
            if idx is None:
                return None
            items_to_copy = source.items[:idx + 1]
        else:
            items_to_copy = list(source.items)

        branch = ConversationThread(
            title=title or f"Branch of {source.title}",
            items=[copy.deepcopy(item) for item in items_to_copy],
            parent_thread_id=thread_id,
            branch_point_item_id=at_item_id,
            metadata={"branched_from": thread_id},
        )
        self._threads[branch.id] = branch
        return branch

    def get_branches(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all branches of a thread."""
        return [
            {"id": t.id, "title": t.title, "branch_point": t.branch_point_item_id,
             "item_count": len(t.items), "created_at": t.created_at}
            for t in self._threads.values()
            if t.parent_thread_id == thread_id
        ]

    # --- CONV-006: Export/Import ---

    def export_thread(self, thread_id: str, format: str = "json") -> Optional[str]:
        """Serialize a conversation to JSON or JSONL."""
        thread = self._threads.get(thread_id)
        if not thread:
            return None

        data = {
            "id": thread.id,
            "title": thread.title,
            "metadata": thread.metadata,
            "created_at": thread.created_at,
            "items": [
                {
                    "id": i.id, "role": i.role, "content": i.content,
                    "created_at": i.created_at,
                    "previous_item_id": i.previous_item_id,
                    "metadata": i.metadata,
                }
                for i in thread.items
            ],
        }

        if format == "jsonl":
            lines = []
            for item in data["items"]:
                lines.append(json.dumps(item))
            return "\n".join(lines)

        return json.dumps(data, indent=2)

    def import_thread(self, data: str, format: str = "json") -> Optional[ConversationThread]:
        """Import a conversation from JSON or JSONL."""
        try:
            if format == "jsonl":
                items = []
                for line in data.strip().split("\n"):
                    if line.strip():
                        items.append(json.loads(line))
                thread = self.create(title="Imported conversation")
                for item_data in items:
                    self.add_item(
                        thread.id,
                        role=item_data.get("role", "user"),
                        content=item_data.get("content", ""),
                        metadata=item_data.get("metadata", {}),
                    )
                return thread
            else:
                parsed = json.loads(data)
                thread = self.create(
                    title=parsed.get("title", "Imported"),
                    metadata=parsed.get("metadata", {}),
                )
                for item_data in parsed.get("items", []):
                    self.add_item(
                        thread.id,
                        role=item_data.get("role", "user"),
                        content=item_data.get("content", ""),
                        metadata=item_data.get("metadata", {}),
                    )
                return thread
        except Exception as e:
            logger.error(f"Import failed: {e}")
            return None

    def save_to_file(self, thread_id: str, path: str) -> bool:
        """Persist a thread to disk."""
        content = self.export_thread(thread_id, "json")
        if content:
            with open(path, "w") as f:
                f.write(content)
            return True
        return False

    def load_from_file(self, path: str) -> Optional[ConversationThread]:
        """Load a thread from disk."""
        with open(path, "r") as f:
            return self.import_thread(f.read(), "json")

    # --- Utility ---

    def get_messages_for_llm(self, thread_id: str, max_tokens: int = 0) -> List[Dict[str, str]]:
        """Get conversation items formatted for LLM API calls."""
        thread = self._threads.get(thread_id)
        if not thread:
            return []
        return [
            {"role": i.role, "content": i.content}
            for i in thread.items
        ]


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_store: Optional[ConversationStore] = None


def get_conversation_store(**kwargs) -> ConversationStore:
    global _store
    if _store is None:
        _store = ConversationStore(**kwargs)
    return _store
