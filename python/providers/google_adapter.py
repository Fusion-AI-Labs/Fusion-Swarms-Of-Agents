"""
Google Provider Adapter — Gemini API integration.

Supports Gemini models with multimodal, grounding, code execution,
streaming, and tool calling.
"""

import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionProviders.Google")

try:
    import google.generativeai as genai
except ImportError:
    genai = None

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


class GoogleProvider(BaseProvider):
    """Google Gemini API provider."""

    MODEL_CAPS = {
        "gemini-2.5-pro": {"vision": True, "tools": True, "ctx": 1048576, "thinking": True},
        "gemini-2.5-flash": {"vision": True, "tools": True, "ctx": 1048576, "thinking": True},
        "gemini-2.0-flash": {"vision": True, "tools": True, "ctx": 1048576},
        "gemini-3-pro-preview": {"vision": True, "tools": True, "ctx": 1048576, "thinking": True},
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(name="google", api_key=api_key, base_url=base_url)
        self._api_key = api_key or os.environ.get("GOOGLE_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
        self._configured = False

    def _ensure_configured(self):
        if not self._configured and genai is not None:
            genai.configure(api_key=self._api_key)
            self._configured = True

    def _get_default_model(self) -> Optional[str]:
        return "gemini-2.5-flash"

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        caps = self.MODEL_CAPS.get(model, {})
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.extend([Modality.IMAGE, Modality.AUDIO, Modality.VIDEO])
        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", True),
            audio_input=True,
            embeddings=True,
            json_mode=True,
            structured_output=True,
            max_context=caps.get("ctx", 1048576),
            supported_modalities=modalities,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m, "provider": "google", "capabilities": c}
            for m, c in self.MODEL_CAPS.items()
        ]

    async def list_models_live(self) -> List[Dict[str, Any]]:
        """Query Google Generative AI API for available models."""
        if not self._api_key or genai is None:
            return self.list_models()
        try:
            self._ensure_configured()
            models = []
            for m in genai.list_models():
                name = getattr(m, "name", "")
                # Filter to generative models only
                if "generateContent" in getattr(m, "supported_generation_methods", []):
                    model_id = name.replace("models/", "") if name.startswith("models/") else name
                    models.append({
                        "id": model_id,
                        "provider": "google",
                        "display_name": getattr(m, "display_name", ""),
                        "description": getattr(m, "description", ""),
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
        if genai is None:
            raise ImportError("google-generativeai package not installed")
        self._ensure_configured()
        start = time.time()
        try:
            model = genai.GenerativeModel(config.model)
            contents = self._convert_messages(messages)
            gen_config = {
                "temperature": config.temperature,
                "max_output_tokens": config.max_tokens,
            }
            if config.top_p != 1.0:
                gen_config["top_p"] = config.top_p
            if config.stop:
                gen_config["stop_sequences"] = config.stop
            if config.json_mode:
                gen_config["response_mime_type"] = "application/json"

            tools = None
            if config.tools:
                tools = self._convert_tools(config.tools)

            resp = await model.generate_content_async(
                contents,
                generation_config=gen_config,
                tools=tools,
            )
            latency = (time.time() - start) * 1000
            self._record_request(latency)

            text = ""
            tool_calls = []
            if resp.candidates:
                for part in resp.candidates[0].content.parts:
                    if hasattr(part, "text") and part.text:
                        text += part.text
                    if hasattr(part, "function_call") and part.function_call:
                        fc = part.function_call
                        tool_calls.append({
                            "id": f"call_{hash(fc.name) % 100000:05d}",
                            "type": "function",
                            "function": {
                                "name": fc.name,
                                "arguments": __import__("json").dumps(dict(fc.args)),
                            },
                        })

            usage = {}
            if hasattr(resp, "usage_metadata") and resp.usage_metadata:
                um = resp.usage_metadata
                usage = {
                    "prompt_tokens": getattr(um, "prompt_token_count", 0),
                    "completion_tokens": getattr(um, "candidates_token_count", 0),
                    "total_tokens": getattr(um, "total_token_count", 0),
                }

            return UnifiedResponse(
                text=text,
                model=config.model,
                provider="google",
                finish_reason=resp.candidates[0].finish_reason.name if resp.candidates else None,
                tool_calls=tool_calls,
                usage=usage,
                raw=resp,
                latency_ms=latency,
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Google generate error: {e}")
            raise

    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> AsyncIterator[StreamDelta]:
        if genai is None:
            raise ImportError("google-generativeai package not installed")
        self._ensure_configured()
        start = time.time()
        try:
            model = genai.GenerativeModel(config.model)
            contents = self._convert_messages(messages)
            gen_config = {
                "temperature": config.temperature,
                "max_output_tokens": config.max_tokens,
            }

            resp = await model.generate_content_async(
                contents,
                generation_config=gen_config,
                stream=True,
            )
            async for chunk in resp:
                if chunk.text:
                    yield StreamDelta(text=chunk.text)
            latency = (time.time() - start) * 1000
            self._record_request(latency)
        except Exception as e:
            latency = (time.time() - start) * 1000
            self._record_request(latency, error=True)
            logger.error(f"Google stream error: {e}")
            raise

    def _convert_messages(self, messages: List[UnifiedMessage]) -> List[Dict]:
        contents = []
        system_text = ""
        for msg in messages:
            if msg.role in ("system", "developer"):
                system_text += str(msg.content) + "\n"
                continue
            role = "user" if msg.role == "user" else "model"
            if isinstance(msg.content, str):
                contents.append({"role": role, "parts": [{"text": msg.content}]})
            elif isinstance(msg.content, list):
                parts = []
                for part in msg.content:
                    if isinstance(part, ContentPart):
                        if part.type == "text":
                            parts.append({"text": part.data})
                        elif part.type in ("image_url", "image_base64"):
                            parts.append({
                                "inline_data": {
                                    "mime_type": part.mime_type or "image/png",
                                    "data": part.data,
                                }
                            })
                    elif isinstance(part, dict):
                        parts.append(part)
                    else:
                        parts.append({"text": str(part)})
                contents.append({"role": role, "parts": parts})
        if system_text and contents:
            first_parts = contents[0].get("parts", [])
            first_parts.insert(0, {"text": f"[System Instructions]\n{system_text.strip()}\n\n"})
        return contents

    def _convert_tools(self, tools: List[Dict]) -> List:
        declarations = []
        for tool in tools:
            if tool.get("type") == "function":
                fn = tool["function"]
                declarations.append({
                    "name": fn["name"],
                    "description": fn.get("description", ""),
                    "parameters": fn.get("parameters", {}),
                })
        if declarations:
            return [{"function_declarations": declarations}]
        return []
