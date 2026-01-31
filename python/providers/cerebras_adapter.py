"""
Cerebras Provider Adapter — Wafer-Scale Engine inference.

Ultra-fast inference at 2700 tok/s via Cerebras CS-3 wafer-scale chips.
OpenAI-compatible API at api.cerebras.ai/v1.
Hosts Llama, Qwen, DeepSeek models with extreme speed.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Cerebras")


class CerebrasProvider(OpenAIProvider):
    """
    Cerebras inference provider.

    Uses OpenAI-compatible API. Known for fastest inference throughput
    in the industry (2700+ tok/s on Llama 3.3 70B).
    """

    MODEL_CAPS = {
        "llama-4-scout-17b-16e-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 2500,
        },
        "llama3.3-70b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 2700,
        },
        "llama3.1-8b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 4000,
        },
        "qwen-3-32b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "speed": 2000,
        },
        "deepseek-r1-distill-llama-70b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 1800, "reasoning": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "cerebras"
        self._api_key = api_key or os.environ.get("CEREBRAS_API_KEY", "")
        self.base_url = base_url or "https://api.cerebras.ai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "llama3.3-70b"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "cerebras", "capabilities": c, "speed_tps": c.get("speed", 0)}
            for m, c in self.MODEL_CAPS.items()
        ]
