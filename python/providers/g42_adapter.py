"""
G42 / Jais Provider Adapter — Jais 70B Arabic-English bilingual models.

G42 (Abu Dhabi) provides Jais models, the largest Arabic-first LLMs.
OpenAI-compatible API access.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.G42")


class G42Provider(OpenAIProvider):
    """
    G42 / Jais API provider.

    Jais models are Arabic-English bilingual LLMs trained on the
    NVIDIA Eos supercluster. Uses OpenAI-compatible API.
    """

    MODEL_CAPS = {
        "jais-70b-chat": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "params": "70B", "languages": ["ar", "en"],
        },
        "jais-30b-chat": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 32768, "params": "30B", "languages": ["ar", "en"],
        },
        "jais-13b-chat": {
            "vision": False, "tools": True, "json": True, "structured": False,
            "ctx": 8192, "params": "13B", "languages": ["ar", "en"],
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "g42"
        self._api_key = api_key or os.environ.get("G42_API_KEY", "")
        self.base_url = base_url or os.environ.get("G42_BASE_URL", "https://api.jais.chat/v1")
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "jais-70b-chat"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, self.MODEL_CAPS["jais-70b-chat"])
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            json_mode=caps.get("json", True),
            max_context=caps.get("ctx", 32768),
            supported_modalities=[Modality.TEXT],
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "g42", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
