"""
Audit Logger — Append-only structured logging for all agent actions,
tool calls, deployments, and security events across all integrations.
"""

import csv
import io
import json
import logging
import os
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionAuditLogger")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
VALID_CATEGORIES = (
    "agent_action",
    "tool_call",
    "deployment",
    "security",
    "workflow",
    "mcp",
    "stitch",
)

_DEFAULT_LOG_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "logs",
    "audit",
)

_DEFAULT_MAX_FILE_SIZE = 10 * 1024 * 1024   # 10 MB
_DEFAULT_BACKUP_COUNT = 5


# ---------------------------------------------------------------------------
# AuditLogger
# ---------------------------------------------------------------------------

class AuditLogger:
    """Append-only structured audit logger with per-category log files."""

    def __init__(
        self,
        log_dir: Optional[str] = None,
        max_file_size: int = _DEFAULT_MAX_FILE_SIZE,
        backup_count: int = _DEFAULT_BACKUP_COUNT,
    ):
        self._log_dir = log_dir or os.environ.get("FUSION_AUDIT_LOG_DIR", _DEFAULT_LOG_DIR)
        self._max_file_size = max_file_size
        self._backup_count = backup_count
        Path(self._log_dir).mkdir(parents=True, exist_ok=True)
        logger.info("AuditLogger initialized — log_dir=%s", self._log_dir)

    # ------------------------------------------------------------------
    # Core logging
    # ------------------------------------------------------------------

    def log(
        self,
        category: str,
        *,
        actor: str,
        action: str,
        target: str = "",
        details: Optional[Dict[str, Any]] = None,
        result: str = "success",
    ) -> Dict[str, Any]:
        """Append a structured audit entry. Returns the entry dict."""
        if category not in VALID_CATEGORIES:
            raise ValueError(
                f"Invalid audit category '{category}'. Must be one of: {VALID_CATEGORIES}"
            )

        entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "epoch": time.time(),
            "category": category,
            "actor": actor,
            "action": action,
            "target": target,
            "details": details or {},
            "result": result,
        }

        self._append(category, entry)
        return entry

    # Convenience wrappers ------------------------------------------------

    def log_agent_action(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("agent_action", actor=actor, action=action, **kwargs)

    def log_tool_call(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("tool_call", actor=actor, action=action, **kwargs)

    def log_deployment(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("deployment", actor=actor, action=action, **kwargs)

    def log_security(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("security", actor=actor, action=action, **kwargs)

    def log_workflow(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("workflow", actor=actor, action=action, **kwargs)

    def log_mcp(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("mcp", actor=actor, action=action, **kwargs)

    def log_stitch(self, actor: str, action: str, **kwargs) -> Dict[str, Any]:
        return self.log("stitch", actor=actor, action=action, **kwargs)

    # ------------------------------------------------------------------
    # Query interface
    # ------------------------------------------------------------------

    def query(
        self,
        *,
        category: Optional[str] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
        actor: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        """Query audit logs with optional filters. Returns newest-first."""
        categories = [category] if category else list(VALID_CATEGORIES)
        results: List[Dict[str, Any]] = []

        for cat in categories:
            entries = self._read_all(cat)
            for entry in entries:
                if start is not None and entry.get("epoch", 0) < start:
                    continue
                if end is not None and entry.get("epoch", 0) > end:
                    continue
                if actor is not None and entry.get("actor") != actor:
                    continue
                results.append(entry)

        # Sort newest first
        results.sort(key=lambda e: e.get("epoch", 0), reverse=True)
        return results[:limit]

    def get_category_logs(self, category: str, limit: int = 200) -> List[Dict[str, Any]]:
        """Return all entries for a specific category, newest first."""
        entries = self._read_all(category)
        entries.sort(key=lambda e: e.get("epoch", 0), reverse=True)
        return entries[:limit]

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def stats(self) -> Dict[str, Any]:
        """Return aggregate statistics across all log categories."""
        category_stats: Dict[str, Any] = {}
        total = 0
        for cat in VALID_CATEGORIES:
            path = self._log_path(cat)
            count = 0
            size = 0
            if os.path.exists(path):
                size = os.path.getsize(path)
                with open(path, "r") as fh:
                    for _ in fh:
                        count += 1
            # Include rotated backups
            for i in range(1, self._backup_count + 1):
                bp = f"{path}.{i}"
                if os.path.exists(bp):
                    size += os.path.getsize(bp)
                    with open(bp, "r") as fh:
                        for _ in fh:
                            count += 1
            category_stats[cat] = {"entries": count, "size_bytes": size}
            total += count

        return {
            "log_dir": self._log_dir,
            "total_entries": total,
            "categories": category_stats,
            "max_file_size": self._max_file_size,
            "backup_count": self._backup_count,
        }

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_json(
        self,
        output_path: str,
        *,
        category: Optional[str] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
    ) -> int:
        """Export matching entries to a JSON file. Returns entry count."""
        entries = self.query(category=category, start=start, end=end, limit=999_999)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as fh:
            json.dump(entries, fh, indent=2)
        logger.info("Exported %d entries to %s (JSON)", len(entries), output_path)
        return len(entries)

    def export_csv(
        self,
        output_path: str,
        *,
        category: Optional[str] = None,
        start: Optional[float] = None,
        end: Optional[float] = None,
    ) -> int:
        """Export matching entries to a CSV file. Returns entry count."""
        entries = self.query(category=category, start=start, end=end, limit=999_999)
        fieldnames = ["id", "timestamp", "epoch", "category", "actor", "action", "target", "details", "result"]
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for entry in entries:
                row = dict(entry)
                row["details"] = json.dumps(row.get("details", {}))
                writer.writerow(row)
        logger.info("Exported %d entries to %s (CSV)", len(entries), output_path)
        return len(entries)

    # ------------------------------------------------------------------
    # Internal I/O
    # ------------------------------------------------------------------

    def _log_path(self, category: str) -> str:
        return os.path.join(self._log_dir, f"{category}.jsonl")

    def _append(self, category: str, entry: Dict[str, Any]) -> None:
        path = self._log_path(category)
        self._maybe_rotate(path)
        with open(path, "a") as fh:
            fh.write(json.dumps(entry, separators=(",", ":")) + "\n")

    def _read_all(self, category: str) -> List[Dict[str, Any]]:
        """Read all entries (current + rotated backups) for a category."""
        entries: List[Dict[str, Any]] = []
        path = self._log_path(category)
        # Read backups oldest-first
        for i in range(self._backup_count, 0, -1):
            bp = f"{path}.{i}"
            if os.path.exists(bp):
                entries.extend(self._read_jsonl(bp))
        # Current file
        if os.path.exists(path):
            entries.extend(self._read_jsonl(path))
        return entries

    @staticmethod
    def _read_jsonl(path: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        with open(path, "r") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        results.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return results

    def _maybe_rotate(self, path: str) -> None:
        """Rotate *path* if it exceeds the max file size."""
        if not os.path.exists(path):
            return
        if os.path.getsize(path) < self._max_file_size:
            return
        # Shift existing backups
        for i in range(self._backup_count, 1, -1):
            src = f"{path}.{i - 1}"
            dst = f"{path}.{i}"
            if os.path.exists(src):
                shutil.move(src, dst)
        # Current -> .1
        shutil.move(path, f"{path}.1")
        logger.info("Rotated audit log %s", path)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_instance: Optional[AuditLogger] = None


def get_audit_logger(**kwargs) -> AuditLogger:
    """Return (and lazily create) the module-level AuditLogger singleton."""
    global _instance
    if _instance is None:
        _instance = AuditLogger(**kwargs)
    return _instance
