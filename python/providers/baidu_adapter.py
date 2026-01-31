"""
Baidu Provider Adapter — ERNIE 4.5 / Wenxin API.

Baidu's ERNIE (Enhanced Representation through kNowledge IntEgration)
family via the Qianfan/Wenxin API platform.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Baidu")


class BaiduProvider(OpenAIProvider):
    """
    Baidu ERNIE / Wenxin API provider.

    Uses OpenAI-compatible API at qianfan endpoint.
    ERNIE 4.5 is Baidu's flagship with knowledge-enhanced generation.
    """

    MODEL_CAPS = {
        "ernie-4.5-turbo-vl-32k": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "ernie-4.5-8k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "ernie-4.0-turbo-128k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "ernie-3.5-128k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "ernie-speed-pro-128k": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072,
        },
        "ernie-lite-pro-128k": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072,
        },
        "ernie-tiny-8k": {
            "vision": False, "tools": False, "json": True, "structured": False,
            "ctx": 8192,
        },
        "bge-large-zh": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
    }

    ALIASES = {
        "ernie": "ernie-4.5-turbo-vl-32k",
        "ernie-4.5": "ernie-4.5-turbo-vl-32k",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "baidu"
        self._api_key = api_key or os.environ.get("QIANFAN_API_KEY", "") or os.environ.get("BAIDU_API_KEY", "")
        self.base_url = base_url or "https://qianfan.baidubce.com/v2"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "ernie-4.5-turbo-vl-32k"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self.ALIASES.get(model, model)
        caps = self.MODEL_CAPS.get(resolved, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("embedding", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 8192),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "baidu", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
