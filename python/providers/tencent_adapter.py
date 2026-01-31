"""
Tencent Hunyuan Provider Adapter — Hunyuan 2.0, T1, Image 3.0.

Tencent Cloud API for Hunyuan models: 406B MoE text, T1 hybrid
Mamba-Transformer reasoning, and image generation.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Tencent")


class TencentProvider(OpenAIProvider):
    """
    Tencent Hunyuan provider.

    Uses OpenAI-compatible API at api.hunyuan.cloud.tencent.com/v1.
    Models: Hunyuan 2.0 (406B MoE), Hunyuan-T1 (hybrid Mamba-2),
    Hunyuan-Image 3.0 (80B DiT).
    """

    MODEL_CAPS = {
        "hunyuan-turbos-latest": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "406B MoE",
        },
        "hunyuan-t1-latest": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True, "params": "Hybrid Mamba-2",
        },
        "hunyuan-lite": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 32768,
        },
        "hunyuan-code": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "hunyuan-vision": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "hunyuan-image": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True, "params": "80B DiT",
        },
    }

    ALIASES = {
        "hunyuan-2.0": "hunyuan-turbos-latest",
        "hunyuan-t1": "hunyuan-t1-latest",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "tencent"
        self._api_key = api_key or os.environ.get("TENCENT_API_KEY", "")
        self.base_url = base_url or "https://api.hunyuan.cloud.tencent.com/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "hunyuan-turbos-latest"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self.ALIASES.get(model, model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["hunyuan-turbos-latest"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            image_generation=caps.get("image_gen", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "tencent", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
