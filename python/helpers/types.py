"""
Shared types to break circular imports between agent.py and tool.py
"""
from __future__ import annotations

from abc import abstractmethod
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Coroutine, Dict, Literal, TYPE_CHECKING
from enum import Enum

# We need these for type hints but importing them directly can cause issues
# Use TYPE_CHECKING to avoid circular imports at runtime
if TYPE_CHECKING:
    import models
    from python.helpers import history
    from python.helpers.log import Log
else:
    # Runtime imports - we'll import these lazily or use string annotations
    import models
    from python.helpers import history


@dataclass
class Response:
    """Tool response class - defined here to avoid circular import"""
    message: str
    break_loop: bool
    additional: dict[str, Any] | None = None


@dataclass
class AgentConfig:
    chat_model: models.ModelConfig
    utility_model: models.ModelConfig
    embeddings_model: models.ModelConfig
    browser_model: models.ModelConfig
    mcp_servers: str
    profile: str = ""
    memory_subdir: str = ""
    knowledge_subdirs: list[str] = field(default_factory=lambda: ["default", "custom"])
    browser_http_headers: dict[str, str] = field(default_factory=dict)
    code_exec_ssh_enabled: bool = True
    code_exec_ssh_addr: str = "localhost"
    code_exec_ssh_port: int = 55022
    code_exec_ssh_user: str = "root"
    code_exec_ssh_pass: str = ""
    additional: Dict[str, Any] = field(default_factory=dict)


@dataclass
class UserMessage:
    message: str
    attachments: list[str] = field(default_factory=list[str])
    system_message: list[str] = field(default_factory=list[str])


class LoopData:
    def __init__(self, **kwargs):
        self.iteration = -1
        self.misformat_retries = 0
        self.system = []
        self.user_message: history.Message | None = None
        self.history_output: list[history.OutputMessage] = []
        self.extras_temporary: OrderedDict[str, history.MessageContent] = OrderedDict()
        self.extras_persistent: OrderedDict[str, history.MessageContent] = OrderedDict()
        self.last_response = ""
        self.params_temporary: dict = {}
        self.params_persistent: dict = {}
        self.current_tool = None

        for key, value in kwargs.items():
            setattr(self, key, value)


class AgentContextType(Enum):
    USER = "user"
    TASK = "task"
    BACKGROUND = "background"
