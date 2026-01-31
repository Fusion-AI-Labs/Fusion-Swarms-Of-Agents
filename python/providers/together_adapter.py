"""
Together AI Provider Adapter — Open model hosting infrastructure.

Together AI hosts open-source models with fast inference.
OpenAI-compatible API at api.together.xyz/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Together")


class TogetherProvider(OpenAIProvider):
    """
    Together AI inference provider.

    Uses OpenAI-compatible API. Hosts all major open models
    (Llama, DeepSeek, Qwen, Mistral, etc.) with fast inference.
    Also supports embeddings and image generation.
    """

    MODEL_CAPS = {
        "meta-llama/Llama-4-Maverick-17B-128E-Instruct-FP8": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta-llama/Llama-4-Scout-17B-16E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta-llama/Llama-3.3-70B-Instruct-Turbo": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "deepseek-ai/DeepSeek-R1": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "deepseek-ai/DeepSeek-V3": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "Qwen/Qwen3-235B-A22B-fp8": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "Qwen/QwQ-32B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "mistralai/Mistral-Small-24B-Instruct-2501": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "google/gemma-2-27b-it": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "black-forest-labs/FLUX.1-schnell-Free": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
        "togethercomputer/m2-bert-80M-32k-retrieval": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32768, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "together"
        self._api_key = api_key or os.environ.get("TOGETHER_API_KEY", "")
        self.base_url = base_url or "https://api.together.xyz/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "meta-llama/Llama-3.3-70B-Instruct-Turbo"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen") and not caps.get("embedding"),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            image_generation=caps.get("image_gen", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
            fine_tuning=True,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "together", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
