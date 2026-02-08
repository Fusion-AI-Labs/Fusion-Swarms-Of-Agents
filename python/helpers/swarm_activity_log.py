"""
Swarm activity logger.

Provides a dedicated file logger for swarm/agent dispatch activity so that
operators can tail a stable plaintext log file during runs.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from python.helpers.files import get_abs_path


_SWARM_LOG_NAME = "Swarm.Activity"
_SWARM_LOG_PATH = get_abs_path("logs/swarm_activity.log")


def _has_handler(logger: logging.Logger, path: str) -> bool:
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            if os.path.abspath(getattr(handler, "baseFilename", "")) == os.path.abspath(path):
                return True
    return False


def get_swarm_activity_logger() -> logging.Logger:
    """
    Return a configured logger that writes swarm activity to logs/swarm_activity.log.
    """
    logger = logging.getLogger(_SWARM_LOG_NAME)
    if not _has_handler(logger, _SWARM_LOG_PATH):
        os.makedirs(os.path.dirname(_SWARM_LOG_PATH), exist_ok=True)
        handler = logging.FileHandler(_SWARM_LOG_PATH)
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def log_swarm_event(message: str, level: str = "info") -> None:
    """
    Log a single swarm activity event to the swarm activity log.

    Parameters
    ----------
    message : str
        Log message to emit.
    level : str
        Logging level name (info, warning, error).
    """
    logger = get_swarm_activity_logger()
    method = getattr(logger, level.lower(), logger.info)
    method(message)
