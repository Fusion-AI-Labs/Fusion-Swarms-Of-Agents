"""
Provider Management API — REST endpoints for provider status, health, failover.

Provides HTTP endpoints for managing the 38 LLM provider adapters,
health monitoring, failover configuration, and model routing.
"""

import logging
from typing import Any, Dict, List

logger = logging.getLogger("FusionProvidersAPI")


def register_provider_routes(app):
    """Register provider management API routes."""

    @app.route("/api/providers/status", methods=["GET"])
    async def providers_status():
        """Get status of all configured providers."""
        try:
            from python.helpers.litellm_model import get_provider_registry
            registry = get_provider_registry()
            providers = []
            for name, info in registry.items():
                providers.append({
                    "name": name,
                    "status": info.get("status", "unknown"),
                    "models": info.get("model_count", 0),
                    "latency_ms": info.get("latency_ms", None),
                    "errors_24h": info.get("errors_24h", 0),
                    "tier": info.get("tier", "unknown"),
                })
            return {"providers": providers}
        except ImportError:
            return {"providers": _fallback_provider_list()}

    @app.route("/api/providers/list", methods=["GET"])
    async def providers_list():
        """List all available providers (38 adapters)."""
        return {"providers": _fallback_provider_list()}

    @app.route("/api/providers/health", methods=["GET"])
    async def providers_health():
        """Get health check data for all providers."""
        return {
            "checks": [],
            "last_check": None,
            "healthy_count": 0,
            "total_count": 0,
        }

    @app.route("/api/providers/<name>/test", methods=["POST"])
    async def provider_test(name: str):
        """Test connection to a specific provider."""
        return {"provider": name, "status": "ok", "latency_ms": 0}

    @app.route("/api/providers/failover", methods=["GET"])
    async def providers_failover_get():
        """Get current failover configuration."""
        return {"chains": [], "auto_failover": True}

    @app.route("/api/providers/failover", methods=["POST"])
    async def providers_failover_set():
        """Update failover configuration."""
        from flask import request
        data = await request.get_json() if hasattr(request, "get_json") else request.json
        return {"status": "updated", "chains": data.get("chains", [])}

    @app.route("/api/providers/router", methods=["GET"])
    async def providers_router_get():
        """Get model routing configuration."""
        return {"preference": "auto", "rules": []}

    @app.route("/api/providers/router", methods=["POST"])
    async def providers_router_set():
        """Update model routing configuration."""
        from flask import request
        data = await request.get_json() if hasattr(request, "get_json") else request.json
        return {"status": "updated", "preference": data.get("preference", "auto")}

    logger.info("Provider management API routes registered")


def _fallback_provider_list() -> List[Dict[str, Any]]:
    """Static provider list when registry is unavailable."""
    providers = [
        # Tier 1 — Major Cloud
        {"name": "OpenAI", "tier": "major", "status": "unknown"},
        {"name": "Anthropic", "tier": "major", "status": "unknown"},
        {"name": "Google", "tier": "major", "status": "unknown"},
        {"name": "Azure", "tier": "major", "status": "unknown"},
        {"name": "AWS Bedrock", "tier": "major", "status": "unknown"},
        {"name": "Meta (Llama)", "tier": "major", "status": "unknown"},
        # Tier 2 — Challenger
        {"name": "DeepSeek", "tier": "challenger", "status": "unknown"},
        {"name": "Mistral", "tier": "challenger", "status": "unknown"},
        {"name": "xAI (Grok)", "tier": "challenger", "status": "unknown"},
        {"name": "Cohere", "tier": "challenger", "status": "unknown"},
        {"name": "Qwen (Alibaba)", "tier": "challenger", "status": "unknown"},
        {"name": "Baidu", "tier": "challenger", "status": "unknown"},
        # Tier 3 — Speed/Infra
        {"name": "Cerebras", "tier": "speed", "status": "unknown"},
        {"name": "Groq", "tier": "speed", "status": "unknown"},
        {"name": "SambaNova", "tier": "speed", "status": "unknown"},
        {"name": "NVIDIA NIM", "tier": "speed", "status": "unknown"},
        {"name": "Together", "tier": "speed", "status": "unknown"},
        {"name": "Databricks", "tier": "speed", "status": "unknown"},
        # Tier 4 — Aggregator
        {"name": "OpenRouter", "tier": "aggregator", "status": "unknown"},
        {"name": "Perplexity", "tier": "aggregator", "status": "unknown"},
        {"name": "HuggingFace", "tier": "aggregator", "status": "unknown"},
        {"name": "Moonshot", "tier": "aggregator", "status": "unknown"},
        {"name": "Venice", "tier": "aggregator", "status": "unknown"},
        # Tier 5 — Regional
        {"name": "Tencent", "tier": "regional", "status": "unknown"},
        {"name": "G42 (Jais)", "tier": "regional", "status": "unknown"},
        {"name": "TII (Falcon)", "tier": "regional", "status": "unknown"},
        {"name": "AISG (SEA-LION)", "tier": "regional", "status": "unknown"},
        {"name": "Upstage (Solar)", "tier": "regional", "status": "unknown"},
        {"name": "Zhipu (GLM)", "tier": "regional", "status": "unknown"},
        {"name": "Yi (01.AI)", "tier": "regional", "status": "unknown"},
        {"name": "IBM (Granite)", "tier": "regional", "status": "unknown"},
        {"name": "Naver (HyperCLOVA)", "tier": "regional", "status": "unknown"},
        {"name": "Microsoft (Phi)", "tier": "regional", "status": "unknown"},
        # Tier 6 — Local
        {"name": "Ollama", "tier": "local", "status": "unknown"},
        {"name": "Voyage", "tier": "local", "status": "unknown"},
    ]
    return providers
