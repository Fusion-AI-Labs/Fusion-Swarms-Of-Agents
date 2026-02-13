"""
File Guard — Prevents worker agents from modifying critical server files
AND enforces project-directory sandbox for ALL agents.

SANDBOX RULE (enforced for ALL agents including Agent 0):
  Agents may ONLY access files inside the project directory.
  Any attempt to read, write, or execute outside the project root
  is blocked unless the user has granted explicit permission via
  the SANDBOX_ALLOW_PATHS environment variable.

PROTECTED FILES (enforced for non-privileged agents only):
- run_ui.py, server_failsafe.py (server entry points)
- python/api/*.py (API routes — breaking these kills the server)
- python/helpers/api.py (base handler — same risk)
- python/helpers/notification.py, settings.py (core plumbing)
- python/cli_monitor/*.py (daemon & guard — breaking = no recovery)
- data/server_guard_state.json, data/failsafe_state.json (guard state)
"""

import logging
import os
import re
import time
from pathlib import Path

logger = logging.getLogger("FileGuard")

# ── Project Sandbox ──────────────────────────────────────────────
# Resolve the project root (two levels up from this file: python/helpers/ -> project root)
_PROJECT_ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))

# User can whitelist additional paths via env var (colon-separated)
# e.g. SANDBOX_ALLOW_PATHS=/tmp:/var/log
_EXTRA_ALLOWED = [
    os.path.realpath(p.strip())
    for p in os.environ.get("SANDBOX_ALLOW_PATHS", "").split(":")
    if p.strip()
]

# Always allow /tmp and standard temp dirs for tool execution
_ALWAYS_ALLOWED_PREFIXES = [
    "/tmp",
    "/dev/null",
    os.path.realpath("/tmp"),
]


def is_inside_sandbox(filepath: str) -> bool:
    """Check if a path is inside the project sandbox or an allowed prefix."""
    try:
        resolved = os.path.realpath(filepath)
    except (OSError, ValueError):
        resolved = os.path.abspath(filepath)

    # Allow project root
    if resolved.startswith(_PROJECT_ROOT + os.sep) or resolved == _PROJECT_ROOT:
        return True

    # Allow /tmp and temp dirs
    for prefix in _ALWAYS_ALLOWED_PREFIXES:
        if resolved.startswith(prefix):
            return True

    # Allow user-whitelisted paths
    for allowed in _EXTRA_ALLOWED:
        if resolved.startswith(allowed + os.sep) or resolved == allowed:
            return True

    return False


def check_sandbox(filepath: str) -> dict:
    """
    Check if a file path is inside the project sandbox.
    Returns {"blocked": True/False, "reason": str}
    This applies to ALL agents — no exceptions unless user whitelists.
    """
    if is_inside_sandbox(filepath):
        return {"blocked": False, "reason": "inside sandbox"}

    return {
        "blocked": True,
        "reason": (
            f"SANDBOX VIOLATION: Access to '{filepath}' is DENIED. "
            f"Agents may ONLY access files inside the project directory "
            f"({_PROJECT_ROOT}). If you need access to external paths, "
            f"the user must grant permission via SANDBOX_ALLOW_PATHS."
        ),
    }


