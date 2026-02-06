"""Google Cloud STT — Cloud speech-to-text via REST API."""

import asyncio
import base64
import logging
import os
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.google_stt")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://speech.googleapis.com/v1"

def _key():
    return os.environ.get("GOOGLE_API_KEY", "") or os.environ.get("GOOGLE_CLOUD_API_KEY", "")


@register_stt
class GoogleSTT(BaseSTTProvider):
    provider_id = "google_stt"
    provider_name = "Google Cloud STT"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("GOOGLE_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en-US", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        lang = self.config.get("sp_google_stt_lang", language)
        model = self.config.get("sp_google_stt_model", "latest_long")
        enhanced = self.config.get("sp_google_stt_enhanced", True)
        diarize = self.config.get("sp_google_stt_diarize", False)

        encoding = {"wav": "LINEAR16", "flac": "FLAC", "mp3": "MP3",
                     "ogg": "OGG_OPUS", "webm": "WEBM_OPUS"}.get(audio_format, "LINEAR16")
        b64 = base64.b64encode(audio_data).decode()

        body = {
            "config": {
                "encoding": encoding,
                "sampleRateHertz": 16000,
                "languageCode": lang,
                "model": model,
                "useEnhanced": enhanced,
                "enableAutomaticPunctuation": True,
                "enableWordTimeOffsets": True,
            },
            "audio": {"content": b64},
        }
        if diarize:
            body["config"]["diarizationConfig"] = {"enableSpeakerDiarization": True, "minSpeakerCount": 1, "maxSpeakerCount": 6}

        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(f"{BASE}/speech:recognize", params={"key": key}, json=body)
            r.raise_for_status()
            data = r.json()

        results = data.get("results", [])
        text_parts, segs = [], []
        for res in results:
            alts = res.get("alternatives", [{}])
            best = alts[0] if alts else {}
            text_parts.append(best.get("transcript", ""))
            for w in best.get("words", []):
                segs.append({"word": w.get("word",""), "start": float(w.get("startTime","0s").rstrip("s")),
                             "end": float(w.get("endTime","0s").rstrip("s")), "confidence": best.get("confidence",0)})

        return {"text": " ".join(text_parts).strip(), "segments": segs, "language": lang,
                "duration": segs[-1]["end"] if segs else 0.0, "provider": self.provider_id}

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "GOOGLE_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
