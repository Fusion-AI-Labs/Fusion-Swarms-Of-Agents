import gzip
import json
import os
import re
import time
from datetime import datetime, timezone

from python.helpers import files
from python.helpers.print_style import PrintStyle

ARCHIVE_FOLDER = "tmp/archive/chats"
TRASH_FOLDER = "tmp/trash/chats"
CHATS_FOLDER = "tmp/chats"
CHAT_FILE_NAME = "chat.json"

ARCHIVE_DAYS = 30
TRASH_DAYS = 15


def _read_manifest(folder: str) -> list[dict]:
    path = files.get_abs_path(folder, "manifest.json")
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _write_manifest(folder: str, entries: list[dict]):
    path = files.get_abs_path(folder, "manifest.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def _make_slug(name: str) -> str:
    if not name:
        return "untitled"
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()
    return slug[:60] or "untitled"


def _gz_filename(ctxid: str, name: str, dt: datetime | None = None) -> str:
    dt = dt or datetime.now(timezone.utc)
    date_str = dt.strftime("%Y-%m-%d")
    slug = _make_slug(name)
    return f"{date_str}_{slug}_{ctxid}.json.gz"


def archive_chat(ctxid: str, chat_folder_path: str | None = None):
    """Compress a chat to archive and delete the original folder."""
    if chat_folder_path is None:
        chat_folder_path = files.get_abs_path(CHATS_FOLDER, ctxid)

    chat_file = os.path.join(chat_folder_path, CHAT_FILE_NAME)
    if not os.path.exists(chat_file):
        return False

    # Read chat JSON
    with open(chat_file, "r", encoding="utf-8") as f:
        chat_data = f.read()

    parsed = json.loads(chat_data)
    chat_name = parsed.get("name", "")
    created_at = parsed.get("created_at", "")

    # Compress
    gz_name = _gz_filename(ctxid, chat_name)
    archive_dir = files.get_abs_path(ARCHIVE_FOLDER)
    os.makedirs(archive_dir, exist_ok=True)
    gz_path = os.path.join(archive_dir, gz_name)

    with gzip.open(gz_path, "wb") as gz:
        gz.write(chat_data.encode("utf-8"))

    # Compute size
    gz_size = os.path.getsize(gz_path)

    # Add to manifest
    manifest = _read_manifest(ARCHIVE_FOLDER)
    manifest.append({
        "ctxid": ctxid,
        "name": chat_name,
        "created_at": created_at,
        "archived_at": datetime.now(timezone.utc).isoformat(),
        "filename": gz_name,
        "size_bytes": gz_size,
    })
    _write_manifest(ARCHIVE_FOLDER, manifest)

    # Delete original
    files.delete_dir(os.path.relpath(chat_folder_path, files.get_base_dir()))

    return True


def list_archived_chats(search: str = "") -> list[dict]:
    entries = _read_manifest(ARCHIVE_FOLDER)
    if search:
        search_lower = search.lower()
        entries = [e for e in entries if search_lower in (e.get("name", "") or "").lower()]
    return sorted(entries, key=lambda e: e.get("archived_at", ""), reverse=True)


def list_trashed_chats(search: str = "") -> list[dict]:
    entries = _read_manifest(TRASH_FOLDER)
    if search:
        search_lower = search.lower()
        entries = [e for e in entries if search_lower in (e.get("name", "") or "").lower()]
    return sorted(entries, key=lambda e: e.get("trashed_at", ""), reverse=True)


def restore_chat(ctxid: str, from_trash: bool = False) -> bool:
    """Decompress a chat and re-import it as an active chat."""
    folder = TRASH_FOLDER if from_trash else ARCHIVE_FOLDER
    manifest = _read_manifest(folder)

    entry = None
    for e in manifest:
        if e["ctxid"] == ctxid:
            entry = e
            break

    if not entry:
        return False

    gz_path = files.get_abs_path(folder, entry["filename"])
    if not os.path.exists(gz_path):
        # Remove stale manifest entry
        manifest = [e for e in manifest if e["ctxid"] != ctxid]
        _write_manifest(folder, manifest)
        return False

    # Decompress
    with gzip.open(gz_path, "rb") as gz:
        chat_json = gz.read().decode("utf-8")

    # Write back to chats folder
    chat_dir = files.get_abs_path(CHATS_FOLDER, ctxid)
    os.makedirs(chat_dir, exist_ok=True)
    chat_file = os.path.join(chat_dir, CHAT_FILE_NAME)
    with open(chat_file, "w", encoding="utf-8") as f:
        f.write(chat_json)

    # Remove .gz and manifest entry
    try:
        os.remove(gz_path)
    except OSError:
        pass

    manifest = [e for e in manifest if e["ctxid"] != ctxid]
    _write_manifest(folder, manifest)

    # Re-import the context so it appears in the active list
    from python.helpers import persist_chat
    try:
        data = json.loads(chat_json)
        persist_chat._deserialize_context(data)
    except Exception as ex:
        PrintStyle().error(f"Error re-importing restored chat {ctxid}: {ex}")

    return True


def permanently_delete(ctxid: str) -> bool:
    """Remove a chat from trash permanently."""
    manifest = _read_manifest(TRASH_FOLDER)
    entry = None
    for e in manifest:
        if e["ctxid"] == ctxid:
            entry = e
            break

    if not entry:
        return False

    gz_path = files.get_abs_path(TRASH_FOLDER, entry["filename"])
    try:
        os.remove(gz_path)
    except OSError:
        pass

    manifest = [e for e in manifest if e["ctxid"] != ctxid]
    _write_manifest(TRASH_FOLDER, manifest)
    return True


def run_cleanup():
    """Move old archives to trash, delete old trash items."""
    now = datetime.now(timezone.utc)

    # Move archives older than ARCHIVE_DAYS to trash
    archive_manifest = _read_manifest(ARCHIVE_FOLDER)
    trash_manifest = _read_manifest(TRASH_FOLDER)
    remaining_archive = []

    for entry in archive_manifest:
        try:
            archived_at = datetime.fromisoformat(entry["archived_at"])
            if archived_at.tzinfo is None:
                archived_at = archived_at.replace(tzinfo=timezone.utc)
            age_days = (now - archived_at).total_seconds() / 86400
        except (KeyError, ValueError):
            remaining_archive.append(entry)
            continue

        if age_days >= ARCHIVE_DAYS:
            # Move .gz file to trash folder
            src = files.get_abs_path(ARCHIVE_FOLDER, entry["filename"])
            trash_dir = files.get_abs_path(TRASH_FOLDER)
            os.makedirs(trash_dir, exist_ok=True)
            dst = os.path.join(trash_dir, entry["filename"])

            try:
                if os.path.exists(src):
                    os.rename(src, dst)
                    trash_entry = dict(entry)
                    trash_entry["trashed_at"] = now.isoformat()
                    trash_manifest.append(trash_entry)
            except OSError as ex:
                PrintStyle().error(f"Failed to move {entry['filename']} to trash: {ex}")
                remaining_archive.append(entry)
                continue
        else:
            remaining_archive.append(entry)

    if len(remaining_archive) != len(archive_manifest):
        _write_manifest(ARCHIVE_FOLDER, remaining_archive)
        _write_manifest(TRASH_FOLDER, trash_manifest)

    # Delete trash items older than TRASH_DAYS
    remaining_trash = []
    changed_trash = False
    for entry in trash_manifest:
        try:
            trashed_at = datetime.fromisoformat(entry["trashed_at"])
            if trashed_at.tzinfo is None:
                trashed_at = trashed_at.replace(tzinfo=timezone.utc)
            age_days = (now - trashed_at).total_seconds() / 86400
        except (KeyError, ValueError):
            remaining_trash.append(entry)
            continue

        if age_days >= TRASH_DAYS:
            gz_path = files.get_abs_path(TRASH_FOLDER, entry["filename"])
            try:
                os.remove(gz_path)
            except OSError:
                pass
            changed_trash = True
        else:
            remaining_trash.append(entry)

    if changed_trash:
        _write_manifest(TRASH_FOLDER, remaining_trash)


def get_stats() -> dict:
    """Return counts and sizes for archive and trash."""
    archive = _read_manifest(ARCHIVE_FOLDER)
    trash = _read_manifest(TRASH_FOLDER)

    return {
        "archive_count": len(archive),
        "archive_size_bytes": sum(e.get("size_bytes", 0) for e in archive),
        "trash_count": len(trash),
        "trash_size_bytes": sum(e.get("size_bytes", 0) for e in trash),
    }
