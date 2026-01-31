"""
Perplexity Provider Adapter — Sonar search-augmented models.

Perplexity's Sonar models combine LLM generation with real-time
web search for grounded, cited responses.
OpenAI-compatible API at api.perplexity.ai.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Perplexity")


class PerplexityProvider(OpenAIProvider):
    """
    Perplexity Sonar API provider.

    Uses OpenAI-compatible Chat Completions API. Responses include
    citations from real-time web search results.
    """

    MODEL_CAPS = {
        "sonar-pro": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 200000, "search": True,
        },
        "sonar": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 128000, "search": True,
        },
        "sonar-reasoning-pro": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 128000, "search": True, "reasoning": True,
        },
        "sonar-reasoning": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 128000, "search": True, "reasoning": True,
        },
        "sonar-deep-research": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 128000, "search": True, "reasoning": True,
        },
        "r1-1776": {
            "vision": False, "tools": False, "json": True, "structured": True,
            "ctx": 128000, "reasoning": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "perplexity"
        self._api_key = api_key or os.environ.get("PERPLEXITY_API_KEY", "")
        self.base_url = base_url or "https://api.perplexity.ai"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "sonar-pro"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["sonar-pro"])
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 128000),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "perplexity", "capabilities": c,
             "search_augmented": c.get("search", False)}
            for m, c in self.MODEL_CAPS.items()
        ]
