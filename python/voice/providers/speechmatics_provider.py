"""Speechmatics — Cloud STT with high accuracy."""

import asyncio
import logging
import os
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.speechmatics")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://asr.api.speechmatics.com/v2"

def _key():
    return os.environ.get("SPEECHMATICS_API_KEY", "")


@register_stt
class SpeechmaticsSTT(BaseSTTProvider):
    provider_id = "speechmatics"
    provider_name = "Speechmatics"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("SPEECHMATICS_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        lang = self.config.get("sp_sm_lang", language)
        model = self.config.get("sp_sm_model", "enhanced")
        diarize = self.config.get("sp_sm_diarize", False)
        entities = self.config.get("sp_sm_entities", False)

        mime = {"wav": "audio/wav", "mp3": "audio/mpeg", "ogg": "audio/ogg"}.get(audio_format, "audio/wav")

        config = {
            "type": "transcription",
            "transcription_config": {
                "language": lang,
                "operating_point": model,
                "enable_entities": entities,
            },
        }
        if diarize:
            config["transcription_config"]["diarization"] = "speaker"

        async with httpx.AsyncClient(timeout=120) as c:
            r = await c.post(f"{BASE}/jobs",
                headers={"Authorization": f"Bearer {key}"},
                files={"data_file": ("audio", audio_data, mime)},
                data={"config": __import__("json").dumps(config)})
            r.raise_for_status()
            job_id = r.json().get("id", "")

        # Poll
        async with httpx.AsyncClient(timeout=10) as c:
            for _ in range(120):
                r = await c.get(f"{BASE}/jobs/{job_id}",
                    headers={"Authorization": f"Bearer {key}"})
                r.raise_for_status()
                data = r.json()
                status = data.get("job", {}).get("status", "")
                if status == "done":
                    # Get transcript
                    r2 = await c.get(f"{BASE}/jobs/{job_id}/transcript",
                        headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
                    r2.raise_for_status()
                    result = r2.json()
                    words = []
                    text_parts = []
                    for res in result.get("results", []):
                        for alt in res.get("alternatives", []):
                            text_parts.append(alt.get("content", ""))
                            words.append({"word": alt.get("content",""),
                                          "start": res.get("start_time", 0),
                                          "end": res.get("end_time", 0),
                                          "confidence": alt.get("confidence", 0)})
                    return {"text": " ".join(text_parts).strip(), "segments": words,
                            "language": lang, "duration": words[-1]["end"] if words else 0.0,
                            "provider": self.provider_id}
                elif status == "rejected":
                    raise RuntimeError(f"Speechmatics rejected: {data}")
                await asyncio.sleep(1)

        raise TimeoutError("Speechmatics transcription timed out")

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "SPEECHMATICS_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
