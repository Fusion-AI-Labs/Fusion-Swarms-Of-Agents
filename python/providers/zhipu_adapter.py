"""
Zhipu AI / GLM Provider Adapter — GLM-4, CogView, CogVideoX.

Zhipu AI (Beijing) provides GLM-4 text/vision models, CogView image
generation, and CogVideoX video generation.
OpenAI-compatible API at open.bigmodel.cn/api/paas/v4.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Zhipu")


class ZhipuProvider(OpenAIProvider):
    """
    Zhipu AI / GLM API provider.

    Uses OpenAI-compatible API. Models include GLM-4 (text/vision),
    CogView-4 (image generation), and CogVideoX (video generation).
    """

    MODEL_CAPS = {
        "glm-4-plus": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "glm-4-flash": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "glm-4-long": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 1048576,
        },
        "glm-4-air": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "glm-4v-plus": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "glm-zero-preview": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384, "reasoning": True,
        },
        "cogview-4": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
        "cogvideox": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "video_gen": True,
        },
        "embedding-3": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 8192, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "zhipu"
        self._api_key = api_key or os.environ.get("ZHIPU_API_KEY", "")
        self.base_url = base_url or "https://open.bigmodel.cn/api/paas/v4"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "glm-4-plus"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["glm-4-plus"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen") and not caps.get("video_gen") and not caps.get("embedding"),
            streaming=True,
            tool_calling=caps.get("tools", False),
            vision=caps.get("vision", False),
            image_generation=caps.get("image_gen", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", False),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "zhipu", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
