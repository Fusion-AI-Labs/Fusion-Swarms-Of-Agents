"""WellSaid Labs — Cloud TTS with enterprise voices."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.wellsaid")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.wellsaidlabs.com/v1"

def _key():
    return os.environ.get("WELLSAID_API_KEY", "")


@register_tts
class WellSaidTTS(BaseTTSProvider):
    provider_id = "wellsaid"
    provider_name = "WellSaid Labs"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("WELLSAID_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "1", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        speaker_id = self.config.get("sp_wellsaid_speaker", voice)

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{BASE}/tts/stream",
                headers={"X-Api-Key": key, "Content-Type": "application/json", "Accept": "audio/wav"},
                json={"text": text, "speaker_id": speaker_id})
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "1", **kwargs):
        key = _key()
        speaker_id = self.config.get("sp_wellsaid_speaker", voice)
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", f"{BASE}/tts/stream",
                headers={"X-Api-Key": key, "Content-Type": "application/json", "Accept": "audio/wav"},
                json={"text": text, "speaker_id": speaker_id}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/speakers", headers={"X-Api-Key": key})
                r.raise_for_status()
                return [{"id": str(v.get("speaker_id","")), "name": v.get("name",""),
                         "gender": v.get("gender","U"), "language": v.get("locale","en")}
                        for v in r.json()[:30]]
        except:
            return [{"id": "1", "name": "Wade", "gender": "M", "language": "en-US"},
                    {"id": "2", "name": "Ava", "gender": "F", "language": "en-US"}]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "WELLSAID_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
