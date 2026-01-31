"""
TII / Falcon Provider Adapter — Falcon 3 multimodal family.

Technology Innovation Institute (Abu Dhabi) Falcon 3 models with
text, vision, audio, and video capabilities. Apache 2.0 licensed.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.TII")


class TIIProvider(OpenAIProvider):
    """
    TII Falcon API provider.

    Falcon 3 family includes multimodal models with vision, audio, video.
    Also includes Falcon Mamba (state-space model) variants.
    Uses OpenAI-compatible API via TII's hosted endpoint or HuggingFace.
    """

    MODEL_CAPS = {
        "falcon-3-10b-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "10B", "audio": True, "video": True,
        },
        "falcon-3-7b-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "7B", "audio": True, "video": True,
        },
        "falcon-3-3b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 32768, "params": "3B",
        },
        "falcon-3-1b-instruct": {
            "vision": False, "tools": False, "json": True, "structured": False,
            "ctx": 8192, "params": "1B",
        },
        "falcon-mamba-7b-instruct": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 65536, "params": "7B SSM",
        },
        "falcon-h1-34b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "params": "34B Hybrid SSM",
        },
        "falcon-h1-1.5b": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 131072, "params": "1.5B Hybrid SSM",
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "tii"
        self._api_key = api_key or os.environ.get("TII_API_KEY", "")
        self.base_url = base_url or os.environ.get("TII_BASE_URL", "https://api.falconllm.tii.ae/v1")
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "falcon-3-10b-instruct"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["falcon-3-10b-instruct"])
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        if caps.get("audio"):
            modalities.append(Modality.AUDIO)
        if caps.get("video"):
            modalities.append(Modality.VIDEO)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            audio_input=caps.get("audio", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 32768),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "tii", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
