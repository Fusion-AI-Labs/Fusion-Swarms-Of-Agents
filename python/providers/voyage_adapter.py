"""
Voyage AI Provider Adapter — Embedding and reranking specialist.

Voyage AI provides state-of-the-art embedding models and rerankers.
REST API at api.voyageai.com/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Voyage")


class VoyageProvider(OpenAIProvider):
    """
    Voyage AI embedding and reranking provider.

    Specializes in high-quality embeddings for RAG and search.
    Uses OpenAI-compatible API at api.voyageai.com/v1.
    """

    MODEL_CAPS = {
        "voyage-3-large": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 2048,
        },
        "voyage-3": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 1024,
        },
        "voyage-3-lite": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 512,
        },
        "voyage-code-3": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 1024,
        },
        "voyage-finance-2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 1024,
        },
        "voyage-law-2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 16000, "embedding": True, "dims": 1024,
        },
        "voyage-multilingual-2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 32000, "embedding": True, "dims": 1024,
        },
        "rerank-2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 16000, "rerank": True,
        },
        "rerank-2-lite": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 8000, "rerank": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "voyage"
        self._api_key = api_key or os.environ.get("VOYAGE_API_KEY", "")
        self.base_url = base_url or "https://api.voyageai.com/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "voyage-3-large"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        return ProviderCapabilities(
            text_generation=False,
            streaming=False,
            embeddings=caps.get("embedding", False),
            max_context=caps.get("ctx", 32000),
            supported_modalities=[Modality.EMBEDDING],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "voyage", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
