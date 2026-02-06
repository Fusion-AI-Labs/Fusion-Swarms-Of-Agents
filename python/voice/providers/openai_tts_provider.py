"""OpenAI TTS — Cloud text-to-speech via OpenAI API."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.openai_tts")

try:
    import httpx
except ImportError:
    httpx = None


def _key():
    return os.environ.get("OPENAI_API_KEY", "")


@register_tts
class OpenAITTS(BaseTTSProvider):
    provider_id = "openai_tts"
    provider_name = "OpenAI TTS"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("OPENAI_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "alloy", model: str = "tts-1",
                         output_format: str = "mp3", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_name = self.config.get("openai_voice", voice)
        tts_model = self.config.get("sp_openai_tts_model", model)
        speed = float(self.config.get("sp_openai_tts_speed", 1.0))
        fmt = self.config.get("sp_openai_tts_format", output_format)

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post("https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": tts_model, "input": text, "voice": voice_name,
                      "response_format": fmt, "speed": speed})
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "alloy", **kwargs):
        key = _key()
        voice_name = self.config.get("openai_voice", voice)
        tts_model = self.config.get("sp_openai_tts_model", "tts-1")
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", "https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": tts_model, "input": text, "voice": voice_name,
                      "response_format": "pcm"}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        return [
            {"id": "alloy", "name": "Alloy", "gender": "N", "language": "multi"},
            {"id": "echo", "name": "Echo", "gender": "M", "language": "multi"},
            {"id": "fable", "name": "Fable", "gender": "M", "language": "multi"},
            {"id": "onyx", "name": "Onyx", "gender": "M", "language": "multi"},
            {"id": "nova", "name": "Nova", "gender": "F", "language": "multi"},
            {"id": "shimmer", "name": "Shimmer", "gender": "F", "language": "multi"},
            {"id": "ash", "name": "Ash", "gender": "M", "language": "multi"},
            {"id": "coral", "name": "Coral", "gender": "F", "language": "multi"},
            {"id": "sage", "name": "Sage", "gender": "N", "language": "multi"},
        ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "OPENAI_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
