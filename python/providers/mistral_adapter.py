"""
Mistral AI Provider Adapter — Direct Mistral API integration.

Supports Mistral Large 3 (675B MoE), Magistral Medium, Devstral Small 2,
Ministral 3B, Codestral, and Pixtral vision models.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Mistral")


class MistralProvider(OpenAIProvider):
    """
    Mistral AI direct API provider.

    Uses OpenAI-compatible Chat Completions API at api.mistral.ai/v1.
    Also supports Mistral-specific features: FIM (fill-in-middle),
    agents, and JSON mode.
    """

    MODEL_CAPS = {
        "mistral-large-latest": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "675B MoE",
        },
        "magistral-medium-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 40000, "reasoning": True,
        },
        "magistral-small-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 40000, "reasoning": True,
        },
        "devstral-small-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "codestral-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 256000,
        },
        "ministral-3b-latest": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072,
        },
        "ministral-8b-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "pixtral-large-latest": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "pixtral-12b-latest": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "mistral-embed": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 8192, "embedding": True,
        },
        "mistral-moderation-latest": {
            "vision": False, "tools": False, "json": True, "structured": False,
            "ctx": 8192, "moderation": True,
        },
    }

    ALIASES = {
        "mistral-large-3": "mistral-large-latest",
        "mistral-large": "mistral-large-latest",
        "magistral-medium": "magistral-medium-latest",
        "devstral": "devstral-small-latest",
        "codestral": "codestral-latest",
        "pixtral": "pixtral-large-latest",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "mistral"
        self._api_key = api_key or os.environ.get("MISTRAL_API_KEY", "")
        self.base_url = base_url or "https://api.mistral.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "mistral-large-latest"

    def _resolve_model(self, model: str) -> str:
        return self.ALIASES.get(model, model)

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["mistral-large-latest"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
            fine_tuning=True,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "mistral", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