def check_command_sandbox(command: str) -> dict:
    """
    Check if a shell command references paths outside the project sandbox.
    Blocks commands that explicitly target external filesystem locations.
    """
    # Extract paths from the command (anything that looks like an absolute path)
    abs_path_pattern = re.compile(r'(?:^|\s|[;|&])\s*(?:cd|cat|head|tail|less|more|vi|vim|nano|rm|mv|cp|chmod|chown|mkdir|touch|ln|readlink|realpath|stat|file|ls|find|grep|sed|awk|tee|dd|tar|zip|unzip|curl|wget|scp|rsync)\s+(?:[^\s;|&]*\s+)*(/[^\s;|&"\']+)')
    redirect_pattern = re.compile(r'>{1,2}\s*(/[^\s;|&"\']+)')
    cd_pattern = re.compile(r'\bcd\s+(/[^\s;|&"\']+)')

    blocked_paths = []

    for pattern in [abs_path_pattern, redirect_pattern, cd_pattern]:
        for m in pattern.finditer(command):
            path = m.group(1) if pattern != abs_path_pattern else m.group(1)
            if not is_inside_sandbox(path):
                blocked_paths.append(path)

    # Also check for common escape attempts
    escape_patterns = [
        re.compile(r'\.\./\.\./'),           # ../../ traversal
        re.compile(r'/etc/'),                  # system config
        re.compile(r'/home/(?!.*' + re.escape(os.path.basename(_PROJECT_ROOT)) + r')'),  # other home dirs
        re.compile(r'/root/'),                 # root home
        re.compile(r'/var/(?!tmp)'),           # /var (except /var/tmp)
        re.compile(r'/usr/'),                  # system binaries
        re.compile(r'/opt/'),                  # optional packages
        re.compile(r'/sys/'),                  # sysfs
        re.compile(r'/proc/'),                 # procfs
        re.compile(r'/boot/'),                 # boot partition
        re.compile(r'/mnt/(?!.*' + re.escape(os.path.basename(_PROJECT_ROOT)) + r')'),   # other mounts
    ]

    for pat in escape_patterns:
        if pat.search(command):
            # But don't block if it's a read-only tool lookup (e.g. which, pacman -Q)
            if re.search(r'\b(which|whereis|pacman\s+-Q|dpkg\s+-l|pip\s+show|pip\s+list)\b', command):
                continue
            # Don't block if target is inside project
            match_str = pat.search(command).group(0)
            if is_inside_sandbox(match_str.strip()):
                continue
            blocked_paths.append(f"(pattern: {pat.pattern})")

    if blocked_paths:
        return {
            "blocked": True,
            "reason": (
                f"SANDBOX VIOLATION: Command attempts to access paths outside "
                f"the project directory: {', '.join(blocked_paths[:5])}. "
                f"Agents are confined to {_PROJECT_ROOT}. "
                f"Access to external system paths requires explicit user permission."
            ),
        }

    return {"blocked": False, "reason": "command within sandbox"}

# ── Protected path patterns ───────────────────────────────────────
# Relative to project root. Matched against the resolved absolute path.
_PROTECTED_PATTERNS: list[re.Pattern] = [
    # Server entry points
    re.compile(r"run_ui\.py$"),
    re.compile(r"server_failsafe\.py$"),
    # API route handlers — breaking any of these prevents server start
    re.compile(r"python/api/[^/]+\.py$"),
    # Core helpers that the server depends on
    re.compile(r"python/helpers/api\.py$"),
    re.compile(r"python/helpers/notification\.py$"),
    re.compile(r"python/helpers/settings\.py$"),
    re.compile(r"python/helpers/files\.py$"),
    re.compile(r"python/helpers/errors\.py$"),
    # CLI monitor & guard — breaking = no auto-recovery
    re.compile(r"python/cli_monitor/[^/]+\.py$"),
    # Guard/failsafe state files
    re.compile(r"data/server_guard_state\.json$"),
    re.compile(r"data/failsafe_state\.json$"),
    re.compile(r"data/failsafe_alerts\.json$"),
]

# Shell command patterns that indicate a write/modify operation
_WRITE_CMD_PATTERNS: list[re.Pattern] = [
    # Direct file writes
    re.compile(r"(?:>|>>)\s*['\"]?([^\s;|&'\"]+)"),       # echo foo > file
    re.compile(r"\btee\s+(?:-a\s+)?['\"]?([^\s;|&'\"]+)"), # tee file
    re.compile(r"\bcat\b.*>+\s*['\"]?([^\s;|&'\"]+)"),     # cat > file
    # Editors and file-modifying commands
    re.compile(r"\bsed\b.*-i['\"]?\s"),                      # sed -i (in-place)
    re.compile(r"\bpatch\b"),                                 # patch
    re.compile(r"\bchmod\b"),                                 # chmod
    re.compile(r"\bchown\b"),                                 # chown
    re.compile(r"\brm\b"),                                    # rm
    re.compile(r"\bmv\b"),                                    # mv
    re.compile(r"\bcp\b.*\s['\"]?([^\s;|&'\"]+)"),          # cp ... target
    # Python file writes
    re.compile(r"open\s*\(.+['\"]w['\"]"),                   # open(..., 'w')
    re.compile(r"\.write\s*\("),                              # .write(
    re.compile(r"shutil\.(copy|move|rmtree)"),               # shutil ops
    # Git operations that modify files
    re.compile(r"\bgit\s+(checkout|reset|stash|revert|cherry-pick)\b"),
]

