"""
Ollama MCP Tools — Exposes ollama_list and ollama_call as MCP-style functions.

These can be called from the swarm orchestrator or registered as MCP tools
for agent use.
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionMCPHub.Ollama")

try:
    import aiohttp
except ImportError:
    aiohttp = None

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "120"))


async def ollama_list() -> Dict[str, Any]:
    """Query Ollama /api/tags and return model list with metadata.

    Returns:
        {"models": [{"name": ..., "size": ..., "parameter_size": ..., "family": ..., ...}]}
    """
    if aiohttp is None:
        return {"error": "aiohttp not installed", "models": []}

    url = f"{OLLAMA_HOST}/api/tags"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    return {"error": f"Ollama returned {resp.status}: {text}", "models": []}
                data = await resp.json()
    except aiohttp.ClientConnectorError:
        return {"error": f"Cannot connect to Ollama at {OLLAMA_HOST}", "models": []}
    except Exception as e:
        return {"error": str(e), "models": []}

    raw_models = data.get("models", [])
    models = []
    for m in raw_models:
        details = m.get("details", {})
        models.append({
            "name": m.get("name", ""),
            "model": m.get("model", m.get("name", "")),
            "size": m.get("size", 0),
            "parameter_size": details.get("parameter_size", ""),
            "family": details.get("family", ""),
            "quantization_level": details.get("quantization_level", ""),
            "format": details.get("format", ""),
            "modified_at": m.get("modified_at", ""),
            "is_cloud": ":cloud" in m.get("name", "") or "cloud" in m.get("name", "").lower(),
        })

    return {"models": models, "count": len(models)}


async def ollama_call(
    model: str,
    prompt: str,
    system: str = "",
    temperature: float = 0.7,
    max_tokens: int = 4096,
    stream: bool = False,
) -> Dict[str, Any]:
    """Send a prompt to a specific Ollama model and return the response.

    Args:
        model: Ollama model name (e.g. "llama3.2:latest").
        prompt: The user prompt.
        system: Optional system prompt.
        temperature: Sampling temperature.
        max_tokens: Max output tokens.
        stream: Whether to stream (not supported here, always returns full response).

    Returns:
        {"response": "...", "model": "...", "total_duration": ..., "eval_count": ...}
    """
    if aiohttp is None:
        return {"error": "aiohttp not installed", "response": ""}

    url = f"{OLLAMA_HOST}/api/generate"
    payload: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }
    if system:
        payload["system"] = system

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=OLLAMA_TIMEOUT),
            ) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    return {"error": f"Ollama returned {resp.status}: {text}", "response": ""}
                data = await resp.json()
    except aiohttp.ClientConnectorError:
        return {"error": f"Cannot connect to Ollama at {OLLAMA_HOST}", "response": ""}
    except Exception as e:
        return {"error": str(e), "response": ""}

    return {
        "response": data.get("response", ""),
        "model": data.get("model", model),
        "total_duration": data.get("total_duration", 0),
        "eval_count": data.get("eval_count", 0),
        "done": data.get("done", True),
    }


# -- MCP Tool definitions for registry --

OLLAMA_MCP_TOOLS = [
    {
        "name": "ollama_list",
        "description": "List all available Ollama models with metadata (size, family, parameter count).",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "ollama_call",
        "description": "Send a prompt to a specific Ollama model and get the response.",
        "input_schema": {
            "type": "object",
            "properties": {
                "model": {"type": "string", "description": "Ollama model name"},
                "prompt": {"type": "string", "description": "The prompt to send"},
                "system": {"type": "string", "description": "Optional system prompt", "default": ""},
                "temperature": {"type": "number", "description": "Sampling temperature", "default": 0.7},
                "max_tokens": {"type": "integer", "description": "Max output tokens", "default": 4096},
            },
            "required": ["model", "prompt"],
        },
    },
]


def register_ollama_mcp():
    """Register Ollama tools in the MCP Hub registry."""
    try:
        from python.mcp_hub.registry import MCPHubRegistry
        MCPHubRegistry.register_server(
            name="ollama-mcp",
            namespace="ollama",
            endpoint=OLLAMA_HOST,
            tools=OLLAMA_MCP_TOOLS,
            metadata={
                "description": "Ollama local model provider — list and call models.",
                "type": "builtin",
            },
        )
        logger.info("Ollama MCP tools registered in hub")
    except Exception as e:
        logger.warning(f"Failed to register Ollama MCP tools: {e}")
