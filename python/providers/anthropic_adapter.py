"""
Anthropic Provider Adapter — Claude API integration.

Supports Messages API, streaming, tool use, vision, extended thinking,
prompt caching, and batch processing.
"""

import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionProviders.Anthropic")

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None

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


class AnthropicProvider(BaseProvider):
    """Anthropic Claude API provider."""

    MODEL_CAPS = {
        "claude-opus-4-5-20251101": {"vision": True, "tools": True, "thinking": True, "ctx": 200000},
        "claude-sonnet-4-20250514": {"vision": True, "tools": True, "thinking": True, "ctx": 200000},
        "claude-haiku-3-5-20241022": {"vision": True, "tools": True, "ctx": 200000},
        "claude-3-5-sonnet-20241022": {"vision": True, "tools": True, "ctx": 200000},
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(name="anthropic", api_key=api_key, base_url=base_url)
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self._client: Optional[Any] = None

    def _get_client(self):
        if self._client is None:
            if AsyncAnthropic is None:
                raise ImportError("anthropic package not installed. Install with: pip install anthropic")
            kwargs = {"api_key": self._api_key}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._client = AsyncAnthropic(**kwargs)
        return self._client

    def _get_default_model(self) -> Optional[str]:
        return "claude-haiku-3-5-20241022"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", False),
            vision=caps.get("vision", False),
            json_mode=True,
            structured_output=True,
            max_context=caps.get("ctx", 200000),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "anthropic", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]

    async def list_models_live(self) -> List[Dict[str, Any]]:
        """Query Anthropic API for available models."""
        if not self._api_key:
            return self.list_models()
        try:
            client = self._get_client()
            resp = await client.models.list(limit=100)
            models = []
            for m in resp.data:
                models.append({
                    "id": m.id,
                    "provider": "anthropic",
                    "display_name": getattr(m, "display_name", ""),
                    "created": getattr(m, "created_at", None),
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
            system_prompt, native_msgs = self._convert_messages(messages)
            kwargs: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
            }
            if system_prompt:
                kwargs["system"] = system_prompt
            if config.stop:
                kwargs["stop_sequences"] = config.stop
            if config.tools:
                kwargs["tools"] = self._convert_tools(config.tools)
                if config.tool_choice:
                    if config.tool_choice == "required":
                        kwargs["tool_choice"] = {"type": "any"}
                    elif config.tool_choice == "none":
                        kwargs["tool_choice"] = {"type": "none"}
                    elif config.tool_choice == "auto":
                        kwargs["tool_choice"] = {"type": "auto"}
                    else:
                        kwargs["tool_choice"] = {"type": "tool", "name": config.tool_choice}

            resp = await client.messages.create(**kwargs)
            latency = (time.time() - start) * 1000
            self._record_request(latency)

            text = ""
            thinking = ""
            tool_calls = []
            for block in resp.content:
                if block.type == "text":
                    text += block.text
                elif block.type == "thinking":
                    thinking += block.text
                elif block.type == "tool_use":
                    tool_calls.append({
                        "id": block.id,
                        "type": "function",
                        "function": {
                            "name": block.name,
                            "arguments": (
                                block.input if isinstance(block.input, str)
                                else __import__("json").dumps(block.input)
                            ),
                        },
                    })

            return UnifiedResponse(
                text=text,
                role="assistant",
                model=config.model,
                provider="anthropic",
                finish_reason=resp.stop_reason,
                tool_calls=tool_calls,
                usage={
                    "prompt_tokens": resp.usage.input_tokens,
                    "completion_tokens": resp.usage.output_tokens,
                    "total_tokens": resp.usage.input_tokens + resp.usage.output_tokens,
                },
                reasoning=thinking or None,
                raw=resp,
                latency_ms=latency,
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Anthropic generate error: {e}")
            raise

    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> AsyncIterator[StreamDelta]:
        client = self._get_client()
        start = time.time()
        try:
            system_prompt, native_msgs = self._convert_messages(messages)
            kwargs: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "stream": True,
            }
            if system_prompt:
                kwargs["system"] = system_prompt
            if config.tools:
                kwargs["tools"] = self._convert_tools(config.tools)

            async with client.messages.stream(**kwargs) as stream:
                async for event in stream:
                    if hasattr(event, "type"):
                        if event.type == "content_block_delta":
                            delta = event.delta
                            if hasattr(delta, "text"):
                                yield StreamDelta(text=delta.text)
                            elif hasattr(delta, "partial_json"):
                                yield StreamDelta(tool_args=delta.partial_json)
                            elif hasattr(delta, "thinking"):
                                yield StreamDelta(reasoning=delta.thinking)
                        elif event.type == "message_delta":
                            yield StreamDelta(
                                finish_reason=getattr(event, "stop_reason", None),
                                usage={
                                    "completion_tokens": getattr(
                                        getattr(event, "usage", None),
                                        "output_tokens", 0
                                    ),
                                },
                            )
            latency = (time.time() - start) * 1000
            self._record_request(latency)
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Anthropic stream error: {e}")
            raise

    def _convert_messages(self, messages: List[UnifiedMessage]):
        """Convert to Anthropic format, extracting system prompt separately."""
        system_prompt = ""
        native = []
        for msg in messages:
            if msg.role in ("system", "developer"):
                system_prompt += (str(msg.content) + "\n")
                continue
            if isinstance(msg.content, list):
                parts = []
                for part in msg.content:
                    if isinstance(part, ContentPart):
                        if part.type == "text":
                            parts.append({"type": "text", "text": part.data})
                        elif part.type in ("image_url", "image_base64"):
                            if part.type == "image_url":
                                parts.append({
                                    "type": "image",
                                    "source": {"type": "url", "url": part.data},
                                })
                            else:
                                parts.append({
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": part.mime_type or "image/png",
                                        "data": part.data,
                                    },
                                })
                    elif isinstance(part, dict):
                        parts.append(part)
                    else:
                        parts.append({"type": "text", "text": str(part)})
                entry = {"role": msg.role, "content": parts}
            else:
                entry = {"role": msg.role, "content": str(msg.content)}

            if msg.role == "tool":
                entry = {
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": msg.tool_call_id or "",
                        "content": str(msg.content),
                    }],
                }
            native.append(entry)
        return system_prompt.strip(), native

    def _convert_tools(self, tools: List[Dict]) -> List[Dict]:
        """Convert OpenAI-format tools to Anthropic format."""
        result = []
        for tool in tools:
            if tool.get("type") == "function":
                fn = tool["function"]
                result.append({
                    "name": fn["name"],
                    "description": fn.get("description", ""),
                    "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
                })
            else:
                result.append(tool)
        return result
