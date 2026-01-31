"""
NVIDIA Provider Adapter — NVIDIA NIM / build.nvidia.com API.

Access NVIDIA-hosted models including Llama, Nemotron, and custom
NVIDIA models via the NIM inference microservice.
OpenAI-compatible API at integrate.api.nvidia.com/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.NVIDIA")


class NVIDIAProvider(OpenAIProvider):
    """
    NVIDIA NIM inference provider.

    Uses OpenAI-compatible API at integrate.api.nvidia.com/v1.
    Hosts Llama, Nemotron, Mistral, and custom NVIDIA models
    optimized for NVIDIA GPU inference (TensorRT-LLM).
    """

    MODEL_CAPS = {
        "nvidia/llama-3.3-nemotron-super-49b-v1": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "nvidia/llama-3.1-nemotron-70b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "nvidia/nemotron-mini-4b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 4096,
        },
        "meta/llama-3.3-70b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta/llama-4-maverick-17b-128e-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta/llama-4-scout-17b-16e-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "mistralai/mistral-large-2-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "deepseek-ai/deepseek-r1": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "google/gemma-2-27b-it": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "nvidia/nv-embedqa-e5-v5": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
        "nvidia/llama-3.2-neva-72b-v1": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "nvidia"
        self._api_key = api_key or os.environ.get("NVIDIA_API_KEY", "")
        self.base_url = base_url or "https://integrate.api.nvidia.com/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "nvidia/llama-3.3-nemotron-super-49b-v1"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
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
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "nvidia", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
