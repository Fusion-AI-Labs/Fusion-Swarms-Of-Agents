"""
Provider MCP Bridge API V1 — REST endpoints at /providers/mcp/v1/*.

Exposes the universal provider bridge so the UI and agents can:
- List all providers and their models
- Call any provider's model
- Check provider health
"""

import logging
import time
from typing import Any

logger = logging.getLogger("FusionAPI.ProviderMCP")

# In-memory cache for the all-models endpoint (60-second TTL)
_all_models_cache = {"data": None, "ts": 0}
_ALL_MODELS_TTL = 60


def register_provider_mcp_routes(app: Any):
    """Register provider MCP bridge REST API routes."""
    from flask import jsonify, request

    @app.route("/providers/mcp/v1/list", methods=["GET"])
    async def provider_mcp_list_all():
        """List all discovered LLM provider adapters."""
        from python.mcp_hub.provider_mcp_bridge import list_all_providers
        result = await list_all_providers()
        return jsonify(result)

    @app.route("/providers/mcp/v1/<provider_name>/models", methods=["GET"])
    async def provider_mcp_list_models(provider_name: str):
        """List models for a specific provider."""
        from python.mcp_hub.provider_mcp_bridge import provider_list
        result = await provider_list(provider_name)
        if result.get("error"):
            return jsonify(result), 404
        return jsonify(result)

    @app.route("/providers/mcp/v1/<provider_name>/call", methods=["POST"])
    async def provider_mcp_call(provider_name: str):
        """Call a specific provider model."""
        from python.mcp_hub.provider_mcp_bridge import provider_call

        data = request.get_json(force=True)
        model = data.get("model", "")
        prompt = data.get("prompt", "")
        system = data.get("system", "")
        temperature = data.get("temperature", 0.7)
        max_tokens = data.get("max_tokens", 4096)

        if not model or not prompt:
            return jsonify({"error": "model and prompt are required"}), 400

        result = await provider_call(
            provider_name=provider_name,
            model=model,
            prompt=prompt,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if result.get("error"):
            return jsonify(result), 500
        return jsonify(result)

    @app.route("/providers/mcp/v1/<provider_name>/health", methods=["GET"])
    async def provider_mcp_health(provider_name: str):
        """Health check a specific provider."""
        from python.mcp_hub.provider_mcp_bridge import provider_health
        result = await provider_health(provider_name)
        return jsonify(result)

    @app.route("/providers/mcp/v1/call", methods=["POST"])
    async def provider_mcp_call_any():
        """Call any provider — provider specified in body."""
        from python.mcp_hub.provider_mcp_bridge import call_any_provider

        data = request.get_json(force=True)
        provider_name = data.get("provider", "")
        model = data.get("model", "")
        prompt = data.get("prompt", "")
        system = data.get("system", "")
        temperature = data.get("temperature", 0.7)
        max_tokens = data.get("max_tokens", 4096)

        if not provider_name or not model or not prompt:
            return jsonify({"error": "provider, model, and prompt are required"}), 400

        result = await call_any_provider(
            provider_name=provider_name,
            model=model,
            prompt=prompt,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if result.get("error"):
            return jsonify(result), 500
        return jsonify(result)

    @app.route("/providers/mcp/v1/all-models", methods=["GET"])
    async def provider_mcp_all_models():
        """Return models from ALL provider adapters (excluding ollama).

        Uses a 60-second in-memory cache to avoid repeated API hits.
        Response format: { providers: { "openai": [{name, ...}], ... } }
        """
        global _all_models_cache

        now = time.time()
        if _all_models_cache["data"] is not None and (now - _all_models_cache["ts"]) < _ALL_MODELS_TTL:
            return jsonify(_all_models_cache["data"])

        from python.mcp_hub.provider_mcp_bridge import list_all_providers, provider_list

        try:
            discovery = await list_all_providers()
            all_providers = discovery.get("providers", [])
        except Exception as e:
            logger.error("all-models: failed to discover providers: %s", e)
            return jsonify({"providers": {}, "error": str(e)}), 500

        result = {}
        for prov in all_providers:
            name = prov.get("name", "")
            # Skip ollama — already shown in left column of model selector
            if not name or name == "ollama":
                continue
            # Only query providers that have an API key configured
            if not prov.get("has_api_key", False):
                # Still include static model list if available
                static_models = prov.get("models", [])
                if static_models:
                    result[name] = [{"name": m} if isinstance(m, str) else m for m in static_models]
                continue
            try:
                models_resp = await provider_list(name)
                models = models_resp.get("models", [])
                if models:
                    result[name] = [
                        {"name": m.get("name", m.get("id", str(m)))} if isinstance(m, dict) else {"name": str(m)}
                        for m in models
                    ]
            except Exception as e:
                logger.warning("all-models: failed to list models for %s: %s", name, e)

        payload = {"providers": result}
        _all_models_cache = {"data": payload, "ts": time.time()}
        return jsonify(payload)
