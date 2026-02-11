"""
Fusion Swarms Subagent Framework.

Provides specialized agent profiles that can be spawned by the main agent
for focused tasks like verification, code review, exploration, browser automation,
and visual UI design powered by Qwen3-VL.
"""

# Import all subagents to register them
from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent
from python.subagents.verifier import Verifier
from python.subagents.explorer import Explorer
from python.subagents.code_reviewer import CodeReviewer
from python.subagents.browser_subagent import BrowserSubagent
from python.subagents.browser_verifier import BrowserVerifier
from python.subagents.visual_ui_designer import VisualUIDesignerSubagent

# Registry of available subagents
AVAILABLE_SUBAGENTS = {
    "verifier": Verifier,
    "explorer": Explorer,
    "code_reviewer": CodeReviewer,
    "browser": BrowserSubagent,
    "browser_verifier": BrowserVerifier,
    "visual_ui_designer": VisualUIDesignerSubagent,
}

__all__ = [
    "BaseSubagent",
    "SubagentResult",
    "register_subagent",
    "Verifier",
    "Explorer",
    "CodeReviewer",
    "BrowserSubagent",
    "BrowserVerifier",
    "VisualUIDesignerSubagent",
    "AVAILABLE_SUBAGENTS",
]
