"""
Microsoft Provider Adapter — Phi-4, Phi-4-mini, MAI-1 via GitHub Models.

Microsoft's Phi family of small language models and MAI-1 large model.
Available via GitHub Models (models.github.ai) and Azure AI.
OpenAI-compatible API.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Microsoft")


class MicrosoftProvider(OpenAIProvider):
    """
    Microsoft Phi / MAI provider via GitHub Models.

    Uses OpenAI-compatible API at models.inference.ai.azure.com.
    Also accessible via GitHub Models marketplace.
    """

    MODEL_CAPS = {
        "Phi-4": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384, "params": "14B",
        },
        "Phi-4-mini": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "3.8B",
        },
        "Phi-4-multimodal": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "5.6B", "audio": True,
        },
        "Phi-4-reasoning": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "14B", "reasoning": True,
        },
        "Phi-3.5-mini-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "3.8B",
        },
        "Phi-3.5-MoE-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "42B MoE",
        },
        "Phi-3.5-vision-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "4.2B",
        },
        "MAI-1": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "500B",
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "microsoft"
        self._api_key = api_key or os.environ.get("GITHUB_MODELS_TOKEN", "") or os.environ.get("GITHUB_TOKEN", "")
        self.base_url = base_url or "https://models.inference.ai.azure.com"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "Phi-4"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["Phi-4"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        if caps.get("audio"):
            modalities.append(Modality.AUDIO)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            audio_input=caps.get("audio", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 16384),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "microsoft", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
