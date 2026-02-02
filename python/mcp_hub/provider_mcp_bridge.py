"""
Universal Provider MCP Bridge — Auto-generates MCP tools for ALL provider adapters.

Scans python/providers/*_adapter.py, instantiates each provider, and exposes
{provider}_list and {provider}_call MCP tools via the MCPHubRegistry.

This replaces the need for individual MCP server files per provider.
"""

import importlib
import inspect
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

logger = logging.getLogger("FusionMCPHub.ProviderBridge")

# Cache of instantiated providers
_provider_instances: Dict[str, Any] = {}
_provider_classes: Dict[str, Type] = {}


def _discover_providers() -> Dict[str, Type]:
    """Scan python/providers/*_adapter.py and return {name: ProviderClass}."""
    if _provider_classes:
        return _provider_classes

    from python.providers.base import BaseProvider

    providers_dir = Path(__file__).parent.parent / "providers"
    if not providers_dir.exists():
        logger.warning(f"Providers directory not found: {providers_dir}")
        return {}

    for filepath in sorted(providers_dir.glob("*_adapter.py")):
        module_name = f"python.providers.{filepath.stem}"
        try:
            mod = importlib.import_module(module_name)
        except Exception as e:
            logger.debug(f"Failed to import {module_name}: {e}")
            continue

        for attr_name, cls in inspect.getmembers(mod, inspect.isclass):
            if (
                cls is not BaseProvider
                and issubclass(cls, BaseProvider)
                and not inspect.isabstract(cls)
            ):
                # Derive provider name from class or module
                provider_name = getattr(cls, "name", None)
                if not provider_name:
                    # e.g. "openai_adapter" -> "openai"
                    provider_name = filepath.stem.replace("_adapter", "")
                _provider_classes[provider_name] = cls
                break  # one provider per file

    logger.info(f"Discovered {len(_provider_classes)} provider adapters: {', '.join(sorted(_provider_classes.keys()))}")
    return _provider_classes


def _get_provider_instance(provider_name: str, check_enabled: bool = False) -> Any:
    """Lazily instantiate and cache a provider.

    Args:
        provider_name: The provider to instantiate.
        check_enabled: If True, also verify the provider is in enabled_providers
                       from settings. Used by routing/call paths.
    """
    if check_enabled:
        try:
            from python.helpers.settings import get_settings
            settings = get_settings()
            enabled = settings.get("enabled_providers", [])
            if enabled and provider_name not in enabled:
                logger.debug(f"Provider {provider_name} is disabled in settings")
                return None
        except Exception:
            pass  # settings not available, allow anyway

    if provider_name in _provider_instances:
        return _provider_instances[provider_name]

    providers = _discover_providers()
    cls = providers.get(provider_name)
    if cls is None:
        return None

    try:
        instance = cls()
        _provider_instances[provider_name] = instance
        return instance
    except Exception as e:
        logger.warning(f"Failed to instantiate provider {provider_name}: {e}")
        return None


# ---------------------------------------------------------------------------
# Universal MCP tool functions
# ---------------------------------------------------------------------------

async def provider_list(provider_name: str) -> Dict[str, Any]:
    """List models for a specific provider.

    Returns:
        {"provider": str, "models": [...], "capabilities": {...}, "status": {...}}
    """
    instance = _get_provider_instance(provider_name)
    if instance is None:
        return {"error": f"Provider '{provider_name}' not found or failed to load", "models": []}

    try:
        # Prefer live model listing (queries actual API) over static MODEL_CAPS
        if hasattr(instance, 'list_models_live'):
            models = await instance.list_models_live()
        else:
            models = instance.list_models()
            if isinstance(models, list):
                pass
            else:
                import asyncio
                if asyncio.iscoroutine(models):
                    models = await models
    except Exception as e:
        logger.debug(f"list_models failed for {provider_name}: {e}")
        models = []

    caps = None
    try:
        caps = instance.get_capabilities()
        caps = {
            "text_generation": caps.text_generation,
            "streaming": caps.streaming,
            "tool_calling": caps.tool_calling,
            "vision": caps.vision,
            "audio_input": caps.audio_input,
            "image_generation": caps.image_generation,
            "embeddings": caps.embeddings,
            "json_mode": caps.json_mode,
            "max_context": caps.max_context,
        }
    except Exception:
        caps = {}

    status = {}
    try:
        status = instance.get_status()
    except Exception:
        status = {"name": provider_name, "status": "unknown"}

    return {
        "provider": provider_name,
        "models": models if isinstance(models, list) else [],
        "capabilities": caps,
        "status": status,
        "count": len(models) if isinstance(models, list) else 0,
    }


