"""Deepgram STT — Cloud speech-to-text with real-time streaming."""

import asyncio
import base64
import logging
import os
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.deepgram_stt")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.deepgram.com/v1"

def _key():
    return os.environ.get("DEEPGRAM_API_KEY", "")


@register_stt
class DeepgramSTT(BaseSTTProvider):
    provider_id = "deepgram_stt"
    provider_name = "Deepgram STT"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("DEEPGRAM_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        model = self.config.get("sp_dg_stt_model", "nova-2")
        lang = self.config.get("sp_dg_lang", language)
        smart_format = self.config.get("sp_dg_smart_format", True)
        diarize = self.config.get("sp_dg_diarize", False)
        punctuate = self.config.get("sp_dg_punctuate", True)

        mime = {"wav": "audio/wav", "mp3": "audio/mpeg", "webm": "audio/webm",
                "ogg": "audio/ogg", "flac": "audio/flac"}.get(audio_format, "audio/wav")

        params = {"model": model, "language": lang, "smart_format": str(smart_format).lower(),
                  "punctuate": str(punctuate).lower(), "diarize": str(diarize).lower()}

        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(f"{BASE}/listen",
                headers={"Authorization": f"Token {key}", "Content-Type": mime},
                params=params, content=audio_data)
            r.raise_for_status()
            data = r.json()

        result = data.get("results", {})
        channels = result.get("channels", [{}])
        alt = channels[0].get("alternatives", [{}])[0] if channels else {}
        text = alt.get("transcript", "")
        words = alt.get("words", [])
        segs = [{"word": w["word"], "start": w["start"], "end": w["end"],
                 "confidence": w["confidence"]} for w in words]

        return {"text": text, "segments": segs, "language": lang,
                "duration": result.get("metadata", {}).get("duration", 0.0), "provider": self.provider_id}

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        """Deepgram supports WebSocket streaming — simplified REST fallback."""
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "DEEPGRAM_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
