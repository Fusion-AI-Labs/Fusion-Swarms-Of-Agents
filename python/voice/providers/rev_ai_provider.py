"""Rev.ai — Cloud STT with human-level accuracy."""

import asyncio
import logging
import os
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.rev_ai")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.rev.ai/speechtotext/v1"

def _key():
    return os.environ.get("REVAI_API_KEY", "")


@register_stt
class RevAISTT(BaseSTTProvider):
    provider_id = "rev_ai"
    provider_name = "Rev.ai"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("REVAI_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        lang = self.config.get("sp_rev_lang", language)
        diarize = self.config.get("sp_rev_diarize", False)
        custom_vocab = self.config.get("sp_rev_vocab", "")

        mime = {"wav": "audio/wav", "mp3": "audio/mpeg", "flac": "audio/flac",
                "ogg": "audio/ogg"}.get(audio_format, "audio/wav")

        # Submit job
        headers = {"Authorization": f"Bearer {key}"}
        options = {"language": lang, "skip_diarization": not diarize}
        if custom_vocab:
            options["custom_vocabularies"] = [{"phrases": [v.strip() for v in custom_vocab.split(",")]}]

        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(f"{BASE}/jobs",
                headers={**headers, "Content-Type": mime},
                content=audio_data,
                params={"language": lang, "skip_diarization": str(not diarize).lower()})
            r.raise_for_status()
            job_id = r.json().get("id", "")

        # Poll
        async with httpx.AsyncClient(timeout=10) as c:
            for _ in range(120):
                r = await c.get(f"{BASE}/jobs/{job_id}", headers=headers)
                r.raise_for_status()
                data = r.json()
                status = data.get("status", "")
                if status == "transcribed":
                    # Get transcript
                    r2 = await c.get(f"{BASE}/jobs/{job_id}/transcript",
                        headers={**headers, "Accept": "application/vnd.rev.transcript.v1.0+json"})
                    r2.raise_for_status()
                    result = r2.json()
                    monologues = result.get("monologues", [])
                    text_parts, segs = [], []
                    for mono in monologues:
                        for elem in mono.get("elements", []):
                            if elem.get("type") == "text":
                                text_parts.append(elem.get("value", ""))
                                segs.append({"word": elem.get("value",""),
                                             "start": elem.get("ts", 0),
                                             "end": elem.get("end_ts", 0),
                                             "confidence": elem.get("confidence", 0)})
                            elif elem.get("type") == "punct":
                                text_parts.append(elem.get("value", ""))
                    return {"text": "".join(text_parts).strip(), "segments": segs,
                            "language": lang, "duration": segs[-1]["end"] if segs else 0.0,
                            "provider": self.provider_id}
                elif status == "failed":
                    raise RuntimeError(f"Rev.ai failed: {data.get('failure_detail','unknown')}")
                await asyncio.sleep(1)

        raise TimeoutError("Rev.ai transcription timed out")

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        key = _key()
        if not key:
            return {"ok": False, "message": "REVAI_API_KEY missing", "latency_ms": 0}
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{BASE}/account", headers={"Authorization": f"Bearer {key}"})
                ok = r.status_code == 200
                return {"ok": ok, "message": "connected" if ok else f"HTTP {r.status_code}",
                        "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}
