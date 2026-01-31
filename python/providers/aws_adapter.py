"""
AWS Bedrock Provider Adapter — Amazon Nova, Claude, Llama via Bedrock.

AWS Bedrock provides managed access to multiple model families including
Amazon Nova, Anthropic Claude, Meta Llama, and Mistral.
Uses the Bedrock Runtime converse API (OpenAI-compatible via gateway).
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.AWS")


class AWSBedrockProvider(OpenAIProvider):
    """
    AWS Bedrock provider.

    Can use OpenAI-compatible API via Bedrock Gateway or LiteLLM.
    Hosts Amazon Nova, Claude, Llama, Mistral, and other models.
    """

    MODEL_CAPS = {
        "amazon.nova-pro-v1:0": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 300000, "params": "Amazon Nova Pro",
        },
        "amazon.nova-lite-v1:0": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 300000, "params": "Amazon Nova Lite",
        },
        "amazon.nova-micro-v1:0": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 128000, "params": "Amazon Nova Micro",
        },
        "amazon.nova-canvas-v1:0": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "image_gen": True,
        },
        "amazon.nova-reel-v1:0": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 0, "video_gen": True,
        },
        "anthropic.claude-sonnet-4-20250514-v1:0": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 200000,
        },
        "anthropic.claude-haiku-3-5-20241022-v1:0": {
            "vision": True, "tools": True, "json": True, "structured": True,
            "ctx": 200000,
        },
        "meta.llama3-3-70b-instruct-v1:0": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "mistral.mistral-large-2407-v1:0": {
            "vision": False, "tools": True, "json": True, "structured": True,
            "ctx": 131072,
        },
        "amazon.titan-embed-text-v2:0": {
            "vision": False, "tools": False, "json": False, "structured": False,
            "ctx": 8192, "embedding": True,
        },
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "aws"
        self._api_key = api_key or os.environ.get("AWS_BEDROCK_API_KEY", "")
        region = os.environ.get("AWS_REGION", "us-east-1")
        self.base_url = base_url or os.environ.get(
            "AWS_BEDROCK_ENDPOINT",
            f"https://bedrock-runtime.{region}.amazonaws.com"
        )
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "amazon.nova-pro-v1:0"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=not caps.get("image_gen") and not caps.get("video_gen") and not caps.get("embedding"),
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            image_generation=caps.get("image_gen", False),
            embeddings=caps.get("embedding", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 128000),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "aws", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]
