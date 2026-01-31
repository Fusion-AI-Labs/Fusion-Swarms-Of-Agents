"""
Git Checkpoint Operations for Fusion Swarms.

Provides git-based checkpointing for safe, reversible operations.
Extends the base git module with checkpoint/restore functionality.
"""

from git import Repo
from datetime import datetime
import os
import logging
from python.helpers import files

logger = logging.getLogger("FusionGitCheckpoint")


def get_repo():
    """Get the git Repo object for the project."""
    repo_path = files.get_base_dir()
    return Repo(repo_path)


def create_checkpoint(name: str, message: str = "") -> dict:
    """
    Create a named checkpoint by committing current state and tagging it.

    Args:
        name: Checkpoint name (used as tag name)
        message: Optional message for the checkpoint

    Returns:
        dict with checkpoint info or error
    """
    try:
        repo = get_repo()
        tag_name = f"checkpoint-{name}"
        msg = message or f"Checkpoint: {name}"

        # Check for uncommitted changes
        if repo.is_dirty(untracked_files=True):
            repo.git.add(A=True)
            repo.index.commit(f"checkpoint: {name}")
            logger.info(f"Committed changes for checkpoint: {name}")

        # Create tag
        tag = repo.create_tag(tag_name, message=msg)
        logger.info(f"Created checkpoint tag: {tag_name}")

        return {
            "success": True,
            "tag": tag_name,
            "commit": repo.head.commit.hexsha,
            "message": msg,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Failed to create checkpoint: {e}")
        return {"success": False, "error": str(e)}


def restore_checkpoint(name: str) -> dict:
    """
    Restore to a named checkpoint.

    Args:
        name: Checkpoint name (tag name, with or without 'checkpoint-' prefix)

    Returns:
        dict with restore result
    """
    try:
        repo = get_repo()
        tag_name = name if name.startswith("checkpoint-") else f"checkpoint-{name}"

        # Verify tag exists
        tag_names = [t.name for t in repo.tags]
        if tag_name not in tag_names:
            return {"success": False, "error": f"Checkpoint not found: {tag_name}"}

        # Save current state first
        if repo.is_dirty(untracked_files=True):
            repo.git.stash("push", "-m", f"pre-restore-{tag_name}")
            logger.info(f"Stashed current changes before restore")

        repo.git.checkout(tag_name)
        logger.info(f"Restored to checkpoint: {tag_name}")

        return {
            "success": True,
            "restored_to": tag_name,
            "commit": repo.head.commit.hexsha,
        }
    except Exception as e:
        logger.error(f"Failed to restore checkpoint: {e}")
        return {"success": False, "error": str(e)}


def list_checkpoints() -> dict:
    """List all available checkpoints."""
    try:
        repo = get_repo()
        checkpoints = []
        for tag in repo.tags:
            if str(tag).startswith("checkpoint-") or str(tag).startswith("pre-phase"):
                checkpoints.append({
                    "name": str(tag),
                    "commit": str(tag.commit),
                    "date": datetime.fromtimestamp(tag.commit.committed_date).isoformat(),
                })
        return {"success": True, "checkpoints": checkpoints}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_status() -> dict:
    """Get current git status."""
    try:
        repo = get_repo()
        changed = [item.a_path for item in repo.index.diff(None)]
        staged = [item.a_path for item in repo.index.diff("HEAD")]
        untracked = repo.untracked_files

        return {
            "success": True,
            "branch": repo.active_branch.name if not repo.head.is_detached else "(detached)",
            "commit": repo.head.commit.hexsha[:8],
            "changed": changed,
            "staged": staged,
            "untracked": untracked,
            "dirty": repo.is_dirty(untracked_files=True),
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_diff(staged: bool = False, path: str = None) -> dict:
    """Get git diff output."""
    try:
        repo = get_repo()
        args = []
        if staged:
            args.append("--staged")
        if path:
            args.extend(["--", path])
        diff_text = repo.git.diff(*args)
        return {"success": True, "diff": diff_text}
    except Exception as e:
        return {"success": False, "error": str(e)}
