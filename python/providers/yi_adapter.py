"""
01.AI / Yi Provider Adapter — Yi-Lightning, Yi-Large, Yi-Vision.

01.AI (Beijing, founded by Kai-Fu Lee) provides Yi series models.
OpenAI-compatible API at api.01.ai/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Yi")


class YiProvider(OpenAIProvider):
    """
    01.AI / Yi API provider.

    Uses OpenAI-compatible API. Models include Yi-Lightning (fast),
    Yi-Large (strong), and Yi-Vision (multimodal).
    """

    MODEL_CAPS = {
        "yi-lightning": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "yi-large": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "yi-large-turbo": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "yi-medium": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "yi-vision": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "yi-spark": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 16384,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "yi"
        self._api_key = api_key or os.environ.get("YI_API_KEY", "")
        self.base_url = base_url or "https://api.01.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "yi-lightning"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["yi-lightning"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 16384),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "yi", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
