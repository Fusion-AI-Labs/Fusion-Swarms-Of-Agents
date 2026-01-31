"""
Ollama Provider Adapter — Local model management and generation.

Supports local model listing, streaming, vision, Modelfile creation,
and full compatibility with the unified provider interface.
"""

import json
import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionProviders.Ollama")

try:
    import aiohttp
except ImportError:
    aiohttp = None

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


class OllamaProvider(BaseProvider):
    """Ollama local model provider."""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(name="ollama", api_key=api_key, base_url=base_url)
        self._base_url = base_url or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        self._models_cache: List[Dict] = []
        self._cache_time: float = 0.0

    def _get_default_model(self) -> Optional[str]:
        return "llama3.2:latest"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        is_vision = any(v in model.lower() for v in ["llava", "vision", "minicpm"])
        modalities = [Modality.TEXT]
        if is_vision:
            modalities.append(Modality.IMAGE)
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=True,
            vision=is_vision,
            json_mode=True,
            max_context=128000,
            supported_modalities=modalities,
        )

    async def list_models(self) -> List[Dict[str, Any]]:
        if time.time() - self._cache_time < 60 and self._models_cache:
            return self._models_cache
        try:
            if aiohttp is None:
                return []
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self._base_url}/api/tags") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self._models_cache = [
                            {
                                "id": m["name"],
                                "provider": "ollama",
                                "size": m.get("size", 0),
                                "modified": m.get("modified_at", ""),
                            }
                            for m in data.get("models", [])
                        ]
                        self._cache_time = time.time()
        except Exception as e:
            logger.warning(f"Failed to list Ollama models: {e}")
        return self._models_cache

    async def generate(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> UnifiedResponse:
        if aiohttp is None:
            raise ImportError("aiohttp not installed. Install with: pip install aiohttp")
        start = time.time()
        try:
            native_msgs = self._convert_messages(messages)
            payload: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "stream": False,
                "options": {
                    "temperature": config.temperature,
                    "num_predict": config.max_tokens,
                },
            }
            if config.json_mode:
                payload["format"] = "json"
            if config.tools:
                payload["tools"] = config.tools

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._base_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=300),
                ) as resp:
                    data = await resp.json()

            latency = (time.time() - start) * 1000
            self._record_request(latency)

            msg = data.get("message", {})
            tool_calls = []
            if msg.get("tool_calls"):
                for tc in msg["tool_calls"]:
                    fn = tc.get("function", {})
                    tool_calls.append({
                        "id": f"call_{hash(fn.get('name', '')) % 100000:05d}",
                        "type": "function",
                        "function": {
                            "name": fn.get("name", ""),
                            "arguments": json.dumps(fn.get("arguments", {})),
                        },
                    })

            return UnifiedResponse(
                text=msg.get("content", ""),
                model=config.model,
                provider="ollama",
                finish_reason="stop" if data.get("done") else None,
                tool_calls=tool_calls,
                usage={
                    "prompt_tokens": data.get("prompt_eval_count", 0),
                    "completion_tokens": data.get("eval_count", 0),
                    "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
                },
                raw=data,
                latency_ms=latency,
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Ollama generate error: {e}")
            raise

    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> AsyncIterator[StreamDelta]:
        if aiohttp is None:
            raise ImportError("aiohttp not installed")
        start = time.time()
        try:
            native_msgs = self._convert_messages(messages)
            payload: Dict[str, Any] = {
                "model": config.model,
                "messages": native_msgs,
                "stream": True,
                "options": {
                    "temperature": config.temperature,
                    "num_predict": config.max_tokens,
                },
            }
            if config.json_mode:
                payload["format"] = "json"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._base_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=300),
                ) as resp:
                    async for line in resp.content:
                        line = line.decode("utf-8").strip()
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                            msg = data.get("message", {})
                            yield StreamDelta(
                                text=msg.get("content", ""),
                                finish_reason="stop" if data.get("done") else None,
                            )
                            if data.get("done"):
                                yield StreamDelta(
                                    finish_reason="stop",
                                    usage={
                                        "prompt_tokens": data.get("prompt_eval_count", 0),
                                        "completion_tokens": data.get("eval_count", 0),
                                        "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
                                    },
                                )
                        except json.JSONDecodeError:
                            continue
            latency = (time.time() - start) * 1000
            self._record_request(latency)
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Ollama stream error: {e}")
            raise

    def _convert_messages(self, messages: List[UnifiedMessage]) -> List[Dict]:
        result = []
        for msg in messages:
            role = msg.role
            if role == "developer":
                role = "system"
            entry: Dict[str, Any] = {"role": role, "content": ""}

            if isinstance(msg.content, str):
                entry["content"] = msg.content
            elif isinstance(msg.content, list):
                texts = []
                images = []
                for part in msg.content:
                    if isinstance(part, ContentPart):
                        if part.type == "text":
                            texts.append(part.data)
                        elif part.type == "image_base64":
                            images.append(part.data)
                    elif isinstance(part, dict):
                        if part.get("type") == "text":
                            texts.append(part.get("text", ""))
                    else:
                        texts.append(str(part))
                entry["content"] = "\n".join(texts)
                if images:
                    entry["images"] = images
            result.append(entry)
        return result
