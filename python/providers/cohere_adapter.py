"""
Cohere Provider Adapter — Command A, Embed, Rerank.

Supports Command A (111B advanced reasoning/agents), Embed v4
(multimodal embeddings), and Rerank v3.5 for search.
OpenAI-compatible chat API at api.cohere.com/v2.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Cohere")


class CohereProvider(OpenAIProvider):
    """
    Cohere API provider.

    Uses OpenAI-compatible Chat API at api.cohere.com/v2/chat/completions.
    Models: Command A (111B), Command R+ (retiring), Embed v4, Rerank 3.5.
    """

    MODEL_CAPS = {
        "command-a-08-2025": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 256000, "params": "111B", "reasoning": True,
        },
        "command-r-plus-08-2024": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 128000, "params": "104B",
        },
        "command-r-08-2024": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 128000, "params": "35B",
        },
        "command-light-nightly": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 4096,
        },
        "embed-v4.0": {
            "vision": True, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
        "embed-english-v3.0": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
        "embed-multilingual-v3.0": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
        "rerank-v3.5": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 4096, "rerank": True,
        },
    }

    ALIASES = {
        "command-a": "command-a-08-2025",
        "command-r-plus": "command-r-plus-08-2024",
        "command-r": "command-r-08-2024",
        "embed-v4": "embed-v4.0",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "cohere"
        self._api_key = api_key or os.environ.get("COHERE_API_KEY", "")
        self.base_url = base_url or "https://api.cohere.com/v2"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "command-a-08-2025"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self.ALIASES.get(model, model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS.get("command-a-08-2025", {}))
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("embedding") and not caps.get("rerank"),
            streaming=True,
            tool_calling=caps.get("tools", False),
            vision=caps.get("vision", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", False),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 128000),
            supported_modalities=modalities,
            fine_tuning=True,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "cohere", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
