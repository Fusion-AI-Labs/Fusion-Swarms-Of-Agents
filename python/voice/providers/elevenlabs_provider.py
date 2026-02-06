"""ElevenLabs — Premium cloud TTS with voice cloning."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.elevenlabs")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.elevenlabs.io/v1"

def _key():
    return os.environ.get("ELEVENLABS_API_KEY", "")


@register_tts
class ElevenLabsTTS(BaseTTSProvider):
    provider_id = "elevenlabs"
    provider_name = "ElevenLabs"
    provider_type = "cloud"
    supports_streaming = True
    supports_ssml = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("ELEVENLABS_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "21m00Tcm4TlvDq8ikWAM",
                         model: str = "eleven_multilingual_v2", output_format: str = "mp3",
                         **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_id = self.config.get("elevenlabs_voice_id", voice)
        el_model = self.config.get("sp_el_model", model)
        stability = float(self.config.get("sp_el_stability", 0.5))
        similarity = float(self.config.get("sp_el_similarity", 0.75))
        style = float(self.config.get("sp_el_style", 0.0))
        fmt = self.config.get("sp_el_format", "mp3_44100_128")

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{BASE}/text-to-speech/{voice_id}",
                headers={"xi-api-key": key, "Content-Type": "application/json"},
                params={"output_format": fmt},
                json={"text": text, "model_id": el_model,
                      "voice_settings": {"stability": stability, "similarity_boost": similarity, "style": style}})
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "21m00Tcm4TlvDq8ikWAM", **kwargs):
        key = _key()
        voice_id = self.config.get("elevenlabs_voice_id", voice)
        el_model = self.config.get("sp_el_model", "eleven_multilingual_v2")
        stability = float(self.config.get("sp_el_stability", 0.5))
        similarity = float(self.config.get("sp_el_similarity", 0.75))

        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", f"{BASE}/text-to-speech/{voice_id}/stream",
                headers={"xi-api-key": key, "Content-Type": "application/json"},
                json={"text": text, "model_id": el_model,
                      "voice_settings": {"stability": stability, "similarity_boost": similarity}}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/voices", headers={"xi-api-key": key})
                r.raise_for_status()
                return [{"id": v["voice_id"], "name": v["name"],
                         "gender": v.get("labels", {}).get("gender", "U"),
                         "language": v.get("labels", {}).get("accent", "en")}
                        for v in r.json().get("voices", [])]
        except:
            return [{"id": "21m00Tcm4TlvDq8ikWAM", "name": "Rachel", "gender": "F", "language": "en"},
                    {"id": "AZnzlk1XvdvUeBnXmlld", "name": "Domi", "gender": "F", "language": "en"},
                    {"id": "EXAVITQu4vr4xnSDxMaL", "name": "Bella", "gender": "F", "language": "en"},
                    {"id": "ErXwobaYiN019PkySvjV", "name": "Antoni", "gender": "M", "language": "en"}]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        key = _key()
        if not key: return {"ok": False, "message": "ELEVENLABS_API_KEY missing", "latency_ms": 0}
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{BASE}/user/subscription", headers={"xi-api-key": key})
                ok = r.status_code == 200
                return {"ok": ok, "message": "connected" if ok else f"HTTP {r.status_code}",
                        "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}
