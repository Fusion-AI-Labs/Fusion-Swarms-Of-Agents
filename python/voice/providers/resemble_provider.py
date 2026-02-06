"""Resemble.ai — Cloud TTS with voice cloning."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.resemble")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://app.resemble.ai/api/v2"

def _key():
    return os.environ.get("RESEMBLE_API_KEY", "")


@register_tts
class ResembleTTS(BaseTTSProvider):
    provider_id = "resemble"
    provider_name = "Resemble.ai"
    provider_type = "cloud"
    supports_streaming = True
    supports_ssml = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("RESEMBLE_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_uuid = self.config.get("sp_resemble_voice", voice)
        project = self.config.get("sp_resemble_project", "")

        async with httpx.AsyncClient(timeout=30) as c:
            # Create clip
            r = await c.post(f"{BASE}/projects/{project}/clips",
                headers={"Authorization": f"Token token={key}", "Content-Type": "application/json"},
                json={"data": {"title": "tts", "body": text, "voice_uuid": voice_uuid, "is_archived": False}})
            r.raise_for_status()
            clip = r.json().get("item", {})
            audio_url = clip.get("audio_src", "")

            if not audio_url:
                # Poll for audio
                clip_uuid = clip.get("uuid", "")
                for _ in range(60):
                    r2 = await c.get(f"{BASE}/projects/{project}/clips/{clip_uuid}",
                        headers={"Authorization": f"Token token={key}"})
                    r2.raise_for_status()
                    audio_url = r2.json().get("item", {}).get("audio_src", "")
                    if audio_url: break
                    await asyncio.sleep(1)

            if audio_url:
                ar = await c.get(audio_url)
                return ar.content
            return b""

    async def synthesize_stream(self, text: str, voice: str = "default", **kwargs):
        key = _key()
        voice_uuid = self.config.get("sp_resemble_voice", voice)
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", f"{BASE}/speech/stream",
                headers={"Authorization": f"Token token={key}", "Content-Type": "application/json"},
                json={"data": text, "voice_uuid": voice_uuid}) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/voices", headers={"Authorization": f"Token token={key}"})
                r.raise_for_status()
                return [{"id": v.get("uuid",""), "name": v.get("name",""),
                         "gender": "U", "language": "en"}
                        for v in r.json().get("items", [])[:20]]
        except:
            return []

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "RESEMBLE_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
