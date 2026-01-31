"""
Venice.ai Provider Adapter — Privacy-focused uncensored inference.

Venice.ai provides privacy-preserving LLM inference with no logging.
OpenAI-compatible API at api.venice.ai/api/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Venice")


class VeniceProvider(OpenAIProvider):
    """
    Venice.ai privacy-focused inference provider.

    Uses OpenAI-compatible API. No request logging, privacy-preserving.
    Hosts open models with optional uncensored variants.
    """

    MODEL_CAPS = {
        "llama-3.3-70b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "llama-3.1-405b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "deepseek-r1-671b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "qwen-2.5-coder-32b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "flux-dev": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
        "flux-dev-uncensored": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "venice"
        self._api_key = api_key or os.environ.get("VENICE_API_KEY", "")
        self.base_url = base_url or "https://api.venice.ai/api/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "llama-3.3-70b"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            image_generation=caps.get("image_gen", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "venice", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
