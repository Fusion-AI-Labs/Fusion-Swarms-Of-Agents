"""
Permission Management System for Fusion Swarms.

Controls what operations agents can perform based on configurable
permission modes. Integrates with the tool system and audit logging.
"""

import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("FusionSecurity")


class PermissionMode(Enum):
    """Agent permission levels."""
    READONLY = "readonly"       # Can only read files and data
    STANDARD = "standard"      # Can read/write within project
    ELEVATED = "elevated"      # Can execute commands and access network
    ADMIN = "admin"            # Full access, no restrictions


@dataclass
class ToolPermission:
    """Permission configuration for a tool."""
    tool_name: str
    allowed: bool = True
    requires_approval: bool = False
    allowed_args: Optional[Dict[str, Any]] = None  # Arg constraints
    denied_patterns: List[str] = field(default_factory=list)  # Denied arg patterns


@dataclass
class PermissionPolicy:
    """A complete permission policy for an agent or context."""
    mode: PermissionMode = PermissionMode.STANDARD
    tool_permissions: Dict[str, ToolPermission] = field(default_factory=dict)
    allowed_paths: List[str] = field(default_factory=list)  # File system paths
    denied_paths: List[str] = field(default_factory=list)
    allowed_commands: List[str] = field(default_factory=list)  # Bash commands
    denied_commands: List[str] = field(default_factory=list)
    allowed_urls: List[str] = field(default_factory=list)  # URL allowlist patterns
    denied_urls: List[str] = field(default_factory=list)  # URL denylist patterns
    max_file_size: int = 10 * 1024 * 1024  # 10MB default
    network_allowed: bool = True
    secrets_access: bool = False

    def check_tool(self, tool_name: str, args: Dict = None) -> tuple:
        """
        Check if a tool operation is allowed.

        Returns (allowed: bool, reason: str)
        """
        # Mode-based checks
        if self.mode == PermissionMode.READONLY:
            write_tools = {"file_write", "file_edit", "bash", "spawn_process", "kill_process"}
            if tool_name in write_tools:
                return False, f"Tool '{tool_name}' not allowed in readonly mode"

        # Tool-specific permissions
        perm = self.tool_permissions.get(tool_name)
        if perm:
            if not perm.allowed:
                return False, f"Tool '{tool_name}' is denied"
            if perm.requires_approval:
                return False, f"Tool '{tool_name}' requires approval"
            # Check denied patterns
            if args and perm.denied_patterns:
                import re
                for key, value in args.items():
                    for pattern in perm.denied_patterns:
                        if re.search(pattern, str(value)):
                            return False, f"Arg '{key}' matches denied pattern"

        # Path checks
        if args:
            path = args.get("file_path") or args.get("path") or args.get("cwd")
            if path:
                if not self._check_path(path):
                    return False, f"Path '{path}' is not allowed"

        # Command checks
        if tool_name == "bash" and args:
            cmd = args.get("command", "")
            if not self._check_command(cmd):
                return False, f"Command not allowed"

        # URL checks
        if args:
            url = args.get("url") or args.get("href")
            if url and not self._check_url(url):
                return False, f"URL '{url}' is not allowed"

        return True, "OK"

    def _check_url(self, url: str) -> bool:
        """Check if a URL is allowed by the allowlist/denylist."""
        import re

        # Check denied URLs first
        for pattern in self.denied_urls:
            if re.search(pattern, url):
                return False

        # If allowed_urls specified, URL must match one
        if self.allowed_urls:
            for pattern in self.allowed_urls:
                if re.search(pattern, url):
                    return True
            return False

        return True

    def _check_path(self, path: str) -> bool:
        """Check if a file path is allowed."""
        import re

        # Check denied paths first
        for pattern in self.denied_paths:
            if re.search(pattern, path):
                return False

        # If allowed_paths specified, path must match one
        if self.allowed_paths:
            for pattern in self.allowed_paths:
                if re.search(pattern, path):
                    return True
            return False

        return True

    def _check_command(self, command: str) -> bool:
        """Check if a bash command is allowed."""
        import re

        # Check denied commands
        for pattern in self.denied_commands:
            if re.search(pattern, command):
                return False

        # Dangerous command patterns
        dangerous = [
            r"\brm\s+-rf\s+/",      # rm -rf /
            r"\bmkfs\b",             # mkfs
            r"\bdd\s+if=",          # dd
            r">\s*/dev/sd",          # Write to raw devices
            r"\bchmod\s+777",       # chmod 777
            r"\bcurl\b.*\|\s*bash",  # curl | bash
        ]

        if self.mode != PermissionMode.ADMIN:
            for pattern in dangerous:
                if re.search(pattern, command):
                    return False

        # If allowed_commands specified, command must match
        if self.allowed_commands:
            for pattern in self.allowed_commands:
                if re.search(pattern, command):
                    return True
            return False

        return True


class SecurityCheckpoint:
    """Manages security checkpoints for reversible operations."""

    def __init__(self):
        self.checkpoints: List[Dict[str, Any]] = []

    async def create(self, name: str, context_id: str = "") -> Dict:
        """Create a security checkpoint before risky operations."""
        from python.helpers.git_checkpoint import create_checkpoint
        result = create_checkpoint(f"security-{name}")
        checkpoint = {
            "name": name,
            "context_id": context_id,
            "git_result": result,
        }
        self.checkpoints.append(checkpoint)
        return checkpoint

    async def restore(self, name: str) -> Dict:
        """Restore to a security checkpoint."""
        from python.helpers.git_checkpoint import restore_checkpoint
        return restore_checkpoint(f"security-{name}")

    def list_checkpoints(self) -> List[Dict]:
        return self.checkpoints


class SecretsProtection:
    """Protects secrets from leaking through tool outputs."""

    def __init__(self):
        self._secret_patterns: Set[str] = set()

    def register_secret(self, value: str):
        """Register a secret value to be masked."""
        if value and len(value) > 3:
            self._secret_patterns.add(value)

    def mask(self, text: str) -> str:
        """Mask any registered secrets in the text."""
        result = text
        for secret in self._secret_patterns:
            if secret in result:
                result = result.replace(secret, "***REDACTED***")
        return result

    def scan_for_secrets(self, text: str) -> List[str]:
        """Scan text for potential secret patterns."""
        import re
        findings = []
        patterns = [
            (r'(?i)(api[_-]?key|apikey)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})', "API key"),
            (r'(?i)(password|passwd|pwd)\s*[=:]\s*["\']?(\S{8,})', "Password"),
            (r'(?i)(secret|token)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})', "Secret/Token"),
            (r'(?i)(aws_access_key_id)\s*[=:]\s*["\']?(AKIA[a-zA-Z0-9]{16})', "AWS key"),
            (r'-----BEGIN (RSA |EC |DSA )?PRIVATE KEY-----', "Private key"),
        ]
        for pattern, label in patterns:
            if re.search(pattern, text):
                findings.append(label)
        return findings


# Default instances
_default_policy = PermissionPolicy()
_checkpoint_manager = SecurityCheckpoint()
_secrets_protection = SecretsProtection()


def get_policy() -> PermissionPolicy:
    return _default_policy


def set_policy(policy: PermissionPolicy):
    global _default_policy
    _default_policy = policy


def get_checkpoint_manager() -> SecurityCheckpoint:
    return _checkpoint_manager


def get_secrets_protection() -> SecretsProtection:
    return _secrets_protection
