"""
Alibaba / Qwen Provider Adapter — Qwen3 family via DashScope API.

Qwen3 models including 235B MoE, Qwen3-Max, Qwen3-Coder,
Qwen-VL (vision), and Qwen-Audio. Also Qwen-Agent framework.
OpenAI-compatible API at dashscope.aliyuncs.com/compatible-mode/v1.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Qwen")


class QwenProvider(OpenAIProvider):
    """
    Alibaba / Qwen API provider via DashScope.

    Uses OpenAI-compatible API at DashScope endpoint.
    Models: Qwen3-235B MoE, Qwen3-Max (Jan 2026 update with tools),
    Qwen3-Coder-480B, QwQ (reasoning), Qwen-VL, Qwen-Audio.
    """

    MODEL_CAPS = {
        "qwen3-235b-a22b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "235B MoE (22B active)",
        },
        "qwen-max": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "MoE",
        },
        "qwen3-32b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "32B",
        },
        "qwen3-14b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "14B",
        },
        "qwen3-8b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "8B",
        },
        "qwen-coder-plus": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "Coder 480B MoE",
        },
        "qwq-plus": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "reasoning": True, "params": "Next 80B",
        },
        "qwen-vl-max": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768,
        },
        "qwen-vl-plus": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 8192,
        },
        "qwen-audio-turbo": {
            "vision": False, "tools": False, "json": True, "structured": False,
            "ctx": 8192, "audio": True,
        },
        "qwen-turbo": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 1048576,
        },
        "qwen-long": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 10000000,
        },
        "text-embedding-v3": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 8192, "embedding": True,
        },
    }

    ALIASES = {
        "qwen3": "qwen3-235b-a22b",
        "qwen3-max": "qwen-max",
        "qwen3-coder": "qwen-coder-plus",
        "qwq": "qwq-plus",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "qwen"
        self._api_key = api_key or os.environ.get("DASHSCOPE_API_KEY", "") or os.environ.get("QWEN_API_KEY", "")
        self.base_url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "qwen-max"

    def _resolve_model(self, model: str) -> str:
        return self.ALIASES.get(model, model)

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["qwen-max"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        if caps.get("audio"):
            modalities.append(Modality.AUDIO)
        return ProviderCapabilities(
            text_generation=not caps.get("embedding", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            audio_input=caps.get("audio", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "qwen", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
