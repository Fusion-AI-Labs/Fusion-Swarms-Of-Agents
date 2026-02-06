"""Deepgram TTS (Aura) — Cloud text-to-speech."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.deepgram_tts")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.deepgram.com/v1"

def _key():
    return os.environ.get("DEEPGRAM_API_KEY", "")


@register_tts
class DeepgramTTS(BaseTTSProvider):
    provider_id = "deepgram_tts"
    provider_name = "Deepgram Aura TTS"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("DEEPGRAM_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "aura-asteria-en",
                         model: str = "default", output_format: str = "mp3", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_name = self.config.get("sp_dg_tts_voice", voice)
        fmt = self.config.get("sp_dg_tts_format", output_format)
        encoding = {"wav": "linear16", "mp3": "mp3", "ogg": "opus"}.get(fmt, "mp3")

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{BASE}/speak",
                headers={"Authorization": f"Token {key}", "Content-Type": "application/json"},
                params={"model": voice_name, "encoding": encoding},
                json={"text": text})
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "aura-asteria-en", **kwargs):
        key = _key()
        voice_name = self.config.get("sp_dg_tts_voice", voice)
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", f"{BASE}/speak",
                headers={"Authorization": f"Token {key}", "Content-Type": "application/json"},
                params={"model": voice_name, "encoding": "linear16"},
                json={"text": text}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        return [
            {"id": "aura-asteria-en", "name": "Asteria", "gender": "F", "language": "en-US"},
            {"id": "aura-luna-en", "name": "Luna", "gender": "F", "language": "en-US"},
            {"id": "aura-stella-en", "name": "Stella", "gender": "F", "language": "en-US"},
            {"id": "aura-athena-en", "name": "Athena", "gender": "F", "language": "en-US"},
            {"id": "aura-hera-en", "name": "Hera", "gender": "F", "language": "en-US"},
            {"id": "aura-orion-en", "name": "Orion", "gender": "M", "language": "en-US"},
            {"id": "aura-arcas-en", "name": "Arcas", "gender": "M", "language": "en-US"},
            {"id": "aura-perseus-en", "name": "Perseus", "gender": "M", "language": "en-US"},
            {"id": "aura-angus-en", "name": "Angus", "gender": "M", "language": "en-IE"},
            {"id": "aura-orpheus-en", "name": "Orpheus", "gender": "M", "language": "en-US"},
            {"id": "aura-helios-en", "name": "Helios", "gender": "M", "language": "en-GB"},
            {"id": "aura-zeus-en", "name": "Zeus", "gender": "M", "language": "en-US"},
        ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "DEEPGRAM_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
