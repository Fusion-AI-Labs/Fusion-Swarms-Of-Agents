"""
Base Subagent - Foundation for all specialized subagents.

Provides common lifecycle management, tool access, and result formatting
for specialized subagent implementations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import logging
import uuid
from datetime import datetime, timezone

logger = logging.getLogger("FusionSubagent")


@dataclass
class SubagentResult:
    """Structured result from a subagent execution."""
    success: bool
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)
    issues: List[Dict[str, Any]] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    execution_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_text(self) -> str:
        """Format result as readable text for the parent agent."""
        lines = [f"## {self.summary}"]
        if self.issues:
            lines.append(f"\n### Issues Found ({len(self.issues)})")
            for issue in self.issues:
                severity = issue.get("severity", "info")
                msg = issue.get("message", "")
                location = issue.get("location", "")
                lines.append(f"- [{severity.upper()}] {msg}")
                if location:
                    lines.append(f"  Location: {location}")
        if self.suggestions:
            lines.append("\n### Suggestions")
            for s in self.suggestions:
                lines.append(f"- {s}")
        if self.details:
            lines.append("\n### Details")
            for k, v in self.details.items():
                lines.append(f"- {k}: {v}")
        return "\n".join(lines)


@dataclass
class AgentResourceLimits:
    """Resource limits for agent isolation."""
    max_memory_mb: int = 512
    max_cpu_seconds: int = 300
    max_file_ops: int = 1000
    max_network_requests: int = 100
    allowed_tools: List[str] = field(default_factory=list)  # Empty = all allowed
    denied_tools: List[str] = field(default_factory=list)
    allowed_paths: List[str] = field(default_factory=list)  # Empty = all allowed
    denied_paths: List[str] = field(default_factory=list)
    network_allowed: bool = True
    sandbox_enabled: bool = False


class BaseSubagent(ABC):
    """
    Base class for specialized subagents.

    Subagents are focused task executors that can be spawned by the main agent.
    Each subagent has a specific role and set of capabilities.
    """

    def __init__(self, agent=None, config: Dict[str, Any] = None):
        self.agent = agent  # Parent agent reference
        self.config = config or {}
        self.execution_id = str(uuid.uuid4())[:8]
        self.resource_limits = AgentResourceLimits(
            **(config.get("resource_limits", {}) if config else {})
        )
        self._op_counts: Dict[str, int] = {"file_ops": 0, "network_requests": 0}

    @property
    @abstractmethod
    def name(self) -> str:
        """Subagent display name."""
        pass

    @property
    @abstractmethod
    def role(self) -> str:
        """Short role description."""
        pass

    @property
    def tools(self) -> List[str]:
        """List of tools this subagent can use."""
        return []

    @abstractmethod
    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Execute the subagent's primary task."""
        pass

    def log(self, message: str, level: str = "info"):
        """Log a message from this subagent."""
        log_fn = getattr(logger, level, logger.info)
        log_fn(f"[{self.name}:{self.execution_id}] {message}")

    def _check_tool_permission(self, tool_name: str) -> tuple:
        """Check if this agent is allowed to use a tool. Returns (allowed, reason)."""
        limits = self.resource_limits

        # Check denied tools
        if tool_name in limits.denied_tools:
            return False, f"Tool '{tool_name}' denied for this agent"

        # Check allowed tools (if specified, only those are permitted)
        if limits.allowed_tools and tool_name not in limits.allowed_tools:
            return False, f"Tool '{tool_name}' not in allowed list"

        # Check operation counters
        if tool_name in ("file_read", "file_write", "file_edit", "glob", "grep_content"):
            if self._op_counts["file_ops"] >= limits.max_file_ops:
                return False, "File operation limit reached"
            self._op_counts["file_ops"] += 1

        if tool_name in ("browser", "fetch", "http_request"):
            if not limits.network_allowed:
                return False, "Network access denied for this agent"
            if self._op_counts["network_requests"] >= limits.max_network_requests:
                return False, "Network request limit reached"
            self._op_counts["network_requests"] += 1

        return True, "OK"

    async def _run_tool(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """Run a tool through the Rust bridge with permission checks."""
        # Check isolation permissions
        allowed, reason = self._check_tool_permission(tool_name)
        if not allowed:
            self.log(f"Tool blocked: {reason}", level="warning")
            return {"error": reason}

        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            if not bridge.is_connected:
                await bridge.connect()

            method = getattr(bridge, tool_name, None)
            if method:
                return await method(**kwargs)
            return {"error": f"Unknown tool: {tool_name}"}
        except Exception as e:
            return {"error": str(e)}


# Registry of available subagent types
_REGISTRY: Dict[str, type] = {}


def register_subagent(cls: type):
    """Decorator to register a subagent type."""
    if hasattr(cls, "name") and isinstance(cls.name, property):
        # Use a temporary instance to get the name
        try:
            name = cls.__dict__.get("_registry_name", cls.__name__.lower())
        except Exception:
            name = cls.__name__.lower()
    else:
        name = cls.__name__.lower()
    _REGISTRY[name] = cls
    return cls


def get_subagent(name: str, agent=None, config: Dict = None) -> Optional[BaseSubagent]:
    """Get a subagent by name."""
    cls = _REGISTRY.get(name.lower())
    if cls:
        return cls(agent=agent, config=config)
    return None


def list_subagents() -> List[Dict[str, str]]:
    """List all registered subagent types."""
    result = []
    for name, cls in _REGISTRY.items():
        try:
            instance = cls()
            result.append({"name": name, "role": instance.role})
        except Exception:
            result.append({"name": name, "role": "unknown"})
    return result
