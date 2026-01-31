"""
OpenRouter Provider Adapter — Multi-provider routing via OpenRouter API.

Provides access to 200+ models from multiple providers through a single
API, with automatic fallback and cost optimization.
"""

import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionProviders.OpenRouter")

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

from python.providers.base import (
    BaseProvider,
    GenerationConfig,
    ProviderCapabilities,
    StreamDelta,
    UnifiedMessage,
    UnifiedResponse,
)
from python.providers.openai_adapter import OpenAIProvider


class OpenRouterProvider(OpenAIProvider):
    """
    OpenRouter multi-provider adapter.

    Inherits from OpenAIProvider since OpenRouter uses OpenAI-compatible API.
    Overrides base URL and adds OpenRouter-specific headers/features.
    """

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "openrouter"
        self._api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        self.base_url = base_url or "https://openrouter.ai/api/v1"
        self._client = None  # Reset so it picks up new base_url

    def _get_client(self):
        if self._client is None:
            if AsyncOpenAI is None:
                raise ImportError("openai package not installed")
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                base_url=self.base_url,
                default_headers={
                    "HTTP-Referer": "https://fusion-swarms.local",
                    "X-Title": "Fusion Swarms Of Agents",
                },
            )
        return self._client

    def _get_default_model(self) -> Optional[str]:
        return "openai/gpt-4.1-nano"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=True,
            vision=True,
            json_mode=True,
            structured_output=True,
            max_context=128000,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [{"id": "openrouter/*", "provider": "openrouter", "note": "200+ models available"}]


class AzureProvider(OpenAIProvider):
    """
    Azure OpenAI Service adapter.

    Inherits from OpenAIProvider with Azure-specific endpoint configuration.
    """

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "azure"
        self._api_key = api_key or os.environ.get("AZURE_OPENAI_API_KEY", "")
        self.base_url = base_url or os.environ.get("AZURE_OPENAI_ENDPOINT", "")
        self._client = None

    def _get_client(self):
        if self._client is None:
            if AsyncOpenAI is None:
                raise ImportError("openai package not installed")
            try:
                from openai import AsyncAzureOpenAI
                self._client = AsyncAzureOpenAI(
                    api_key=self._api_key,
                    azure_endpoint=self.base_url,
                    api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-12-01-preview"),
                )
            except ImportError:
                self._client = AsyncOpenAI(
                    api_key=self._api_key,
                    base_url=self.base_url,
                )
        return self._client

    def _get_default_model(self) -> Optional[str]:
        return os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")

    def list_models(self) -> List[Dict[str, Any]]:
        return [{"id": "azure/*", "provider": "azure", "note": "Deployment-based"}]
