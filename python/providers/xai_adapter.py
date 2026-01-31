"""
xAI Provider Adapter — Grok 4, 4.1, 3, 3 Mini.

xAI's Grok models with real-time X/Twitter data access.
OpenAI-compatible API at api.x.ai/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.xAI")


class XAIProvider(OpenAIProvider):
    """
    xAI Grok API provider.

    Uses OpenAI-compatible Chat Completions API at api.x.ai/v1.
    Models: Grok 4.1 (latest, agents), Grok 4 (reasoning),
    Grok 3 (multimodal), Grok 3 Mini (fast), Aurora (image gen).
    """

    MODEL_CAPS = {
        "grok-4.1": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "grok-4": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "grok-3": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "grok-3-mini": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "grok-3-fast": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "grok-2-vision-1212": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "aurora": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
    }

    ALIASES = {
        "grok": "grok-4.1",
        "grok-latest": "grok-4.1",
        "grok-vision": "grok-3",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "xai"
        self._api_key = api_key or os.environ.get("XAI_API_KEY", "")
        self.base_url = base_url or "https://api.x.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "grok-4.1"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self.ALIASES.get(model, model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["grok-4.1"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            image_generation=caps.get("image_gen", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "xai", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