# Agent numbers that are considered privileged (can modify protected files)
# 0 = root agent (Agent 0 / Fusion Swarm 0)
PRIVILEGED_AGENT_NUMBERS = {0}

# Agent name patterns that are privileged
_PRIVILEGED_NAME_PATTERNS = [
    re.compile(r"Fusion Swarm 0", re.I),           # Root agent
    re.compile(r"CLI.?Monitor", re.I),              # CLI monitor daemon
    re.compile(r"Supervisor", re.I),                # Supervisor agent
]

# Cooldown to avoid log spam (per agent)
_denial_log: dict[str, float] = {}
_DENIAL_COOLDOWN = 60.0  # 1 minute


def is_privileged_agent(agent) -> bool:
    """Check if the calling agent has privileges to modify protected files."""
    if agent is None:
        return True  # No agent context = direct call (user/Claude Code)

    # Check agent number
    if hasattr(agent, "number") and agent.number in PRIVILEGED_AGENT_NUMBERS:
        return True

    # Check agent name
    name = getattr(agent, "agent_name", "")
    for pat in _PRIVILEGED_NAME_PATTERNS:
        if pat.search(name):
            return True

    # Check if this is a CLI monitor dispatch
    if hasattr(agent, "data"):
        if agent.data.get("_cli_monitor_dispatch"):
            return True

    return False


def is_protected_path(filepath: str) -> bool:
    """Check if a file path matches any protected pattern.
    Resolves symlinks to prevent bypass via symlinked paths.
    """
    # Resolve symlinks and canonicalize to real absolute path
    try:
        resolved = os.path.realpath(filepath)
    except (OSError, ValueError):
        resolved = filepath
    # Normalize to forward slashes
    normalized = resolved.replace("\\", "/")
    # Strip leading ./ or absolute prefixes to get relative
    # Try to find project root markers
    for marker in ["run_ui.py", "python/", "data/"]:
        idx = normalized.find(marker)
        if idx >= 0:
            normalized = normalized[idx:]
            break

    for pat in _PROTECTED_PATTERNS:
        if pat.search(normalized):
            return True

    # Also check the original (non-resolved) path in case it contains markers
    if resolved != filepath:
        orig_normalized = filepath.replace("\\", "/")
        for marker in ["run_ui.py", "python/", "data/"]:
            idx = orig_normalized.find(marker)
            if idx >= 0:
                orig_normalized = orig_normalized[idx:]
                break
        for pat in _PROTECTED_PATTERNS:
            if pat.search(orig_normalized):
                return True

    return False


def extract_target_files(command: str) -> list[str]:
    """Extract potential target file paths from a shell command."""
    targets = []

    # Redirect targets: > file, >> file
    for m in re.finditer(r">{1,2}\s*['\"]?([^\s;|&'\"]+)", command):
        targets.append(m.group(1))

    # tee targets
    for m in re.finditer(r"\btee\s+(?:-a\s+)?['\"]?([^\s;|&'\"]+)", command):
        targets.append(m.group(1))

    # sed -i targets (last argument)
    if re.search(r"\bsed\b.*-i", command):
        parts = command.split()
        if parts:
            targets.append(parts[-1].strip("'\""))

    # rm targets
    for m in re.finditer(r"\brm\s+(?:-[rf]+\s+)*['\"]?([^\s;|&'\"]+)", command):
        targets.append(m.group(1))

    # mv targets (second arg)
    mv_match = re.search(r"\bmv\s+['\"]?[^\s;|&'\"]+\s+['\"]?([^\s;|&'\"]+)", command)
    if mv_match:
        targets.append(mv_match.group(1))

    # cp targets (last arg)
    cp_match = re.search(r"\bcp\s+(?:-[a-z]+\s+)*['\"]?[^\s;|&'\"]+\s+['\"]?([^\s;|&'\"]+)", command)
    if cp_match:
        targets.append(cp_match.group(1))

    # python -c with open() — extract filename from open('...')
    for m in re.finditer(r"open\s*\(\s*['\"]([^'\"]+)['\"]", command):
        targets.append(m.group(1))

    return targets


