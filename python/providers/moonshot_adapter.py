"""
Moonshot / Kimi Provider Adapter — Long-context specialist.

Moonshot AI (Beijing) provides Kimi models with industry-leading
context windows (up to 2M tokens). OpenAI-compatible API.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Moonshot")


class MoonshotProvider(OpenAIProvider):
    """
    Moonshot / Kimi API provider.

    Uses OpenAI-compatible API at api.moonshot.cn/v1.
    Kimi models specialize in extremely long context processing.
    """

    MODEL_CAPS = {
        "kimi-k2.5": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 262144,
        },
        "kimi-k2-turbo-preview": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "kimi-latest": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "moonshot-v1-8k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "moonshot-v1-32k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "moonshot-v1-128k": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "kimi-thinking-preview": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
    }

    ALIASES = {
        "kimi": "kimi-k2.5",
        "moonshot": "kimi-k2.5",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "moonshot"
        self._api_key = api_key or os.environ.get("MOONSHOT_API_KEY", "")
        self.base_url = base_url or "https://api.moonshot.cn/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "kimi-latest"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self.ALIASES.get(model, model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["kimi-latest"])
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
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "moonshot", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
