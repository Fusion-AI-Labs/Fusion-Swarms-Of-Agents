"""Murf.ai — Cloud TTS with studio-quality AI voices."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.murf")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.murf.ai/v1"

def _key():
    return os.environ.get("MURF_API_KEY", "")


@register_tts
class MurfTTS(BaseTTSProvider):
    provider_id = "murf"
    provider_name = "Murf.ai"
    provider_type = "cloud"
    supports_streaming = False
    supports_ssml = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("MURF_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "en-US-natalie",
                         model: str = "default", output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_id = self.config.get("sp_murf_voice", voice)
        style = self.config.get("sp_murf_style", "Conversational")
        rate = int(self.config.get("sp_murf_rate", 0))
        pitch = int(self.config.get("sp_murf_pitch", 0))
        fmt = {"wav": "WAV", "mp3": "MP3", "flac": "FLAC"}.get(output_format, "WAV")

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{BASE}/speech/generate",
                headers={"api-key": key, "Content-Type": "application/json"},
                json={"voiceId": voice_id, "text": text, "style": style,
                      "rate": rate, "pitch": pitch, "format": fmt, "sampleRate": 24000})
            r.raise_for_status()
            data = r.json()
            audio_url = data.get("audioFile", "")
            if audio_url:
                ar = await c.get(audio_url)
                ar.raise_for_status()
                return ar.content
            return b""

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/voices",
                    headers={"api-key": key})
                r.raise_for_status()
                return [{"id": v.get("voiceId",""), "name": v.get("displayName",""),
                         "gender": v.get("gender","U"), "language": v.get("locale","en")}
                        for v in r.json()[:30]]
        except:
            return [
                {"id": "en-US-natalie", "name": "Natalie", "gender": "F", "language": "en-US"},
                {"id": "en-US-miles", "name": "Miles", "gender": "M", "language": "en-US"},
            ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "MURF_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
