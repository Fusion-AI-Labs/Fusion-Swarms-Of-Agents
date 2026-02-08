"""
Format Booster — builds tier-appropriate few-shot examples to inject into
the agent prompt before the LLM call.

For native-tier models this returns nothing (zero overhead).
For weaker models it returns 1-3 examples of the exact JSON format the
agent loop expects.

This module implements Phase 1 (Core Cortex Hardening) of the Cortex
system. It provides tier-aware injection of tool call format examples
to improve JSON compliance for weaker models.

Attributes
----------
EXAMPLE_RESPONSE : str
    Example JSON response for the "response" tool.
EXAMPLE_CODE_EXECUTION : str
    Example JSON response for the "code_execution" tool.
EXAMPLE_DELEGATION : str
    Example JSON response for the "call_subordinate" tool.
FORMAT_REMINDER : str
    Critical format reminder string for translated tier models.
ALL_EXAMPLES : list[str]
    List of all three example formats.
"""

import logging
from typing import TYPE_CHECKING

from python.helpers.cortex.registry import get_registry, Tier

if TYPE_CHECKING:
    from agent import Agent

logger = logging.getLogger("ModelCortex")

# --- Few-shot example bank ---
# These demonstrate the exact {tool_name, tool_args} format.

EXAMPLE_RESPONSE = """\
Example — using the "response" tool to reply to the user:
```json
{
    "thoughts": "The user asked me a question. I will answer directly.",
    "tool_name": "response",
    "tool_args": {
        "text": "Hello! How can I help you today?"
    }
}
```"""

EXAMPLE_CODE_EXECUTION = """\
Example — using the "code_execution" tool to run a shell command:
```json
{
    "thoughts": "I need to list files in the current directory.",
    "tool_name": "code_execution",
    "tool_args": {
        "runtime": "terminal",
        "code": "ls -la"
    }
}
```"""

EXAMPLE_DELEGATION = """\
Example — using the "call_subordinate" tool to delegate a subtask:
```json
{
    "thoughts": "This subtask needs a specialist. I will delegate.",
    "tool_name": "call_subordinate",
    "tool_args": {
        "message": "Please research the latest Python 3.14 changes.",
        "reset": "true"
    }
}
```"""

FORMAT_REMINDER = """\
CRITICAL FORMAT REMINDER: You MUST respond with ONLY a valid JSON object.
The JSON must contain "tool_name" and "tool_args" keys.
Do NOT output plain text, markdown, or Python code — ONLY JSON.
"""

ALL_EXAMPLES = [EXAMPLE_RESPONSE, EXAMPLE_CODE_EXECUTION, EXAMPLE_DELEGATION]


def build_fewshot_injection(agent: "Agent", iteration: int) -> str:
    """
    Build the few-shot injection string based on the model's tier.

    Returns empty string for native-tier models (zero overhead).

    Parameters
    ----------
    agent : Agent
        The agent instance containing configuration.
    iteration : int
        Current iteration count for tier-based logic.

    Returns
    -------
    str
        Few-shot injection string or empty string for native tier.
    """
    try:
        model_name = agent.config.chat_model.name
        registry = get_registry()
        profile = registry.get_profile(model_name)
        tier = profile.tier

        if tier == "native":
            return ""

        if tier == "unknown":
            # Light touch: 1 example, only first 3 iterations
            if iteration > 3:
                return ""
            return _wrap([EXAMPLE_RESPONSE])

        if tier == "assisted":
            # 2-3 examples every iteration
            examples = ALL_EXAMPLES[:2] if iteration < 5 else ALL_EXAMPLES
            return _wrap(examples)

        # translated / hopeless — full injection every time
        return _wrap(ALL_EXAMPLES, include_reminder=True)

    except Exception as e:
        logger.debug(f"Format booster error (non-fatal): {e}")
        return ""


def should_translate(agent: "Agent") -> bool:
    """
    Check if the model needs translation assistance.

    Parameters
    ----------
    agent : Agent
        The agent instance containing configuration.

    Returns
    -------
    bool
        True if model tier is translated or hopeless.
    """
    try:
        model_name = agent.config.chat_model.name
        registry = get_registry()
        tier = registry.get_tier(model_name)
        return tier in ("translated", "hopeless")
    except Exception:
        return False


def _wrap(examples: list[str], include_reminder: bool = False) -> str:
    """
    Wrap examples into formatted injection string.

    Parameters
    ----------
    examples : list[str]
        List of example strings to include.
    include_reminder : bool, optional
        Whether to append FORMAT_REMINDER string.

    Returns
    -------
    str
        Formatted injection string with examples and optional reminder.
    """
    parts = ["\n# Tool Call Format Examples\n"]
    parts.extend(examples)
    if include_reminder:
        parts.append(FORMAT_REMINDER)
    return "\n\n".join(parts)
