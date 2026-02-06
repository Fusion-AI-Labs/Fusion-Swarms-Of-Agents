"""Azure Cognitive Services — Cloud STT via REST API."""

import asyncio
import logging
import os
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.azure_stt")

try:
    import httpx
except ImportError:
    httpx = None


def _key():
    return os.environ.get("AZURE_SPEECH_KEY", "")

def _region():
    return os.environ.get("AZURE_SPEECH_REGION", "eastus")


@register_stt
class AzureSTT(BaseSTTProvider):
    provider_id = "azure_stt"
    provider_name = "Azure STT"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("AZURE_SPEECH_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en-US", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        region = self.config.get("sp_azure_region", _region())
        lang = self.config.get("sp_azure_stt_lang", language)
        mode = self.config.get("sp_azure_stt_mode", "conversation")  # conversation, dictation, interactive

        mime = {"wav": "audio/wav", "ogg": "audio/ogg", "webm": "audio/webm"}.get(audio_format, "audio/wav")
        url = f"https://{region}.stt.speech.microsoft.com/speech/recognition/{mode}/cognitiveservices/v1"

        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(url, headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": f"{mime}; codecs=audio/pcm; samplerate=16000",
                "Accept": "application/json",
            }, params={"language": lang, "format": "detailed"}, content=audio_data)
            r.raise_for_status()
            data = r.json()

        status = data.get("RecognitionStatus", "")
        if status != "Success":
            return {"text": "", "segments": [], "language": lang, "duration": 0.0, "provider": self.provider_id}

        nbest = data.get("NBest", [{}])
        best = nbest[0] if nbest else {}
        text = best.get("Display", data.get("DisplayText", ""))
        words = best.get("Words", [])
        segs = [{"word": w["Word"], "start": w.get("Offset", 0) / 10_000_000,
                 "end": (w.get("Offset", 0) + w.get("Duration", 0)) / 10_000_000,
                 "confidence": w.get("Confidence", 0)} for w in words]

        return {"text": text, "segments": segs, "language": lang,
                "duration": data.get("Duration", 0) / 10_000_000, "provider": self.provider_id}

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "AZURE_SPEECH_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
