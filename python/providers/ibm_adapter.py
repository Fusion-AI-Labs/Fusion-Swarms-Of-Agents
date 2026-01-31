"""
IBM Provider Adapter — Granite 4.0 via watsonx.ai.

IBM Granite 4.0 uses hybrid Mamba-2 + Transformer architecture.
Available via watsonx.ai API (OpenAI-compatible endpoint).
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.IBM")


class IBMProvider(OpenAIProvider):
    """
    IBM watsonx.ai / Granite provider.

    Uses OpenAI-compatible API at watsonx.ai endpoint.
    Granite 4.0 models use hybrid Mamba-2 + Transformer architecture.
    """

    MODEL_CAPS = {
        "ibm/granite-4.0-8b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "8B Hybrid Mamba-2",
        },
        "ibm/granite-4.0-2b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072, "params": "2B Hybrid Mamba-2",
        },
        "ibm/granite-3.1-8b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "8B",
        },
        "ibm/granite-3.1-2b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072, "params": "2B",
        },
        "ibm/granite-guardian-3.1-8b": {
            "vision": False, "tools": False, "json": True, "structured": False,
            "ctx": 8192, "safety": True,
        },
        "ibm/granite-embedding-278m-multilingual": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "ibm"
        self._api_key = api_key or os.environ.get("WATSONX_API_KEY", "")
        self.base_url = base_url or os.environ.get(
            "WATSONX_URL",
            "https://us-south.ml.cloud.ibm.com/ml/v1"
        )
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "ibm/granite-4.0-8b-instruct"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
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
            {"id": m, "provider": "ibm", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
