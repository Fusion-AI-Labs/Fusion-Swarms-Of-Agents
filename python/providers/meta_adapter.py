"""
Meta / Llama Provider Adapter — Llama 4, Llama 3.3 via llama.meta.com.

Meta's Llama API provides direct access to Llama models.
OpenAI-compatible API at api.llama.com/v1.
Also available via Ollama, Together, Groq, etc.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Meta")


class MetaProvider(OpenAIProvider):
    """
    Meta Llama API provider.

    Uses OpenAI-compatible API at api.llama.com/v1 (direct Meta access).
    Models: Llama 4 Maverick (400B MoE), Llama 4 Scout (109B, 10M ctx),
    Llama 3.3 70B, Llama Guard 4.
    """

    MODEL_CAPS = {
        "Llama-4-Maverick-17B-128E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 1048576, "params": "400B MoE (17B x 128 experts)",
        },
        "Llama-4-Scout-17B-16E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 10485760, "params": "109B MoE (17B x 16 experts)",
        },
        "Llama-3.3-70B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "70B",
        },
        "Llama-3.1-405B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "405B",
        },
        "Llama-3.1-8B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "8B",
        },
        "Llama-Guard-4-12B": {
            "vision": True, "tools": False, "json": True, "structured": False,
            "ctx": 131072, "safety": True,
        },
    }

    ALIASES = {
        "llama-4": "Llama-4-Maverick-17B-128E-Instruct",
        "llama-4-maverick": "Llama-4-Maverick-17B-128E-Instruct",
        "llama-4-scout": "Llama-4-Scout-17B-16E-Instruct",
        "llama-3.3": "Llama-3.3-70B-Instruct",
        "llama-3.3-70b": "Llama-3.3-70B-Instruct",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "meta"
        self._api_key = api_key or os.environ.get("LLAMA_API_KEY", "") or os.environ.get("META_API_KEY", "")
        self.base_url = base_url or "https://api.llama.com/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "Llama-4-Maverick-17B-128E-Instruct"

    def _resolve_model(self, model: str) -> str:
        return self.ALIASES.get(model, model)

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, {})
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
            {"id": m, "provider": "meta", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
