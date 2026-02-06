"""OpenAI STT (Whisper API) — Cloud speech-to-text via OpenAI."""

import asyncio
import logging
import os
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.openai_stt")

try:
    import httpx
except ImportError:
    httpx = None


def _key():
    return os.environ.get("OPENAI_API_KEY", "")


@register_stt
class OpenAISTT(BaseSTTProvider):
    provider_id = "openai_stt"
    provider_name = "OpenAI Whisper API"
    provider_type = "cloud"
    supports_streaming = False

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("OPENAI_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        model = self.config.get("sp_openai_stt_model", "whisper-1")
        lang = self.config.get("sp_openai_stt_lang", language)
        prompt = self.config.get("sp_openai_stt_prompt", "")
        response_format = self.config.get("sp_openai_stt_format", "verbose_json")

        suffix = f".{audio_format}" if audio_format else ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(audio_data); tmp = f.name

        try:
            async with httpx.AsyncClient(timeout=60) as c:
                files = {"file": (f"audio{suffix}", open(tmp, "rb"), f"audio/{audio_format}")}
                data = {"model": model, "language": lang, "response_format": response_format}
                if prompt: data["prompt"] = prompt
                r = await c.post("https://api.openai.com/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {key}"}, files=files, data=data)
                r.raise_for_status()

            result = r.json() if response_format == "verbose_json" else {"text": r.text}
            segs = []
            for s in result.get("segments", []):
                segs.append({"start": s.get("start",0), "end": s.get("end",0), "text": s.get("text","")})

            return {"text": result.get("text",""), "segments": segs,
                    "language": result.get("language", lang),
                    "duration": result.get("duration", 0.0), "provider": self.provider_id}
        finally:
            try: os.remove(tmp)
            except: pass

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "OPENAI_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
