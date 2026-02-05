"""
Provider Ranker — ranks providers by capability, manages per-provider model lists,
auto-detects Ollama models, and provides fallback chains for the CLI Monitor.

Uses the model_registry.py master catalog + live Ollama detection.
"""

import asyncio
import logging
import time
from typing import Any

import models
from python.helpers import settings as settings_module

logger = logging.getLogger("CLIMonitor.ProviderRanker")

# Lazy import to avoid circular deps
_registry = None
def _get_registry():
    global _registry
    if _registry is None:
        from python.providers import model_registry as reg
        _registry = reg
    return _registry


# Best model picks per task type for each provider
PROVIDER_BEST_MODELS = {
    "anthropic": {
        "chat": "claude-sonnet-4",
        "reasoning": "claude-opus-4-5-20251101",
        "coding": "claude-sonnet-4",
        "fast": "claude-haiku-3-5",
        "vision": "claude-opus-4-5-20251101",
    },
    "openai": {
        "chat": "gpt-4.1",
        "reasoning": "o1",
        "coding": "gpt-5.1-codex",
        "fast": "gpt-4.1-nano",
        "vision": "gpt-5.2",
    },
    "moonshot": {
        "chat": "kimi-k2.5",
        "reasoning": "kimi-k2-thinking",
        "coding": "kimi-k2.5",
        "fast": "kimi-k2-turbo-preview",
        "vision": "moonshot-v1-128k-vision-preview",
    },
    "xai": {
        "chat": "grok-4-1-fast-reasoning",
        "reasoning": "grok-4-0709",
        "coding": "grok-code-fast-1",
        "fast": "grok-3-mini",
        "vision": "grok-2-vision-1212",
    },
    "deepseek": {
        "chat": "deepseek-chat",
        "reasoning": "deepseek-reasoner",
        "coding": "deepseek-v3.2-speciale",
        "fast": "deepseek-chat",
        "vision": None,
    },
    "openrouter": {
        "chat": "auto",
        "reasoning": "auto",
        "coding": "auto",
        "fast": "auto",
        "vision": "auto",
    },
    "venice": {
        "chat": "venice-uncensored",
        "reasoning": "qwen3-235b-a22b-thinking-2507",
        "coding": "qwen3-coder-480b-a35b-instruct",
        "fast": "qwen3-4b",
        "vision": "qwen3-vl-235b-a22b",
    },
    "zai": {
        "chat": "glm-4.7",
        "reasoning": "glm-4.7",
        "coding": "glm-4.7",
        "fast": "glm-4.5-air",
        "vision": "glm-4.5",
    },
    "ollama": {
        "chat": "deepseek-r1:70b",
        "reasoning": "deepseek-r1:70b",
        "coding": "qwen2.5-coder:32b-instruct-q8_0",
        "fast": "phi3:mini",
        "vision": "gemma3:12b",
    },
}


