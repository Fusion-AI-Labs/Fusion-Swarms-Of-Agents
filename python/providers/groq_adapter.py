"""
Groq Provider Adapter — LPU (Language Processing Unit) inference.

Ultra-fast inference at 300+ tok/s via custom Groq LPU hardware.
OpenAI-compatible API at api.groq.com/openai/v1.
Hosts Llama, DeepSeek, Qwen, Mistral, Gemma models.
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Groq")


class GroqProvider(OpenAIProvider):
    """
    Groq LPU inference provider.

    Uses OpenAI-compatible API. Provides fastest single-stream inference
    via custom Language Processing Unit (LPU) silicon.
    """

    MODEL_CAPS = {
        "llama-3.3-70b-versatile": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 350,
        },
        "llama-3.1-8b-instant": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 750,
        },
        "llama-4-scout-17b-16e-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 300,
        },
        "llama-4-maverick-17b-128e-instruct": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 250,
        },
        "deepseek-r1-distill-llama-70b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 275, "reasoning": True,
        },
        "qwen-qwq-32b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 400, "reasoning": True,
        },
        "gemma2-9b-it": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 8192, "speed": 600,
        },
        "mistral-saba-24b": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 32768, "speed": 350,
        },
        "compound-beta": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 300, "agentic": True,
        },
        "compound-beta-mini": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072, "speed": 500, "agentic": True,
        },
        "whisper-large-v3": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "audio_transcription": True,
        },
        "whisper-large-v3-turbo": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "audio_transcription": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "groq"
        self._api_key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.base_url = base_url or "https://api.groq.com/openai/v1"
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "llama-3.3-70b-versatile"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        if caps.get("audio_transcription"):
            modalities = [Modality.AUDIO]
        return ProviderCapabilities(
            text_generation=not caps.get("audio_transcription", False),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            audio_input=caps.get("audio_transcription", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 131072),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "groq", "capabilities": c, "speed_tps": c.get("speed", 0)}
            for m, c in self.MODEL_CAPS.items()
        ]