async def provider_call(
    provider_name: str,
    model: str,
    prompt: str,
    system: str = "",
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> Dict[str, Any]:
    """Call a specific provider's model with a prompt.

    Returns:
        {"response": str, "model": str, "provider": str, "usage": {...}, "latency_ms": float}
    """
    from python.providers.base import GenerationConfig, UnifiedMessage

    instance = _get_provider_instance(provider_name)
    if instance is None:
        return {"error": f"Provider '{provider_name}' not found or failed to load", "response": ""}

    messages = []
    if system:
        messages.append(UnifiedMessage(role="system", content=system))
    messages.append(UnifiedMessage(role="user", content=prompt))

    config = GenerationConfig(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    try:
        response = await instance.generate(messages, config)
        return {
            "response": response.text,
            "model": response.model or model,
            "provider": provider_name,
            "usage": response.usage,
            "latency_ms": response.latency_ms,
            "finish_reason": response.finish_reason,
        }
    except Exception as e:
        logger.error(f"Provider call failed for {provider_name}/{model}: {e}")
        return {"error": str(e), "response": ""}


async def provider_health(provider_name: str) -> Dict[str, Any]:
    """Check health of a specific provider."""
    instance = _get_provider_instance(provider_name)
    if instance is None:
        return {"error": f"Provider '{provider_name}' not found", "status": "unavailable"}

    try:
        status = await instance.health_check()
        return {"provider": provider_name, "status": status.value}
    except Exception as e:
        return {"provider": provider_name, "status": "error", "error": str(e)}


async def list_all_providers() -> Dict[str, Any]:
    """List all discovered provider adapters and their availability."""
    providers = _discover_providers()
    result = []
    for name, cls in sorted(providers.items()):
        entry = {
            "name": name,
            "class": cls.__name__,
            "has_api_key": _check_api_key(name),
        }
        # Get model count without instantiating if possible
        if hasattr(cls, "MODEL_CAPS"):
            entry["model_count"] = len(cls.MODEL_CAPS)
            entry["models"] = list(cls.MODEL_CAPS.keys())
        else:
            entry["model_count"] = 0
            entry["models"] = []
        result.append(entry)

    return {"providers": result, "count": len(result)}


def _check_api_key(provider_name: str) -> bool:
    """Check if an API key environment variable is set for a provider."""
    env_map = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": ["GOOGLE_API_KEY", "GEMINI_API_KEY"],
        "groq": "GROQ_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
        "mistral": "MISTRAL_API_KEY",
        "cohere": "COHERE_API_KEY",
        "perplexity": "PERPLEXITY_API_KEY",
        "xai": "XAI_API_KEY",
        "together": "TOGETHER_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
        "cerebras": "CEREBRAS_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
        "huggingface": ["HUGGINGFACE_API_KEY", "HF_TOKEN"],
        "aws": ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"],
        "microsoft": "AZURE_OPENAI_API_KEY",
        "databricks": "DATABRICKS_TOKEN",
        "sambanova": "SAMBANOVA_API_KEY",
        "ibm": "IBM_API_KEY",
        "moonshot": "MOONSHOT_API_KEY",
        "qwen": "DASHSCOPE_API_KEY",
        "zhipu": "ZHIPU_API_KEY",
        "baidu": "BAIDU_API_KEY",
        "tencent": "TENCENT_SECRET_ID",
        "venice": "VENICE_API_KEY",
        "voyage": "VOYAGE_API_KEY",
        "upstage": "UPSTAGE_API_KEY",
        "naver": "NAVER_API_KEY",
        "yi": "YI_API_KEY",
        "tii": "TII_API_KEY",
        "g42": "G42_API_KEY",
        "aisg": "AISG_API_KEY",
        "ollama": None,  # No API key needed
        "meta": "META_API_KEY",
    }
    keys = env_map.get(provider_name, f"{provider_name.upper()}_API_KEY")
    if keys is None:
        return True  # No key needed (e.g. Ollama)
    if isinstance(keys, str):
        keys = [keys]
    return any(os.environ.get(k, "") for k in keys)


# ---------------------------------------------------------------------------
# MCP Tool definitions (generic for all providers)
# ---------------------------------------------------------------------------

PROVIDER_BRIDGE_MCP_TOOLS = [
    {
        "name": "provider_list_all",
        "description": "List all available LLM provider adapters with model counts and API key status.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "provider_list_models",
        "description": "List models for a specific LLM provider (openai, anthropic, google, groq, deepseek, mistral, etc.).",
        "input_schema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider name (e.g. 'openai', 'anthropic', 'google')"},
            },
            "required": ["provider"],
        },
    },
    {
        "name": "provider_call",
        "description": "Send a prompt to any LLM provider's model and get a response. Supports all 30+ providers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider name (e.g. 'openai', 'anthropic', 'google', 'groq')"},
                "model": {"type": "string", "description": "Model name (e.g. 'gpt-4.1-mini', 'claude-haiku-3-5-20241022')"},
                "prompt": {"type": "string", "description": "The prompt to send"},
                "system": {"type": "string", "description": "Optional system prompt", "default": ""},
                "temperature": {"type": "number", "description": "Sampling temperature", "default": 0.7},
                "max_tokens": {"type": "integer", "description": "Max output tokens", "default": 4096},
            },
            "required": ["provider", "model", "prompt"],
        },
    },
    {
        "name": "provider_health",
        "description": "Check health/connectivity of a specific LLM provider.",
        "input_schema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider name to health-check"},
            },
            "required": ["provider"],
        },
    },
]


