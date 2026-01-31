"""
HuggingFace Provider Adapter — Inference Endpoints & Serverless API.

Access 1M+ models on HuggingFace via Inference Endpoints (dedicated)
or Serverless Inference API. OpenAI-compatible chat API available.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.HuggingFace")


class HuggingFaceProvider(OpenAIProvider):
    """
    HuggingFace Inference provider.

    Uses OpenAI-compatible API at api-inference.huggingface.co/v1
    or custom Inference Endpoints. Hosts all major open models.
    """

    MODEL_CAPS = {
        "meta-llama/Llama-3.3-70B-Instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "meta-llama/Llama-4-Scout-17B-16E-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "Qwen/Qwen3-235B-A22B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "Qwen/Qwen3-32B": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "mistralai/Mistral-Large-Instruct-2411": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "deepseek-ai/DeepSeek-R1": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True,
        },
        "google/gemma-2-27b-it": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "microsoft/Phi-4": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 16384,
        },
        "tiiuae/Falcon3-10B-Instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "BAAI/bge-large-en-v1.5": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
        "sentence-transformers/all-MiniLM-L6-v2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 256, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "huggingface"
        self._api_key = api_key or os.environ.get("HF_TOKEN", "") or os.environ.get("HUGGINGFACE_API_KEY", "")
        self.base_url = base_url or "https://api-inference.huggingface.co/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "meta-llama/Llama-3.3-70B-Instruct"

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
            {"id": m, "provider": "huggingface", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
