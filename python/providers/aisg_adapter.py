"""
AI Singapore (AISG) / SEA-LION Provider Adapter.

AI Singapore provides SEA-LION models optimized for Southeast Asian
languages (Malay, Thai, Vietnamese, Indonesian, Filipino, etc.).
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.AISG")


class AISGProvider(OpenAIProvider):
    """
    AI Singapore SEA-LION provider.

    SEA-LION models are optimized for Southeast Asian languages.
    Uses OpenAI-compatible API or HuggingFace-hosted endpoints.
    """

    MODEL_CAPS = {
        "sea-lion-v3-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "8B",
            "languages": ["en", "ms", "th", "vi", "id", "tl", "zh", "ta"],
        },
        "sea-lion-v2.1-instruct": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 16384, "params": "8B",
        },
        "sea-lion-v2.1-base": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 16384, "params": "8B",
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "aisg"
        self._api_key = api_key or os.environ.get("AISG_API_KEY", "")
        self.base_url = base_url or os.environ.get("AISG_BASE_URL", "https://api.sea-lion.ai/v1")
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "sea-lion-v3-instruct"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["sea-lion-v3-instruct"])
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            json_mode=caps.get("json", True),
            max_context=caps.get("ctx", 32768),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "aisg", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
