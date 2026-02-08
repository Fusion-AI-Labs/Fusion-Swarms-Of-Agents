"""
Response Translator — uses the utility model (cheap/fast) to extract the
intended tool call from a malformed LLM response.

Called by agent.py's process_tools() when json_parse_dirty() fails and the
model is in translated/hopeless tier.

Cost: ~300 input tokens per call, <$0.001, 200-500ms.
Hard timeout: 5 seconds — falls through to existing misformat handling on failure.

This module implements Phase 1 (Core Cortex Hardening) of the Cortex
system. It provides fallback translation for malformed JSON responses
from lower-tier models using a utility model to extract valid tool calls.

Attributes
----------
_TRANSLATOR_PROMPT : Optional[str]
    Lazy-loaded system prompt for the translator model.
"""

import asyncio
import logging
from typing import Any, Dict, Optional, TYPE_CHECKING

from python.helpers import extract_tools, files
from python.helpers.cortex.registry import get_registry

if TYPE_CHECKING:
    from agent import Agent

logger = logging.getLogger("ModelCortex")

_TRANSLATOR_PROMPT: Optional[str] = None


def _get_translator_prompt() -> str:
    """
    Lazy-load the translator system prompt.

    Returns
    -------
    str
        System prompt for extracting tool calls from malformed responses.
    """
    global _TRANSLATOR_PROMPT
    if _TRANSLATOR_PROMPT is None:
        try:
            path = files.get_abs_path("prompts/cortex.translator.sys.md")
            with open(path, "r") as f:
                _TRANSLATOR_PROMPT = f.read()
        except Exception:
            _TRANSLATOR_PROMPT = (
                "Extract the tool call from the following LLM response. "
                "Return ONLY a JSON object with 'tool_name' and 'tool_args' keys."
            )
    return _TRANSLATOR_PROMPT


async def translate_response(agent: "Agent", raw_response: str) -> Optional[Dict[str, Any]]:
    """
    Attempt to translate a malformed response into a valid tool call.

    Uses the agent's utility model with a 5-second timeout.
    Returns a dict with tool_name/tool_args, or None on failure.

    Parameters
    ----------
    agent : Agent
        The agent instance making the call.
    raw_response : str
        Malformed LLM response to translate.

    Returns
    -------
    Optional[Dict[str, Any]]
        Valid tool call dict with tool_name/tool_args, or None on failure.
    """
    try:
        # Truncate to save tokens on the utility model call
        truncated = raw_response[:2000]

        system_prompt = _get_translator_prompt()
        user_message = f"Raw LLM response to translate:\n\n{truncated}"

        # 5-second hard timeout
        response = await asyncio.wait_for(
            agent.call_utility_model(
                system=system_prompt,
                message=user_message,
                background=True,  # don't block UI with rate limiter
            ),
            timeout=5.0,
        )

        if not response:
            return None

        # Parse the utility model's output with the same parser
        result = extract_tools.json_parse_dirty(response)

        if result and result.get("tool_name"):
            model_name = agent.config.chat_model.name
            logger.info(
                f"Cortex translator rescued tool call for {model_name}: "
                f"{result['tool_name']}"
            )
            return result

        return None

    except asyncio.TimeoutError:
        logger.debug("Cortex translator timed out (5s)")
        return None
    except Exception as e:
        logger.debug(f"Cortex translator error (non-fatal): {e}")
        return None
