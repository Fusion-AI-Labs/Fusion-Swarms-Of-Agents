"""
Provider Usage API — Real-time balance & usage data from all AI providers.

Fetches actual balance/usage from providers that support it via API,
and shows local tracking + dashboard links for providers that don't.
"""

import logging
import os
import time
import asyncio
from typing import Any, Dict

logger = logging.getLogger("FusionProviderUsageAPI")

# Cache: provider -> {data, fetched_at}
_usage_cache: Dict[str, Dict[str, Any]] = {}
_CACHE_TTL = 300  # 5 minutes

# Provider configurations
_PROVIDERS = {
    "anthropic": {
        "name": "Anthropic / Claude",
        "icon": "neurology",
        "color": "#D4A574",
        "env_key": "ANTHROPIC_API_KEY",
        "has_api": True,
        "dashboard_url": "https://console.anthropic.com/settings/billing",
        "models": ["claude-sonnet-4", "claude-haiku-3-5", "claude-opus-4-5"],
    },
    "openai": {
        "name": "OpenAI",
        "icon": "auto_awesome",
        "color": "#10A37F",
        "env_key": "OPENAI_API_KEY",
        "has_api": True,
        "dashboard_url": "https://platform.openai.com/usage",
        "models": ["gpt-4.1", "gpt-5.1-codex", "o1", "gpt-4.1-nano"],
    },
    "deepseek": {
        "name": "DeepSeek",
        "icon": "explore",
        "color": "#4A90D9",
        "env_key": "DEEPSEEK_API_KEY",
        "has_api": True,
        "dashboard_url": "https://platform.deepseek.com/usage",
        "models": ["deepseek-chat", "deepseek-reasoner"],
    },
    "moonshot": {
        "name": "Moonshot / Kimi",
        "icon": "dark_mode",
        "color": "#6C5CE7",
        "env_key": "MOONSHOT_API_KEY",
        "has_api": False,
        "dashboard_url": "https://platform.moonshot.ai/console/account",
        "models": ["kimi-k2.5", "kimi-k2-thinking"],
    },
    "xai": {
        "name": "xAI / Grok",
        "icon": "bolt",
        "color": "#1DA1F2",
        "env_key": "XAI_API_KEY",
        "has_api": False,
        "dashboard_url": "https://console.x.ai/",
        "models": ["grok-4-1-fast-reasoning", "grok-code-fast-1"],
    },
    "venice": {
        "name": "Venice AI",
        "icon": "waves",
        "color": "#FF6B6B",
        "env_key": "VENICE_API_KEY",
        "has_api": True,
        "dashboard_url": "https://venice.ai/settings/billing",
        "models": ["venice-uncensored", "qwen3-coder-480b"],
    },
    "zai": {
        "name": "ZAI / Zhipu (GLM)",
        "icon": "psychology",
        "color": "#00D4AA",
        "env_key": "ZAI_API_KEY",
        "has_api": False,
        "dashboard_url": "https://open.bigmodel.cn/console/overview",
        "models": ["glm-4.7", "glm-4.5-air"],
    },
    "openrouter": {
        "name": "OpenRouter",
        "icon": "route",
        "color": "#FF9500",
        "env_key": "OPENROUTER_API_KEY",
        "has_api": True,
        "dashboard_url": "https://openrouter.ai/settings/credits",
        "models": ["auto"],
    },
    "ollama": {
        "name": "Ollama (Local + Cloud)",
        "icon": "memory",
        "color": "#FFFFFF",
        "env_key": "OLLAMA_API_KEY",
        "has_api": True,
        "dashboard_url": None,
        "models": ["deepseek-r1:70b", "qwen2.5-coder:32b", "kimi-k2.5:cloud"],
    },
}


