import os
import re
import threading
from typing import Any

from .files import get_abs_path
from dotenv import load_dotenv as _load_dotenv
from dotenv import dotenv_values as _dotenv_values

KEY_AUTH_LOGIN = "AUTH_LOGIN"
KEY_AUTH_PASSWORD = "AUTH_PASSWORD"
KEY_RFC_PASSWORD = "RFC_PASSWORD"
KEY_ROOT_PASSWORD = "ROOT_PASSWORD"

# ── Thread-safe dotenv caching ──────────────────────────────────────
# In Python 3.14, concurrent os.environ mutations from multiple threads
# cause SIGSEGV. We cache .env values in a dict (protected by a lock)
# and only reload when the file's mtime changes.
_lock = threading.Lock()
_cache: dict[str, str | None] = {}
_last_mtime: float = 0.0
_loaded = False


def load_dotenv():
    """Load .env into os.environ, but only once or when file changes."""
    global _cache, _last_mtime, _loaded
    dotenv_path = get_dotenv_file_path()

    # Fast path: check mtime without lock first
    try:
        current_mtime = os.path.getmtime(dotenv_path)
    except OSError:
        current_mtime = 0.0

    if _loaded and current_mtime == _last_mtime:
        return  # No change, skip reload

    with _lock:
        # Double-check under lock
        if _loaded and current_mtime == _last_mtime:
            return
        # Read .env into a dict (does NOT touch os.environ)
        _cache = _dotenv_values(dotenv_path) or {}
        # Set all values into os.environ at once, under the lock
        for k, v in _cache.items():
            if v is not None:
                os.environ[k] = v
        _last_mtime = current_mtime
        _loaded = True


def get_dotenv_file_path():
    return get_abs_path(".env")

def get_dotenv_value(key: str, default: Any = None):
    load_dotenv()
    # Read from cache first (no os.environ mutation), fall back to os.environ
    val = _cache.get(key)
    if val is not None:
        return val
    return os.getenv(key, default)

def save_dotenv_value(key: str, value: str):
    global _last_mtime
    if value is None:
        value = ""
    dotenv_path = get_dotenv_file_path()
    with _lock:
        if not os.path.isfile(dotenv_path):
            with open(dotenv_path, "w") as f:
                f.write("")
        with open(dotenv_path, "r+") as f:
            lines = f.readlines()
            found = False
            for i, line in enumerate(lines):
                if re.match(rf"^\s*{key}\s*=", line):
                    lines[i] = f"{key}={value}\n"
                    found = True
            if not found:
                lines.append(f"\n{key}={value}\n")
            f.seek(0)
            f.writelines(lines)
            f.truncate()
        # Update cache and os.environ under the lock
        _cache[key] = value
        os.environ[key] = value
        # Force next load_dotenv() to re-read the file
        _last_mtime = 0.0
