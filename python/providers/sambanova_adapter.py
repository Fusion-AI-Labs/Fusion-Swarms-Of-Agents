"""
SambaNova Provider Adapter — RDU (Reconfigurable Dataflow Unit) inference.

SambaNova's custom RDU chips provide fast inference for large models.
OpenAI-compatible API at api.sambanova.ai/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.SambaNova")


class SambaNovaProvider(OpenAIProvider):
    """
    SambaNova inference provider.

    Uses OpenAI-compatible API. Runs on custom RDU (Reconfigurable
    Dataflow Unit) hardware. Hosts Llama, DeepSeek, and QwQ models.
    """

    MODEL_CAPS = {
        "Meta-Llama-3.3-70B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "Meta-Llama-3.1-405B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "Meta-Llama-3.1-8B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "Llama-4-Maverick-17B-128E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "Llama-4-Scout-17B-16E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "DeepSeek-R1": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "DeepSeek-R1-Distill-Llama-70B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "QwQ-32B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "Qwen3-32B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "sambanova"
        self._api_key = api_key or os.environ.get("SAMBANOVA_API_KEY", "")
        self.base_url = base_url or "https://api.sambanova.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "Meta-Llama-3.3-70B-Instruct"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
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
            {"id": m, "provider": "sambanova", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