def check_command(command: str, agent=None) -> dict:
    """
    Check if a command would modify protected files.

    Returns:
        {
            "blocked": bool,
            "reason": str,
            "protected_files": list[str],  # which protected files are targeted
        }
    """
    # Privileged agents can do anything
    if is_privileged_agent(agent):
        return {"blocked": False, "reason": "privileged agent", "protected_files": []}

    # Check if the command modifies files at all
    is_write_cmd = False
    for pat in _WRITE_CMD_PATTERNS:
        if pat.search(command):
            is_write_cmd = True
            break

    if not is_write_cmd:
        return {"blocked": False, "reason": "read-only command", "protected_files": []}

    # Extract target files and check if any are protected
    targets = extract_target_files(command)
    protected_hits = [t for t in targets if is_protected_path(t)]

    if not protected_hits:
        return {"blocked": False, "reason": "targets not protected", "protected_files": []}

    # BLOCKED
    agent_name = getattr(agent, "agent_name", "unknown")
    _log_denial(agent_name, command, protected_hits)

    return {
        "blocked": True,
        "reason": (
            f"FILE GUARD: Worker agent '{agent_name}' is NOT allowed to modify "
            f"protected server files: {', '.join(protected_hits)}. "
            f"Only Agent 0, CLI Monitor, and the user can modify these files. "
            f"If you need changes to server code, report the issue and request "
            f"the change through the proper channel."
        ),
        "protected_files": protected_hits,
    }


def check_python_code(code: str, agent=None) -> dict:
    """
    Check if Python code would modify protected files.
    Similar to check_command but for python runtime execution.
    """
    if is_privileged_agent(agent):
        return {"blocked": False, "reason": "privileged agent", "protected_files": []}

    # Check for file-writing patterns in Python code
    write_patterns = [
        re.compile(r"open\s*\(\s*['\"]([^'\"]+)['\"].*['\"]w"),
        re.compile(r"open\s*\(\s*['\"]([^'\"]+)['\"].*['\"]a"),
        re.compile(r"Path\s*\(\s*['\"]([^'\"]+)['\"].*write"),
        re.compile(r"shutil\.(copy|move|rmtree)\s*\(\s*['\"]?([^'\"]+)"),
        re.compile(r"os\.(remove|unlink|rename)\s*\(\s*['\"]?([^'\"]+)"),
    ]

    protected_hits = []
    for pat in write_patterns:
        for m in pat.finditer(code):
            filepath = m.group(1) if m.lastindex and m.lastindex >= 1 else ""
            if filepath and is_protected_path(filepath):
                protected_hits.append(filepath)

    if not protected_hits:
        return {"blocked": False, "reason": "no protected file writes", "protected_files": []}

    agent_name = getattr(agent, "agent_name", "unknown")
    _log_denial(agent_name, code[:200], protected_hits)

    return {
        "blocked": True,
        "reason": (
            f"FILE GUARD: Worker agent '{agent_name}' attempted to write to "
            f"protected files via Python: {', '.join(protected_hits)}. Blocked."
        ),
        "protected_files": protected_hits,
    }


def _log_denial(agent_name: str, command: str, files: list[str]):
    """Rate-limited denial logging."""
    key = f"{agent_name}:{','.join(files)}"
    now = time.time()
    if now - _denial_log.get(key, 0) < _DENIAL_COOLDOWN:
        return
    _denial_log[key] = now
    logger.warning(
        f"FileGuard BLOCKED '{agent_name}' from modifying: {files} — "
        f"command: {command[:150]}"
    )
    # Also try to emit a notification
    try:
        from python.helpers.notification import NotificationManager
        NotificationManager.send_notification(
            type="warning",
            priority=20,
            title=f"File Guard: Blocked {agent_name}",
            message=(
                f"Worker agent '{agent_name}' tried to modify protected files: "
                f"{', '.join(files[:3])}. Action was blocked."
            ),
            group="file_guard",
        )
    except Exception:
        pass
