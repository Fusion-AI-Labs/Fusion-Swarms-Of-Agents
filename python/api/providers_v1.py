"""
Provider Management API — REST endpoints for provider status, health, failover.

Provides HTTP endpoints for managing the 38 LLM provider adapters,
health monitoring, failover configuration, and model routing.
"""

import logging
import time
from typing import Any, Dict, List

logger = logging.getLogger("FusionProvidersAPI")


def register_provider_routes(app):
    """Register provider management API routes."""
    from flask import jsonify, request

    @app.route("/api/providers/status", methods=["GET"])
    async def providers_status():
        """Get status of all configured providers with real data from MCP bridge."""
        try:
            from python.mcp_hub.provider_mcp_bridge import list_all_providers
            from python.helpers.settings import get_settings

            settings = get_settings()
            enabled = settings.get("enabled_providers", [])

            result = await list_all_providers()
            providers_raw = result.get("providers", [])

            providers = []
            for info in providers_raw:
                name = info.get("name", "")
                providers.append({
                    "name": name,
                    "id": name,
                    "status": "ok" if info.get("has_api_key") else "no_key",
                    "has_api_key": info.get("has_api_key", False),
                    "model_count": info.get("model_count", 0),
                    "models": info.get("models", []),
                    "enabled": name in enabled,
                    "tier": _get_tier(name),
                })
            return jsonify({"providers": providers})
        except Exception as e:
            logger.error("providers_status error: %s", e)
            return jsonify({"providers": _fallback_provider_list(), "error": str(e)})

    @app.route("/api/providers/list", methods=["GET"])
    async def providers_list():
        """List all available providers (38 adapters)."""
        try:
            from python.mcp_hub.provider_mcp_bridge import list_all_providers
            result = await list_all_providers()
            return jsonify({"providers": result.get("providers", [])})
        except Exception:
            return jsonify({"providers": _fallback_provider_list()})

    @app.route("/api/providers/health", methods=["GET"])
    async def providers_health():
        """Get real health check data for all providers with API keys."""
        try:
            from python.mcp_hub.provider_mcp_bridge import list_all_providers, provider_health
            from python.helpers.settings import get_settings

            settings = get_settings()
            enabled = settings.get("enabled_providers", [])

            discovery = await list_all_providers()
            all_providers = discovery.get("providers", [])

            checks = []
            for prov in all_providers:
                name = prov.get("name", "")
                if not name or name not in enabled:
                    continue

                has_key = prov.get("has_api_key", False)
                if not has_key and name != "ollama":
                    checks.append({
                        "name": name,
                        "status": "no_key",
                        "message": "No API key configured",
                        "latency_ms": None,
                        "checked_at": _iso_now(),
                    })
                    continue

                t0 = time.time()
                try:
                    result = await provider_health(name)
                    latency = round((time.time() - t0) * 1000)
                    checks.append({
                        "name": name,
                        "status": result.get("status", "unknown"),
                        "message": result.get("error", "Responding normally") if result.get("status") == "error" else "Responding normally",
                        "latency_ms": latency,
                        "checked_at": _iso_now(),
                    })
                except Exception as e:
                    latency = round((time.time() - t0) * 1000)
                    checks.append({
                        "name": name,
                        "status": "error",
                        "message": str(e),
                        "latency_ms": latency,
                        "checked_at": _iso_now(),
                    })

            healthy = sum(1 for c in checks if c["status"] in ("ok", "healthy", "connected"))
            return jsonify({
                "checks": checks,
                "last_check": _iso_now(),
                "healthy_count": healthy,
                "total_count": len(checks),
            })
        except Exception as e:
            logger.error("providers_health error: %s", e)
            return jsonify({
                "checks": [],
                "last_check": None,
                "healthy_count": 0,
                "total_count": 0,
                "error": str(e),
            })

    @app.route("/api/providers/<name>/test", methods=["POST"])
    async def provider_test(name: str):
        """Test connection to a specific provider with a real call."""
        import asyncio

        try:
            from python.mcp_hub.provider_mcp_bridge import (
                list_all_providers,
                provider_call,
                _check_api_key,
            )

            # Check API key first
            if name != "ollama" and not _check_api_key(name):
                return jsonify({
                    "provider": name,
                    "status": "error",
                    "error": f"No API key configured for {name}. Add one in your .env file.",
                    "latency_ms": 0,
                }), 200

            # Find a default model for this provider
            discovery = await list_all_providers()
            default_model = None
            for prov in discovery.get("providers", []):
                if prov.get("name") == name:
                    models = prov.get("models", [])
                    if models:
                        default_model = models[0] if isinstance(models[0], str) else models[0].get("name", "")
                    break

            # Fallback to known defaults per provider when no model discovered
            if not default_model:
                default_model = _DEFAULT_TEST_MODELS.get(name)

            if not default_model:
                return jsonify({
                    "provider": name,
                    "status": "error",
                    "error": f"No models found for {name}. Check API key and provider configuration.",
                    "latency_ms": 0,
                }), 200

            t0 = time.time()
            try:
                result = await asyncio.wait_for(
                    provider_call(
                        provider_name=name,
                        model=default_model,
                        prompt="Respond with OK",
                        system="",
                        temperature=0,
                        max_tokens=5,
                    ),
                    timeout=30.0,
                )
            except asyncio.TimeoutError:
                latency = round((time.time() - t0) * 1000)
                return jsonify({
                    "provider": name,
                    "status": "error",
                    "error": f"Timeout after {latency}ms — provider did not respond within 30s",
                    "latency_ms": latency,
                })
            latency = round((time.time() - t0) * 1000)

            if result.get("error"):
                return jsonify({
                    "provider": name,
                    "status": "error",
                    "error": result["error"],
                    "latency_ms": latency,
                    "model_used": default_model,
                })

            return jsonify({
                "provider": name,
                "status": "ok",
                "latency_ms": latency,
                "response": (result.get("response", "")[:100]),
                "model_used": result.get("model", default_model),
            })
        except Exception as e:
            return jsonify({
                "provider": name,
                "status": "error",
                "error": str(e),
                "latency_ms": 0,
            })

    @app.route("/api/providers/<name>/toggle", methods=["POST"])
    async def provider_toggle(name: str):
        """Toggle a provider on/off in enabled_providers setting."""
        try:
            from python.helpers.settings import get_settings, set_settings_delta

            settings = get_settings()
            enabled = list(settings.get("enabled_providers", []))

            if name in enabled:
                enabled.remove(name)
                new_state = False
            else:
                enabled.append(name)
                new_state = True

            set_settings_delta({"enabled_providers": enabled}, apply=False)

            return jsonify({
                "provider": name,
                "enabled": new_state,
                "enabled_providers": enabled,
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/providers/<name>/install-model", methods=["POST"])
    async def provider_install_model(name: str):
        """Install/pull a model for a provider.

        Body: {"model": "model-name"}
        - Ollama: HTTP POST to localhost:11434/api/pull
        - HuggingFace: instructions for huggingface_hub download
        - Cloud providers: no install needed
        """
        import asyncio

        data = request.get_json(force=True)
        model_name = data.get("model", "")
        if not model_name:
            return jsonify({"error": "model is required"}), 400

        # Cloud providers — no install needed
        cloud_providers = {
            "openai", "anthropic", "google", "azure", "bedrock", "deepseek",
            "mistral", "groq", "cohere", "openrouter", "perplexity", "cerebras",
            "nvidia", "together", "sambanova", "xai", "qwen", "meta",
            "venice", "databricks", "moonshot", "tencent", "upstage",
            "microsoft", "kimi", "voyage", "yi", "zai", "zai_coding",
        }
        if name in cloud_providers:
            return jsonify({
                "provider": name,
                "model": model_name,
                "status": "cloud",
                "message": "Cloud-hosted model — no local install needed.",
            })

        # Ollama: pull model
        if name == "ollama":
            try:
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        "http://localhost:11434/api/pull",
                        json={"name": model_name, "stream": False},
                        timeout=aiohttp.ClientTimeout(total=600),
                    ) as resp:
                        if resp.status == 200:
                            result = await resp.json()
                            return jsonify({
                                "provider": name,
                                "model": model_name,
                                "status": "ok",
                                "message": f"Model '{model_name}' pulled successfully.",
                                "details": result,
                            })
                        else:
                            text = await resp.text()
                            return jsonify({
                                "provider": name,
                                "model": model_name,
                                "status": "error",
                                "message": f"Ollama pull failed: {text}",
                            }), 500
            except Exception as e:
                return jsonify({
                    "provider": name,
                    "model": model_name,
                    "status": "error",
                    "message": f"Failed to reach Ollama: {e}",
                }), 500

        # HuggingFace: provide download instructions
        if name == "huggingface":
            return jsonify({
                "provider": name,
                "model": model_name,
                "status": "instructions",
                "message": f"To download '{model_name}' locally, run:\n"
                           f"  pip install huggingface_hub\n"
                           f"  huggingface-cli download {model_name}\n"
                           f"Or use: from huggingface_hub import snapshot_download; snapshot_download('{model_name}')",
            })

        # LM Studio: also local
        if name == "lm_studio":
            return jsonify({
                "provider": name,
                "model": model_name,
                "status": "instructions",
                "message": f"Open LM Studio and search for '{model_name}' in the model browser to download.",
            })

        return jsonify({
            "provider": name,
            "model": model_name,
            "status": "unsupported",
            "message": f"Model installation not supported for provider '{name}'.",
        })

    @app.route("/api/providers/<name>/models", methods=["GET"])
    async def provider_models(name: str):
        """Get real model list for a specific provider via MCP bridge."""
        try:
            from python.mcp_hub.provider_mcp_bridge import provider_list
            result = await provider_list(name)
            return jsonify(result)
        except Exception as e:
            return jsonify({"error": str(e), "models": []}), 500

    @app.route("/api/providers/failover", methods=["GET"])
    async def providers_failover_get():
        """Get current failover configuration from settings."""
        from python.helpers.settings import get_settings
        settings = get_settings()
        failover = settings.get("provider_failover", {"chains": [], "auto_failover": True})
        return jsonify(failover)

    @app.route("/api/providers/failover", methods=["POST"])
    async def providers_failover_set():
        """Update failover configuration and persist to settings."""
        from python.helpers.settings import set_settings_delta
        data = request.get_json(force=True)
        failover = {
            "chains": data.get("chains", []),
            "auto_failover": data.get("auto_failover", True),
        }
        set_settings_delta({"provider_failover": failover}, apply=False)
        return jsonify({"status": "updated", **failover})

    @app.route("/api/providers/router", methods=["GET"])
    async def providers_router_get():
        """Get model routing configuration from settings."""
        from python.helpers.settings import get_settings
        settings = get_settings()
        router = settings.get("provider_router", {"preference": "auto", "rules": []})
        return jsonify(router)

    @app.route("/api/providers/router", methods=["POST"])
    async def providers_router_set():
        """Update model routing configuration and persist to settings."""
        from python.helpers.settings import set_settings_delta
        data = request.get_json(force=True)
        router = {
            "preference": data.get("preference", "auto"),
            "rules": data.get("rules", []),
        }
        set_settings_delta({"provider_router": router}, apply=False)
        return jsonify({"status": "updated", **router})

    @app.route("/api/providers/all-models", methods=["GET"])
    async def providers_all_models():
        """Return auto-detected models from all providers with API keys.

        Proxies /providers/mcp/v1/all-models for the frontend.
        Returns { providers: { "openai": [{name, ...}], ... } }
        """
        try:
            from python.mcp_hub.provider_mcp_bridge import list_all_providers, provider_list

            discovery = await list_all_providers()
            all_providers = discovery.get("providers", [])

            result = {}
            for prov in all_providers:
                name = prov.get("name", "")
                if not name:
                    continue
                has_key = prov.get("has_api_key", False)
                if not has_key and name != "ollama":
                    # Still include static model list if available
                    static_models = prov.get("models", [])
                    if static_models:
                        result[name] = [
                            {"name": m, "source": "static"} if isinstance(m, str) else {**m, "source": "static"}
                            for m in static_models
                        ]
                    continue
                try:
                    models_resp = await provider_list(name)
                    models = models_resp.get("models", [])
                    if models:
                        result[name] = [
                            {
                                "name": m.get("id", m.get("name", str(m))) if isinstance(m, dict) else str(m),
                                "source": "live",
                                **(m if isinstance(m, dict) else {}),
                            }
                            for m in models
                        ]
                except Exception as e:
                    logger.warning("all-models: failed for %s: %s", name, e)

            return jsonify({"providers": result})
        except Exception as e:
            return jsonify({"providers": {}, "error": str(e)}), 500

    @app.route("/api/providers/urls", methods=["GET"])
    async def providers_urls():
        """Return real URLs for each provider: website, API key, docs, models, pricing."""
        return jsonify({"providers": _PROVIDER_URLS})

    logger.info("Provider management API routes registered")


def _iso_now() -> str:
    """Return current UTC time as ISO string."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


# Fallback test models when provider has no models discovered via API
_DEFAULT_TEST_MODELS: Dict[str, str] = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-20241022",
    "google": "gemini-2.0-flash",
    "azure": "gpt-4o-mini",
    "deepseek": "deepseek-chat",
    "mistral": "mistral-small-latest",
    "groq": "llama-3.1-8b-instant",
    "cohere": "command-r",
    "xai": "grok-2",
    "openrouter": "openrouter/auto",
    "perplexity": "sonar-small-online",
    "together": "meta-llama/Llama-3-8b-chat-hf",
    "cerebras": "llama3.1-8b",
    "nvidia": "meta/llama-3.1-8b-instruct",
    "sambanova": "Meta-Llama-3.1-8B-Instruct",
    "ollama": "llama3.2",
    "qwen": "qwen-turbo",
    "venice": "llama-3.3-70b",
    "databricks": "databricks-meta-llama-3-1-70b-instruct",
    "meta": "llama3.2-3b",
}


_TIER_MAP = {
    "openai": "major", "anthropic": "major", "google": "major",
    "azure": "major", "bedrock": "major", "meta": "major",
    "deepseek": "challenger", "mistral": "challenger", "xai": "challenger",
    "cohere": "challenger", "qwen": "challenger",
    "cerebras": "speed", "groq": "speed", "sambanova": "speed",
    "nvidia": "speed", "together": "speed", "databricks": "speed",
    "openrouter": "aggregator", "perplexity": "aggregator",
    "huggingface": "aggregator", "moonshot": "aggregator", "venice": "aggregator",
    "tencent": "regional", "upstage": "regional", "yi": "regional",
    "microsoft": "regional", "kimi": "regional",
    "ollama": "local", "lm_studio": "local", "voyage": "local",
}


def _get_tier(name: str) -> str:
    return _TIER_MAP.get(name, "other")


def _fallback_provider_list() -> List[Dict[str, Any]]:
    """Static provider list when registry is unavailable."""
    providers = [
        {"name": "OpenAI", "id": "openai", "tier": "major", "status": "unknown"},
        {"name": "Anthropic", "id": "anthropic", "tier": "major", "status": "unknown"},
        {"name": "Google", "id": "google", "tier": "major", "status": "unknown"},
        {"name": "Azure", "id": "azure", "tier": "major", "status": "unknown"},
        {"name": "AWS Bedrock", "id": "bedrock", "tier": "major", "status": "unknown"},
        {"name": "Meta (Llama)", "id": "meta", "tier": "major", "status": "unknown"},
        {"name": "DeepSeek", "id": "deepseek", "tier": "challenger", "status": "unknown"},
        {"name": "Mistral", "id": "mistral", "tier": "challenger", "status": "unknown"},
        {"name": "xAI (Grok)", "id": "xai", "tier": "challenger", "status": "unknown"},
        {"name": "Cohere", "id": "cohere", "tier": "challenger", "status": "unknown"},
        {"name": "Groq", "id": "groq", "tier": "speed", "status": "unknown"},
        {"name": "Cerebras", "id": "cerebras", "tier": "speed", "status": "unknown"},
        {"name": "Together", "id": "together", "tier": "speed", "status": "unknown"},
        {"name": "OpenRouter", "id": "openrouter", "tier": "aggregator", "status": "unknown"},
        {"name": "Perplexity", "id": "perplexity", "tier": "aggregator", "status": "unknown"},
        {"name": "HuggingFace", "id": "huggingface", "tier": "aggregator", "status": "unknown"},
        {"name": "Ollama", "id": "ollama", "tier": "local", "status": "unknown"},
    ]
    return providers


# Real provider URLs — website, API key signup, docs, model catalog, pricing
_PROVIDER_URLS: Dict[str, Dict[str, str]] = {
    "openai": {
        "website": "https://platform.openai.com",
        "apiKey": "https://platform.openai.com/api-keys",
        "docs": "https://platform.openai.com/docs",
        "models": "https://platform.openai.com/docs/models",
        "pricing": "https://openai.com/api/pricing",
    },
    "anthropic": {
        "website": "https://console.anthropic.com",
        "apiKey": "https://console.anthropic.com/settings/keys",
        "docs": "https://docs.anthropic.com",
        "models": "https://docs.anthropic.com/en/docs/about-claude/models",
        "pricing": "https://www.anthropic.com/pricing",
    },
    "google": {
        "website": "https://ai.google.dev",
        "apiKey": "https://aistudio.google.com/apikey",
        "docs": "https://ai.google.dev/gemini-api/docs",
        "models": "https://ai.google.dev/gemini-api/docs/models/gemini",
        "pricing": "https://ai.google.dev/pricing",
    },
    "azure": {
        "website": "https://azure.microsoft.com/en-us/products/ai-services/openai-service",
        "apiKey": "https://portal.azure.com/#view/Microsoft_Azure_ProjectOxford/CognitiveServicesHub/~/OpenAI",
        "docs": "https://learn.microsoft.com/en-us/azure/ai-services/openai/",
        "models": "https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/models",
        "pricing": "https://azure.microsoft.com/en-us/pricing/details/cognitive-services/openai-service/",
    },
    "bedrock": {
        "website": "https://aws.amazon.com/bedrock/",
        "apiKey": "https://console.aws.amazon.com/iam/home#/security_credentials",
        "docs": "https://docs.aws.amazon.com/bedrock/",
        "models": "https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html",
        "pricing": "https://aws.amazon.com/bedrock/pricing/",
    },
    "deepseek": {
        "website": "https://platform.deepseek.com",
        "apiKey": "https://platform.deepseek.com/api_keys",
        "docs": "https://platform.deepseek.com/api-docs",
        "models": "https://platform.deepseek.com/api-docs/pricing",
        "pricing": "https://platform.deepseek.com/api-docs/pricing",
    },
    "mistral": {
        "website": "https://console.mistral.ai",
        "apiKey": "https://console.mistral.ai/api-keys/",
        "docs": "https://docs.mistral.ai",
        "models": "https://docs.mistral.ai/getting-started/models/models_overview/",
        "pricing": "https://mistral.ai/products/la-plateforme#pricing",
    },
    "groq": {
        "website": "https://console.groq.com",
        "apiKey": "https://console.groq.com/keys",
        "docs": "https://console.groq.com/docs",
        "models": "https://console.groq.com/docs/models",
        "pricing": "https://groq.com/pricing/",
    },
    "cohere": {
        "website": "https://dashboard.cohere.com",
        "apiKey": "https://dashboard.cohere.com/api-keys",
        "docs": "https://docs.cohere.com",
        "models": "https://docs.cohere.com/docs/models",
        "pricing": "https://cohere.com/pricing",
    },
    "xai": {
        "website": "https://console.x.ai",
        "apiKey": "https://console.x.ai/team/default/api-keys",
        "docs": "https://docs.x.ai",
        "models": "https://docs.x.ai/docs/models",
        "pricing": "https://docs.x.ai/docs/models#model-pricing",
    },
    "openrouter": {
        "website": "https://openrouter.ai",
        "apiKey": "https://openrouter.ai/settings/keys",
        "docs": "https://openrouter.ai/docs",
        "models": "https://openrouter.ai/models",
        "pricing": "https://openrouter.ai/models",
    },
    "perplexity": {
        "website": "https://www.perplexity.ai",
        "apiKey": "https://www.perplexity.ai/settings/api",
        "docs": "https://docs.perplexity.ai",
        "models": "https://docs.perplexity.ai/guides/model-cards",
        "pricing": "https://docs.perplexity.ai/guides/pricing",
    },
    "together": {
        "website": "https://api.together.xyz",
        "apiKey": "https://api.together.xyz/settings/api-keys",
        "docs": "https://docs.together.ai",
        "models": "https://docs.together.ai/docs/serverless-models",
        "pricing": "https://www.together.ai/pricing",
    },
    "cerebras": {
        "website": "https://cloud.cerebras.ai",
        "apiKey": "https://cloud.cerebras.ai/platform/api-keys",
        "docs": "https://docs.cerebras.ai",
        "models": "https://docs.cerebras.ai/api/make-a-text-completion-request",
        "pricing": "https://cerebras.ai/pricing",
    },
    "nvidia": {
        "website": "https://build.nvidia.com",
        "apiKey": "https://build.nvidia.com/explore/discover",
        "docs": "https://docs.api.nvidia.com",
        "models": "https://build.nvidia.com/explore/discover",
        "pricing": "https://www.nvidia.com/en-us/ai/#referencelinks",
    },
    "sambanova": {
        "website": "https://cloud.sambanova.ai",
        "apiKey": "https://cloud.sambanova.ai/apis",
        "docs": "https://docs.sambanova.ai",
        "models": "https://docs.sambanova.ai/cloud/docs/supported-models",
        "pricing": "https://sambanova.ai/pricing",
    },
    "huggingface": {
        "website": "https://huggingface.co",
        "apiKey": "https://huggingface.co/settings/tokens",
        "docs": "https://huggingface.co/docs/api-inference",
        "models": "https://huggingface.co/models",
        "pricing": "https://huggingface.co/pricing",
    },
    "ollama": {
        "website": "https://ollama.com",
        "apiKey": "",
        "docs": "https://github.com/ollama/ollama/blob/main/docs/api.md",
        "models": "https://ollama.com/library",
        "pricing": "",
    },
    "databricks": {
        "website": "https://www.databricks.com",
        "apiKey": "https://docs.databricks.com/en/dev-tools/auth/pat.html",
        "docs": "https://docs.databricks.com/en/machine-learning/model-serving/",
        "models": "https://docs.databricks.com/en/machine-learning/model-serving/",
        "pricing": "https://www.databricks.com/product/pricing",
    },
    "meta": {
        "website": "https://www.llama.com",
        "apiKey": "https://www.llama.com/docs/getting-started/",
        "docs": "https://www.llama.com/docs/overview/",
        "models": "https://www.llama.com/docs/overview/",
        "pricing": "",
    },
    "qwen": {
        "website": "https://dashscope.aliyun.com",
        "apiKey": "https://dashscope.console.aliyun.com/apiKey",
        "docs": "https://help.aliyun.com/zh/model-studio/developer-reference/",
        "models": "https://help.aliyun.com/zh/model-studio/getting-started/models",
        "pricing": "https://help.aliyun.com/zh/model-studio/billing/",
    },
    "venice": {
        "website": "https://venice.ai",
        "apiKey": "https://venice.ai/settings/api",
        "docs": "https://docs.venice.ai",
        "models": "https://docs.venice.ai/api-reference/models-list",
        "pricing": "https://venice.ai/pricing",
    },
    "moonshot": {
        "website": "https://platform.moonshot.cn",
        "apiKey": "https://platform.moonshot.cn/console/api-keys",
        "docs": "https://platform.moonshot.cn/docs",
        "models": "https://platform.moonshot.cn/docs/intro",
        "pricing": "https://platform.moonshot.cn/docs/pricing",
    },
    "kimi": {
        "website": "https://platform.moonshot.cn",
        "apiKey": "https://platform.moonshot.cn/console/api-keys",
        "docs": "https://platform.moonshot.cn/docs",
        "models": "https://platform.moonshot.cn/docs/intro",
        "pricing": "https://platform.moonshot.cn/docs/pricing",
    },
    "yi": {
        "website": "https://platform.lingyiwanwu.com",
        "apiKey": "https://platform.lingyiwanwu.com/apikeys",
        "docs": "https://platform.lingyiwanwu.com/docs",
        "models": "https://platform.lingyiwanwu.com/docs",
        "pricing": "https://platform.lingyiwanwu.com/docs",
    },
    "upstage": {
        "website": "https://console.upstage.ai",
        "apiKey": "https://console.upstage.ai/api-keys",
        "docs": "https://developers.upstage.ai/docs/getting-started/quick-start",
        "models": "https://developers.upstage.ai/docs/getting-started/models",
        "pricing": "https://www.upstage.ai/pricing",
    },
    "tencent": {
        "website": "https://cloud.tencent.com/product/hunyuan",
        "apiKey": "https://console.cloud.tencent.com/cam/capi",
        "docs": "https://cloud.tencent.com/document/product/1729",
        "models": "https://cloud.tencent.com/document/product/1729",
        "pricing": "https://cloud.tencent.com/product/hunyuan/pricing",
    },
    "voyage": {
        "website": "https://www.voyageai.com",
        "apiKey": "https://dash.voyageai.com/api-keys",
        "docs": "https://docs.voyageai.com",
        "models": "https://docs.voyageai.com/docs/embeddings",
        "pricing": "https://www.voyageai.com/pricing",
    },
    "microsoft": {
        "website": "https://ai.azure.com",
        "apiKey": "https://ai.azure.com",
        "docs": "https://learn.microsoft.com/en-us/azure/ai-studio/",
        "models": "https://ai.azure.com/explore/models",
        "pricing": "https://azure.microsoft.com/en-us/pricing/",
    },
    "lm_studio": {
        "website": "https://lmstudio.ai",
        "apiKey": "",
        "docs": "https://lmstudio.ai/docs",
        "models": "https://lmstudio.ai",
        "pricing": "",
    },
    "github_copilot": {
        "website": "https://github.com/features/copilot",
        "apiKey": "https://github.com/settings/copilot",
        "docs": "https://docs.github.com/en/copilot",
        "models": "https://docs.github.com/en/copilot/using-github-copilot/using-extensions-to-integrate-external-tools-with-copilot-chat",
        "pricing": "https://github.com/features/copilot/plans",
    },
    "cometapi": {
        "website": "https://www.cometapi.com",
        "apiKey": "https://www.cometapi.com",
        "docs": "https://www.cometapi.com",
        "models": "https://www.cometapi.com",
        "pricing": "https://www.cometapi.com",
    },
    "zai": {
        "website": "https://open.bigmodel.cn",
        "apiKey": "https://open.bigmodel.cn/usercenter/apikeys",
        "docs": "https://open.bigmodel.cn/dev/howuse/introduction",
        "models": "https://open.bigmodel.cn/dev/howuse/model",
        "pricing": "https://open.bigmodel.cn/pricing",
    },
    "zai_coding": {
        "website": "https://open.bigmodel.cn",
        "apiKey": "https://open.bigmodel.cn/usercenter/apikeys",
        "docs": "https://open.bigmodel.cn/dev/howuse/introduction",
        "models": "https://open.bigmodel.cn/dev/howuse/model",
        "pricing": "https://open.bigmodel.cn/pricing",
    },
    "a0_venice": {
        "website": "https://venice.ai",
        "apiKey": "https://venice.ai/settings/api",
        "docs": "https://docs.venice.ai",
        "models": "https://docs.venice.ai/api-reference/models-list",
        "pricing": "https://venice.ai/pricing",
    },
    "other": {
        "website": "",
        "apiKey": "",
        "docs": "",
        "models": "",
        "pricing": "",
    },
}
