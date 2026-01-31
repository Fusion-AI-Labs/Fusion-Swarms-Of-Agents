"""
Naver Provider Adapter — HyperCLOVA X (Korean-specialized).

Naver's HyperCLOVA X models, specialized for Korean language tasks.
Available via CLOVA Studio API.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Naver")


class NaverProvider(OpenAIProvider):
    """
    Naver HyperCLOVA X provider via CLOVA Studio.

    Uses OpenAI-compatible API. HyperCLOVA X models are Korean-specialized
    with strong multilingual capabilities.
    """

    MODEL_CAPS = {
        "HCX-005": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "languages": ["ko", "en", "ja", "zh"],
        },
        "HCX-003": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "languages": ["ko", "en"],
        },
        "HCX-DASH-001": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 32768, "languages": ["ko", "en"],
        },
        "clova-embedding-v2": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "naver"
        self._api_key = api_key or os.environ.get("NAVER_API_KEY", "") or os.environ.get("CLOVA_API_KEY", "")
        self.base_url = base_url or "https://clovastudio.stream.ntruss.com/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "HCX-005"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["HCX-005"])
        return ProviderCapabilities(
            text_generation=not caps.get("embedding", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 131072),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "naver", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
