"""
Databricks Provider Adapter — DBRX, Mosaic, hosted open models.

Databricks provides model serving via their Lakehouse platform.
OpenAI-compatible API at the workspace serving endpoint.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Databricks")


class DatabricksProvider(OpenAIProvider):
    """
    Databricks model serving provider.

    Uses OpenAI-compatible API at workspace serving endpoints.
    Hosts DBRX, Llama, and custom fine-tuned models.
    """

    MODEL_CAPS = {
        "databricks-dbrx-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "132B MoE",
        },
        "databricks-meta-llama-3.3-70b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "databricks-meta-llama-3.1-405b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "databricks-mixtral-8x7b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "databricks-bge-large-en": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 512, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "databricks"
        self._api_key = api_key or os.environ.get("DATABRICKS_TOKEN", "")
        self.base_url = base_url or os.environ.get(
            "DATABRICKS_SERVING_ENDPOINT",
            "https://adb-xxx.azuredatabricks.net/serving-endpoints"
        )
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "databricks-dbrx-instruct"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        return ProviderCapabilities(
            text_generation=not caps.get("embedding", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 32768),
            supported_modalities=[Modality.TEXT],
            fine_tuning=True,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "databricks", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