def register_provider_bridge_mcp():
    """Register the universal provider bridge as an MCP server in the hub."""
    try:
        from python.mcp_hub.registry import MCPHubRegistry

        # Register the universal bridge
        MCPHubRegistry.register_server(
            name="provider-bridge",
            namespace="provider",
            endpoint="builtin://provider-bridge",
            tools=PROVIDER_BRIDGE_MCP_TOOLS,
            metadata={
                "description": "Universal LLM provider bridge — call any of 30+ providers via MCP tools.",
                "type": "builtin",
                "provider_count": len(_discover_providers()),
            },
        )
        logger.info("Provider bridge MCP tools registered in hub")

        # Also register per-provider MCP servers for discovery
        _register_per_provider_tools()

    except Exception as e:
        logger.warning(f"Failed to register provider bridge MCP tools: {e}")


def _register_per_provider_tools():
    """Register individual MCP tool entries for each discovered provider."""
    from python.mcp_hub.registry import MCPHubRegistry
    providers = _discover_providers()

    for provider_name, cls in providers.items():
        # Skip ollama — it has its own dedicated MCP server
        if provider_name == "ollama":
            continue

        models_list = list(cls.MODEL_CAPS.keys()) if hasattr(cls, "MODEL_CAPS") else []
        model_str = ", ".join(models_list[:5])
        if len(models_list) > 5:
            model_str += f" (+{len(models_list) - 5} more)"

        tools = [
            {
                "name": f"{provider_name}_list",
                "description": f"List available models for {provider_name}. Known models: {model_str}",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": f"{provider_name}_call",
                "description": f"Send a prompt to a {provider_name} model and get a response.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "model": {"type": "string", "description": f"{provider_name} model name"},
                        "prompt": {"type": "string", "description": "The prompt to send"},
                        "system": {"type": "string", "description": "Optional system prompt", "default": ""},
                        "temperature": {"type": "number", "default": 0.7},
                        "max_tokens": {"type": "integer", "default": 4096},
                    },
                    "required": ["model", "prompt"],
                },
            },
        ]

        has_key = _check_api_key(provider_name)
        MCPHubRegistry.register_server(
            name=f"{provider_name}-mcp",
            namespace=provider_name,
            endpoint=f"builtin://provider-bridge/{provider_name}",
            tools=tools,
            metadata={
                "description": f"{provider_name.title()} LLM provider — {'configured' if has_key else 'API key missing'}.",
                "type": "provider-bridge",
                "has_api_key": has_key,
                "model_count": len(models_list),
            },
        )

    logger.info(f"Registered {len(providers) - 1} per-provider MCP tool sets")


# ---------------------------------------------------------------------------
# Convenience wrapper for swarm workers
# ---------------------------------------------------------------------------

async def call_any_provider(
    provider_name: str,
    model: str,
    prompt: str,
    system: str = "",
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> Dict[str, Any]:
    """Convenience wrapper used by swarm workers to call any provider.

    This is the single entry point the swarm executor uses.
    """
    # For ollama, delegate to the dedicated ollama_call
    if provider_name == "ollama":
        from python.mcp_hub.ollama_mcp_server import ollama_call
        return await ollama_call(
            model=model, prompt=prompt, system=system,
            temperature=temperature, max_tokens=max_tokens,
        )

    return await provider_call(
        provider_name=provider_name,
        model=model,
        prompt=prompt,
        system=system,
        temperature=temperature,
        max_tokens=max_tokens,
    )
