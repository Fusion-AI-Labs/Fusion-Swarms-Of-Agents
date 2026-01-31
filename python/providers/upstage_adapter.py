"""
Upstage Provider Adapter — Solar models (Korean-English bilingual).

Upstage (Seoul) provides Solar LLM family and Document AI.
OpenAI-compatible API at api.upstage.ai/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Upstage")


class UpstageProvider(OpenAIProvider):
    """
    Upstage Solar API provider.

    Uses OpenAI-compatible API. Solar models are optimized for
    Korean-English bilingual tasks. Also provides Document AI
    for PDF/image parsing.
    """

    MODEL_CAPS = {
        "solar-pro": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "languages": ["ko", "en"],
        },
        "solar-mini": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "languages": ["ko", "en"],
        },
        "solar-docvision": {
            "vision": True, "tools": False, "json": True, "structured": True,
            "ctx": 8192, "document_ai": True,
        },
        "solar-embedding-1-large": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 4096, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "upstage"
        self._api_key = api_key or os.environ.get("UPSTAGE_API_KEY", "")
        self.base_url = base_url or "https://api.upstage.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "solar-pro"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["solar-pro"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("embedding", False),
            streaming=True,
            tool_calling=caps.get("tools", False),
            vision=caps.get("vision", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 32768),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "upstage", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
