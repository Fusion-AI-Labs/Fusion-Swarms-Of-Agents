"""AssemblyAI — Cloud STT with advanced features."""

import asyncio
import logging
import os
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.assemblyai")

try:
    import httpx
except ImportError:
    httpx = None

BASE = "https://api.assemblyai.com/v2"

def _key():
    return os.environ.get("ASSEMBLYAI_API_KEY", "")


@register_stt
class AssemblyAISTT(BaseSTTProvider):
    provider_id = "assemblyai"
    provider_name = "AssemblyAI"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("ASSEMBLYAI_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        key = _key()
        model = self.config.get("sp_aai_model", "best")
        speaker_labels = self.config.get("sp_aai_diarize", False)
        sentiment = self.config.get("sp_aai_sentiment", False)
        headers = {"authorization": key}

        # Step 1: Upload audio
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post(f"{BASE}/upload", headers={**headers, "content-type": "application/octet-stream"},
                             content=audio_data)
            r.raise_for_status()
            upload_url = r.json()["upload_url"]

        # Step 2: Create transcription
        body = {"audio_url": upload_url, "language_code": language,
                "speech_model": model, "speaker_labels": speaker_labels,
                "sentiment_analysis": sentiment}
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(f"{BASE}/transcript", headers=headers, json=body)
            r.raise_for_status()
            tid = r.json()["id"]

        # Step 3: Poll for result
        async with httpx.AsyncClient(timeout=5) as c:
            for _ in range(120):  # 2 min max
                r = await c.get(f"{BASE}/transcript/{tid}", headers=headers)
                r.raise_for_status()
                data = r.json()
                if data["status"] == "completed":
                    words = data.get("words", [])
                    segs = [{"word": w["text"], "start": w["start"]/1000, "end": w["end"]/1000,
                             "confidence": w["confidence"]} for w in words]
                    return {"text": data.get("text",""), "segments": segs,
                            "language": data.get("language_code", language),
                            "duration": data.get("audio_duration", 0.0), "provider": self.provider_id}
                elif data["status"] == "error":
                    raise RuntimeError(f"AssemblyAI error: {data.get('error','unknown')}")
                await asyncio.sleep(1)
        raise TimeoutError("AssemblyAI transcription timed out")

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        """AssemblyAI supports WebSocket streaming — simplified here."""
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "ASSEMBLYAI_API_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}
