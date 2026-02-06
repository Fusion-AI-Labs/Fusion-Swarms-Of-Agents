"""Google Cloud TTS — Cloud text-to-speech via REST API."""

import asyncio
import base64
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.google_tts")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://texttospeech.googleapis.com/v1"

def _key():
    return os.environ.get("GOOGLE_API_KEY", "") or os.environ.get("GOOGLE_CLOUD_API_KEY", "")


@register_tts
class GoogleTTS(BaseTTSProvider):
    provider_id = "google_tts"
    provider_name = "Google Cloud TTS"
    provider_type = "cloud"
    supports_streaming = False
    supports_ssml = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("GOOGLE_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "en-US-Neural2-F",
                         model: str = "default", output_format: str = "mp3", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        voice_name = self.config.get("sp_google_tts_voice", voice)
        lang = self.config.get("sp_google_tts_lang", "en-US")
        pitch = float(self.config.get("sp_google_tts_pitch", 0))
        rate = float(self.config.get("sp_google_tts_rate", 1.0))
        encoding = {"wav": "LINEAR16", "mp3": "MP3", "ogg": "OGG_OPUS"}.get(output_format, "MP3")

        body = {
            "input": {"text": text},
            "voice": {"languageCode": lang, "name": voice_name},
            "audioConfig": {"audioEncoding": encoding, "pitch": pitch, "speakingRate": rate},
        }
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{BASE}/text:synthesize", params={"key": key}, json=body)
            r.raise_for_status()
            audio_b64 = r.json().get("audioContent", "")
            return base64.b64decode(audio_b64)

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/voices", params={"key": key, "languageCode": "en"})
                r.raise_for_status()
                return [{"id": v["name"], "name": v["name"],
                         "gender": v.get("ssmlGender","NEUTRAL"), "language": v.get("languageCodes",["en"])[0]}
                        for v in r.json().get("voices", [])[:30]]
        except:
            return [
                {"id": "en-US-Neural2-F", "name": "Neural2 Female", "gender": "F", "language": "en-US"},
                {"id": "en-US-Neural2-D", "name": "Neural2 Male", "gender": "M", "language": "en-US"},
                {"id": "en-US-Studio-O", "name": "Studio Female", "gender": "F", "language": "en-US"},
                {"id": "en-US-Studio-Q", "name": "Studio Male", "gender": "M", "language": "en-US"},
            ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "GOOGLE_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
