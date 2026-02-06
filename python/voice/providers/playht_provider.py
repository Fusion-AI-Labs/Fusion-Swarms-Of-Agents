"""Play.ht — Cloud TTS with ultra-realistic voices."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.playht")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.play.ht/api/v2"

def _key():
    return os.environ.get("PLAYHT_API_KEY", "")

def _user():
    return os.environ.get("PLAYHT_USER_ID", "")


@register_tts
class PlayHTTTS(BaseTTSProvider):
    provider_id = "playht"
    provider_name = "Play.ht"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key()) and bool(_user())
        if not self._ready: logger.warning("PLAYHT_API_KEY or PLAYHT_USER_ID not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "s3://voice-cloning-zero-shot/775ae416-49bb-4fb6-bd45-740f205d3720/sadfsd/manifest.json",
                         model: str = "PlayHT2.0-turbo", output_format: str = "mp3", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key, uid = _key(), _user()
        voice_id = self.config.get("sp_playht_voice", voice)
        quality = self.config.get("sp_playht_quality", "premium")
        speed = float(self.config.get("sp_playht_speed", 1.0))
        fmt = self.config.get("sp_playht_format", output_format)

        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(f"{BASE}/tts",
                headers={"Authorization": f"Bearer {key}", "X-User-ID": uid, "Content-Type": "application/json"},
                json={"text": text, "voice": voice_id, "quality": quality, "output_format": fmt,
                      "speed": speed, "sample_rate": 24000})
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "default", **kwargs):
        key, uid = _key(), _user()
        voice_id = self.config.get("sp_playht_voice", voice)
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", f"{BASE}/tts/stream",
                headers={"Authorization": f"Bearer {key}", "X-User-ID": uid, "Content-Type": "application/json"},
                json={"text": text, "voice": voice_id, "output_format": "raw", "sample_rate": 24000}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        key, uid = _key(), _user()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/voices",
                    headers={"Authorization": f"Bearer {key}", "X-User-ID": uid})
                r.raise_for_status()
                return [{"id": v.get("id",""), "name": v.get("name",""),
                         "gender": v.get("gender","U"), "language": v.get("language_code","en")}
                        for v in r.json()[:30]]
        except:
            return [{"id": "jennifer", "name": "Jennifer", "gender": "F", "language": "en-US"}]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key()) and bool(_user())
        return {"ok": ok, "message": "credentials set" if ok else "PLAYHT_API_KEY/PLAYHT_USER_ID missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
