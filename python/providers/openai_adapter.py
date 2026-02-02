"""
OpenAI Provider Adapter — Full OpenAI API integration.

Supports Chat Completions, Responses API, streaming, tool calling,
vision, structured outputs, and batch processing.
"""

import json
import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionProviders.OpenAI")

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

from python.providers.base import (
    BaseProvider,
    ContentPart,
    GenerationConfig,
    Modality,
    ProviderCapabilities,
    StreamDelta,
    UnifiedMessage,
    UnifiedResponse,
)


class OpenAIProvider(BaseProvider):
    """OpenAI API provider (GPT-4, GPT-5, o-series, DALL-E, etc.)."""

    MODEL_CAPS = {
        "gpt-5.2": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-5.1": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-5": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-4.1": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-4.1-mini": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-4.1-nano": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 1048576},
        "gpt-4o": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 128000},
        "gpt-4o-mini": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 128000},
        "o3": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 200000, "reasoning": True},
        "o4-mini": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 200000, "reasoning": True},
        "o1": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 200000, "reasoning": True},
        "o1-mini": {"vision": True, "tools": True, "json": True, "structured": True, "ctx": 128000, "reasoning": True},
        "gpt-image-1": {"vision": False, "tools": False, "json": False, "structured": False, "ctx": 0, "image_gen": True},
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(name="openai", api_key=api_key, base_url=base_url)
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self._client: Optional[Any] = None

    def _get_client(self):
        if self._client is None:
            if AsyncOpenAI is None:
                raise ImportError("openai package not installed. Install with: pip install openai")
            kwargs = {"api_key": self._api_key}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._client = AsyncOpenAI(**kwargs)
        return self._client

    def _get_default_model(self) -> Optional[str]:
        return "gpt-4.1-nano"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        base_model = model.split("-202")[0] if "-202" in model else model
        caps = self.MODEL_CAPS.get(base_model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", False),
            vision=caps.get("vision", False),
            image_generation="gpt-image" in model or "dall-e" in model,
            embeddings="embedding" in model,
            json_mode=caps.get("json", False),
            structured_output=caps.get("structured", False),
            max_context=caps.get("ctx", 128000),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "openai", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]

    async def list_models_live(self) -> List[Dict[str, Any]]:
        """Query OpenAI /v1/models endpoint for real model list."""
        if not self._api_key:
            return self.list_models()
        try:
            client = self._get_client()
            resp = await client.models.list()
            models = []
            for m in resp.data:
                models.append({
                    "id": m.id,
                    "provider": "openai",
                    "owned_by": getattr(m, "owned_by", ""),
                    "created": getattr(m, "created", None),
                })
            return models if models else self.list_models()
        except Exception as e:
            logger.debug(f"Live model listing failed, using static: {e}")
            return self.list_models()

    async def generate(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> UnifiedResponse:
        client = self._get_client()
        start = time.time()
        try:
            native_msgs = self._convert_messages(messages)
            kwargs: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
            }
            if config.top_p != 1.0:
                kwargs["top_p"] = config.top_p
            if config.stop:
                kwargs["stop"] = config.stop
            if config.seed is not None:
                kwargs["seed"] = config.seed
            if config.tools:
                kwargs["tools"] = config.tools
                if config.tool_choice:
                    kwargs["tool_choice"] = config.tool_choice
            if config.json_schema:
                kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": config.json_schema,
                }
            elif config.json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            if config.reasoning_effort:
                kwargs["reasoning_effort"] = config.reasoning_effort

            resp = await client.chat.completions.create(**kwargs)
            latency = (time.time() - start) * 1000
            self._record_request(latency)

            choice = resp.choices[0]
            tool_calls = []
            if choice.message.tool_calls:
                for tc in choice.message.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    })

            return UnifiedResponse(
                text=choice.message.content or "",
                role="assistant",
                model=config.model,
                provider="openai",
                finish_reason=choice.finish_reason,
                tool_calls=tool_calls,
                usage={
                    "prompt_tokens": resp.usage.prompt_tokens if resp.usage else 0,
                    "completion_tokens": resp.usage.completion_tokens if resp.usage else 0,
                    "total_tokens": resp.usage.total_tokens if resp.usage else 0,
                },
                refusal=getattr(choice.message, "refusal", None),
                raw=resp,
                latency_ms=latency,
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"OpenAI generate error: {e}")
            raise

    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> AsyncIterator[StreamDelta]:
        client = self._get_client()
        start = time.time()
        try:
            native_msgs = self._convert_messages(messages)
            kwargs: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
                "stream": True,
            }
            if config.tools:
                kwargs["tools"] = config.tools
                if config.tool_choice:
                    kwargs["tool_choice"] = config.tool_choice
            if config.json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            if config.reasoning_effort:
                kwargs["reasoning_effort"] = config.reasoning_effort

            response = await client.chat.completions.create(**kwargs)
            async for chunk in response:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                sd = StreamDelta(
                    text=delta.content or "",
                    finish_reason=chunk.choices[0].finish_reason,
                )
                if delta.tool_calls:
                    tc = delta.tool_calls[0]
                    sd.tool_call_id = tc.id or ""
                    if tc.function:
                        sd.tool_name = tc.function.name or ""
                        sd.tool_args = tc.function.arguments or ""
                if hasattr(chunk, "usage") and chunk.usage:
                    sd.usage = {
                        "prompt_tokens": chunk.usage.prompt_tokens,
                        "completion_tokens": chunk.usage.completion_tokens,
                        "total_tokens": chunk.usage.total_tokens,
                    }
                yield sd
            latency = (time.time() - start) * 1000
            self._record_request(latency)
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"OpenAI stream error: {e}")
            raise

    def _convert_messages(self, messages: List[UnifiedMessage]) -> List[Dict]:
        result = []
        for msg in messages:
            role = msg.role
            if role == "developer":
                role = "developer"
            elif role == "system":
                role = "system"

            if isinstance(msg.content, list):
                parts = []
                for part in msg.content:
                    if isinstance(part, ContentPart):
                        if part.type == "text":
                            parts.append({"type": "text", "text": part.data})
                        elif part.type in ("image_url", "image_base64"):
                            url = part.data
                            if part.type == "image_base64":
                                mime = part.mime_type or "image/png"
                                url = f"data:{mime};base64,{part.data}"
                            parts.append({
                                "type": "image_url",
                                "image_url": {
                                    "url": url,
                                    "detail": part.detail or "auto",
                                },
                            })
                        elif part.type == "audio":
                            parts.append({
                                "type": "input_audio",
                                "input_audio": {
                                    "data": part.data,
                                    "format": part.mime_type or "wav",
                                },
                            })
                    elif isinstance(part, dict):
                        parts.append(part)
                    else:
                        parts.append({"type": "text", "text": str(part)})
                entry = {"role": role, "content": parts}
            else:
                entry = {"role": role, "content": str(msg.content)}

            if msg.name:
                entry["name"] = msg.name
            if msg.tool_call_id:
                entry["tool_call_id"] = msg.tool_call_id
            result.append(entry)
        return result