class ProviderRanker:
    """Ranks providers, manages model lists, auto-detects Ollama models."""

    # Static ranking with benchmark scores
    RANKING = [
        {"provider": "anthropic", "tier": 1, "score": 95, "default_model": "claude-sonnet-4"},
        {"provider": "openai", "tier": 1, "score": 93, "default_model": "gpt-4.1"},
        {"provider": "moonshot", "tier": 2, "score": 88, "default_model": "kimi-k2.5"},
        {"provider": "xai", "tier": 2, "score": 85, "default_model": "grok-4-1-fast-reasoning"},
        {"provider": "deepseek", "tier": 2, "score": 84, "default_model": "deepseek-chat"},
        {"provider": "zai", "tier": 2, "score": 82, "default_model": "glm-4.7"},
        {"provider": "openrouter", "tier": 3, "score": 80, "default_model": "auto"},
        {"provider": "venice", "tier": 3, "score": 75, "default_model": "venice-uncensored"},
        {"provider": "ollama", "tier": 4, "score": 60, "default_model": "deepseek-r1:70b"},
    ]

    def __init__(self):
        self._ollama_models_cache: list[dict] = []
        self._ollama_cache_time: float = 0.0
        self._registry_models_cache: dict[str, list[dict]] = {}

    def _has_key(self, provider: str) -> bool:
        """Check if a provider has a valid API key configured."""
        if provider == "ollama":
            return True
        # Z.ai uses ZAI_API_KEY env var directly
        if provider == "zai":
            import os
            key = os.environ.get("ZAI_API_KEY", "")
            return bool(key and key != "None")
        key = models.get_api_key(provider)
        return bool(key and key != "None")

    def get_available_providers(self) -> list[dict]:
        """Returns providers with key status and model counts, sorted by score."""
        available = []
        for entry in self.RANKING:
            has_key = self._has_key(entry["provider"])
            provider_models = self.get_provider_models(entry["provider"])
            best = PROVIDER_BEST_MODELS.get(entry["provider"], {})
            available.append({
                **entry,
                "available": has_key,
                "key_status": "valid" if has_key else "missing",
                "model_count": len(provider_models),
                "best_models": best,
            })
        return available

    def get_provider_models(self, provider: str) -> list[dict]:
        """Get all models for a provider. Ollama uses live detection."""
        if provider == "ollama":
            return self._get_ollama_models()
        return self._get_registry_models(provider)

    def _get_registry_models(self, provider: str) -> list[dict]:
        """Get models from model_registry.py for a cloud provider."""
        if provider in self._registry_models_cache:
            return self._registry_models_cache[provider]

        try:
            reg = _get_registry()
            provider_spec = reg.get_provider(provider)
            if not provider_spec:
                return []
            result = []
            for m in provider_spec.models:
                caps = [c.value for c in m.capabilities] if m.capabilities else []
                result.append({
                    "id": m.id,
                    "name": m.name,
                    "provider": provider,
                    "family": m.family,
                    "params": m.params_total or "",
                    "context_window": m.context_window,
                    "max_output": m.max_output,
                    "capabilities": caps,
                    "cost_input": m.input_cost_per_1m,
                    "cost_output": m.output_cost_per_1m,
                    "speed": m.speed_tokens_per_sec,
                    "notes": m.notes,
                    "vision": "vision" in caps,
                    "reasoning": "reasoning" in caps,
                    "coding": "coding" in caps,
                    "tool_use": "tool_use" in caps,
                    "type": "cloud",
                })
            self._registry_models_cache[provider] = result
            return result
        except Exception as e:
            logger.warning(f"Failed to get registry models for {provider}: {e}")
            return []

    def _get_ollama_models(self) -> list[dict]:
        """Get Ollama models via live API call (cached 60s)."""
        now = time.time()
        if now - self._ollama_cache_time < 60 and self._ollama_models_cache:
            return self._ollama_models_cache

        try:
            import subprocess
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                return self._ollama_models_cache or []

            models_list = []
            for line in result.stdout.strip().split("\n")[1:]:  # Skip header
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[0]
                    model_id = parts[1] if len(parts) > 1 else ""
                    size = parts[2] + " " + parts[3] if len(parts) > 3 else ""
                    is_cloud = name.endswith(":cloud") or ":cloud" in name
                    is_vision = any(v in name.lower() for v in [
                        "llava", "vision", "vl:", "gemma3", "minicpm"
                    ])
                    is_reasoning = any(r in name.lower() for r in [
                        "deepseek-r1", "thinking", "openthinker", "reasoner"
                    ])
                    is_coding = any(c in name.lower() for c in [
                        "coder", "devstral", "codex", "starcoder"
                    ])
                    is_embedding = any(e in name.lower() for e in [
                        "embed", "nomic-embed"
                    ])

                    models_list.append({
                        "id": name,
                        "name": name,
                        "provider": "ollama",
                        "family": name.split(":")[0] if ":" in name else name,
                        "params": "",
                        "context_window": 128000,
                        "max_output": 4096,
                        "capabilities": [],
                        "cost_input": 0.0,
                        "cost_output": 0.0,
                        "speed": None,
                        "notes": "",
                        "size": size,
                        "vision": is_vision,
                        "reasoning": is_reasoning,
                        "coding": is_coding,
                        "tool_use": not is_embedding,
                        "embedding": is_embedding,
                        "type": "cloud" if is_cloud else "local",
                    })

            self._ollama_models_cache = models_list
            self._ollama_cache_time = now
            return models_list
        except Exception as e:
            logger.warning(f"Failed to list Ollama models: {e}")
            return self._ollama_models_cache or []

    def get_all_provider_models(self) -> dict[str, list[dict]]:
        """Get models for ALL providers. Used by the UI."""
        result = {}
        for entry in self.RANKING:
            provider = entry["provider"]
            result[provider] = self.get_provider_models(provider)
        return result

    def get_selected_models(self) -> dict[str, list[str]]:
        """Get user-selected models from settings."""
        cfg = settings_module.get_settings()
        return cfg.get("cli_monitor_selected_models", {})

    def get_best_provider(self, task_type: str = "chat") -> dict | None:
        """Returns the best available provider for a given task type."""
        for entry in self.RANKING:
            if self._has_key(entry["provider"]):
                best = PROVIDER_BEST_MODELS.get(entry["provider"], {})
                model = best.get(task_type, entry.get("default_model"))
                if model:
                    return {**entry, "model": model}
        return None

    def get_fallback_chain(self, task_type: str = "chat") -> list[dict]:
        """Returns ordered fallback list of providers with valid keys."""
        chain = []
        for entry in self.RANKING:
            if self._has_key(entry["provider"]):
                best = PROVIDER_BEST_MODELS.get(entry["provider"], {})
                model = best.get(task_type, entry.get("default_model"))
                chain.append({**entry, "model": model})
        return chain

    def get_stats(self) -> dict:
        """Summary stats for the dashboard."""
        available = self.get_available_providers()
        all_models = self.get_all_provider_models()
        total_models = sum(len(v) for v in all_models.values())
        return {
            "total_providers": len(self.RANKING),
            "available_providers": sum(1 for p in available if p["available"]),
            "total_models": total_models,
            "ollama_models": len(all_models.get("ollama", [])),
            "best_provider": self.get_best_provider(),
        }

    def invalidate_ollama_cache(self):
        """Force refresh of Ollama models on next request."""
        self._ollama_cache_time = 0.0
        self._ollama_models_cache = []
