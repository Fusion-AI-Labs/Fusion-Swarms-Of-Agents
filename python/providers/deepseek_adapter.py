"""
DeepSeek Provider Adapter — DeepSeek V3.2, R1, V3.2 Speciale.

OpenAI-compatible API at api.deepseek.com. Known for extreme cost efficiency
($0.27/1M input) and strong reasoning (R1 671B MoE).
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.DeepSeek")


class DeepSeekProvider(OpenAIProvider):
    """
    DeepSeek API provider.

    Uses OpenAI-compatible Chat Completions API.
    Models: DeepSeek-V3.2 (685B MoE), DeepSeek-R1 (671B MoE reasoning),
    DeepSeek-V3.2-Speciale (cost-optimized).
    """

    MODEL_CAPS = {
        "deepseek-chat": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "685B MoE",
        },
        "deepseek-reasoner": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True, "params": "671B MoE",
        },
        "deepseek-coder": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "685B MoE",
        },
    }

    ALIASES = {
        "deepseek-v3.2": "deepseek-chat",
        "deepseek-v3": "deepseek-chat",
        "deepseek-r1": "deepseek-reasoner",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "deepseek"
        self._api_key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
        self.base_url = base_url or "https://api.deepseek.com"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "deepseek-chat"

    def _resolve_model(self, model: str) -> str:
        return self.ALIASES.get(model, model)

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["deepseek-chat"])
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
            batch_api=True,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "deepseek", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