async def _fetch_deepseek_balance(api_key: str) -> dict:
    """Fetch DeepSeek balance via their documented API."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.deepseek.com/user/balance",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    balances = data.get("balance_infos", [])
                    if balances:
                        b = balances[0]
                        return {
                            "status": "ok",
                            "currency": b.get("currency", "USD"),
                            "total_balance": b.get("total_balance", "0"),
                            "granted_balance": b.get("granted_balance", "0"),
                            "topped_up_balance": b.get("topped_up_balance", "0"),
                            "is_available": data.get("is_available", True),
                        }
                return {"status": "error", "error": f"HTTP {resp.status}"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


async def _fetch_openrouter_balance(api_key: str) -> dict:
    """Fetch OpenRouter credits/usage."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://openrouter.ai/api/v1/auth/key",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    d = data.get("data", {})
                    return {
                        "status": "ok",
                        "label": d.get("label", ""),
                        "usage": d.get("usage", 0),
                        "limit": d.get("limit", None),
                        "is_free_tier": d.get("is_free_tier", False),
                        "rate_limit_requests": d.get("rate_limit", {}).get("requests", 0),
                        "rate_limit_interval": d.get("rate_limit", {}).get("interval", ""),
                    }
                return {"status": "error", "error": f"HTTP {resp.status}"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


async def _fetch_anthropic_usage(api_key: str) -> dict:
    """Try to fetch Anthropic usage (requires admin key, may fail with standard key)."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.anthropic.com/v1/messages/count_tokens",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                # Just check if key is valid
                if resp.status in (200, 400, 405):
                    return {"status": "ok", "key_valid": True, "note": "Standard key — use console.anthropic.com for detailed usage"}
                elif resp.status == 401:
                    return {"status": "error", "key_valid": False, "error": "Invalid API key"}
                return {"status": "ok", "key_valid": True, "note": "API responded, key appears valid"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


async def _fetch_openai_usage(api_key: str) -> dict:
    """Fetch OpenAI billing/subscription info."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            # Try the models endpoint to validate key + get org info
            async with session.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    model_count = len(data.get("data", []))
                    return {
                        "status": "ok",
                        "key_valid": True,
                        "models_available": model_count,
                        "note": "Use platform.openai.com/usage for detailed billing",
                    }
                elif resp.status == 401:
                    return {"status": "error", "key_valid": False, "error": "Invalid API key"}
                return {"status": "ok", "key_valid": True, "note": f"HTTP {resp.status}"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


async def _fetch_venice_usage(api_key: str) -> dict:
    """Fetch Venice AI usage info."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.venice.ai/api/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    model_count = len(data.get("data", []))
                    return {"status": "ok", "key_valid": True, "models_available": model_count}
                elif resp.status == 401:
                    return {"status": "error", "key_valid": False, "error": "Invalid API key"}
                return {"status": "ok", "key_valid": True}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


async def _fetch_ollama_info() -> dict:
    """Fetch Ollama local model info."""
    import aiohttp
    try:
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{host}/api/tags",
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    models = data.get("models", [])
                    local = [m for m in models if ":cloud" not in m.get("name", "")]
                    cloud = [m for m in models if ":cloud" in m.get("name", "")]
                    total_size = sum(m.get("size", 0) for m in models)
                    return {
                        "status": "ok",
                        "total_models": len(models),
                        "local_models": len(local),
                        "cloud_models": len(cloud),
                        "total_size_gb": round(total_size / (1024**3), 1),
                        "note": "Free — local inference",
                    }
                return {"status": "error", "error": f"HTTP {resp.status}"}
    except Exception as e:
        return {"status": "error", "error": str(e)[:200]}


_FETCHERS = {
    "deepseek": _fetch_deepseek_balance,
    "openrouter": _fetch_openrouter_balance,
    "anthropic": _fetch_anthropic_usage,
    "openai": _fetch_openai_usage,
    "venice": _fetch_venice_usage,
}


async def _fetch_provider_usage(provider_id: str) -> dict:
    """Fetch usage for a single provider."""
    cfg = _PROVIDERS.get(provider_id, {})
    env_key = cfg.get("env_key", "")
    api_key = os.environ.get(env_key, "")

    base = {
        "provider_id": provider_id,
        "name": cfg.get("name", provider_id),
        "icon": cfg.get("icon", "hub"),
        "color": cfg.get("color", "#999"),
        "has_key": bool(api_key),
        "key_preview": f"{api_key[:8]}...{api_key[-4:]}" if len(api_key) > 12 else ("set" if api_key else "missing"),
        "has_api": cfg.get("has_api", False),
        "dashboard_url": cfg.get("dashboard_url"),
        "models": cfg.get("models", []),
        "fetched_at": time.time(),
    }

    if provider_id == "ollama":
        usage = await _fetch_ollama_info()
        base["usage"] = usage
        return base

    if not api_key:
        base["usage"] = {"status": "no_key", "error": "API key not configured"}
        return base

    fetcher = _FETCHERS.get(provider_id)
    if fetcher:
        usage = await fetcher(api_key)
        base["usage"] = usage
    else:
        base["usage"] = {
            "status": "no_api",
            "note": f"No usage API available. Check dashboard: {cfg.get('dashboard_url', 'N/A')}",
        }

    return base


def register_provider_usage_routes(app):
    """Register provider usage API routes."""
    from flask import jsonify, request

    @app.route("/api/providers/usage", methods=["GET"])
    def providers_usage_all():
        """Get usage data for all providers."""
        force_refresh = request.args.get("refresh", "").lower() == "true"

        results = {}
        for pid in _PROVIDERS:
            cached = _usage_cache.get(pid)
            if cached and not force_refresh and (time.time() - cached.get("fetched_at", 0) < _CACHE_TTL):
                results[pid] = cached
            else:
                # Fetch synchronously (using asyncio.run for each)
                try:
                    loop = asyncio.new_event_loop()
                    data = loop.run_until_complete(_fetch_provider_usage(pid))
                    loop.close()
                    _usage_cache[pid] = data
                    results[pid] = data
                except Exception as e:
                    results[pid] = {
                        "provider_id": pid,
                        "name": _PROVIDERS[pid].get("name", pid),
                        "usage": {"status": "error", "error": str(e)[:200]},
                        "fetched_at": time.time(),
                    }

        return jsonify({"providers": results, "count": len(results)})

    @app.route("/api/providers/usage/<provider_id>", methods=["GET"])
    def providers_usage_single(provider_id):
        """Get usage data for a single provider."""
        if provider_id not in _PROVIDERS:
            return jsonify({"error": f"Unknown provider: {provider_id}"}), 404

        force_refresh = request.args.get("refresh", "").lower() == "true"
        cached = _usage_cache.get(provider_id)
        if cached and not force_refresh and (time.time() - cached.get("fetched_at", 0) < _CACHE_TTL):
            return jsonify(cached)

        try:
            loop = asyncio.new_event_loop()
            data = loop.run_until_complete(_fetch_provider_usage(provider_id))
            loop.close()
            _usage_cache[provider_id] = data
            return jsonify(data)
        except Exception as e:
            return jsonify({"error": str(e)[:200]}), 500

    @app.route("/api/providers/usage/list", methods=["GET"])
    def providers_usage_list():
        """Quick list of all configured providers with key status."""
        result = []
        for pid, cfg in _PROVIDERS.items():
            api_key = os.environ.get(cfg.get("env_key", ""), "")
            result.append({
                "id": pid,
                "name": cfg["name"],
                "icon": cfg["icon"],
                "color": cfg["color"],
                "has_key": bool(api_key),
                "dashboard_url": cfg.get("dashboard_url"),
                "models": cfg.get("models", []),
            })
        return jsonify({"providers": result})

    logger.info("Provider usage API routes registered")
