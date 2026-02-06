"""OpenAI Whisper (Local) — Original Whisper model, 99 languages."""

import asyncio
import logging
import os
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.whisper_local")


@register_stt
class WhisperLocalSTT(BaseSTTProvider):
    provider_id = "whisper"
    provider_name = "OpenAI Whisper (Local)"
    provider_type = "local"
    supports_streaming = False

    _model = None
    _model_name = ""

    async def initialize(self) -> bool:
        size = self.config.get("stt_model_size", "base")
        try:
            import whisper
            if WhisperLocalSTT._model is None or WhisperLocalSTT._model_name != size:
                logger.info(f"Loading Whisper: {size}")
                WhisperLocalSTT._model = whisper.load_model(name=size, download_root="/tmp/models/whisper")
                WhisperLocalSTT._model_name = size
            self._ready = True
        except ImportError:
            raise RuntimeError("openai-whisper not installed. pip install openai-whisper")
        except Exception as e:
            logger.error(f"Whisper init: {e}"); self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready or self._model is None: await self.initialize()
        lang = self.config.get("sp_whisper_lang", "") or None
        task = self.config.get("sp_whisper_task", "transcribe")
        with tempfile.NamedTemporaryFile(suffix=f".{audio_format}", delete=False) as f:
            f.write(audio_data); tmp = f.name
        try:
            result = await asyncio.to_thread(self._model.transcribe, tmp, language=lang, task=task, fp16=False)
            segs = [{"start": s["start"], "end": s["end"], "text": s["text"]} for s in result.get("segments", [])]
            return {"text": result.get("text","").strip(), "segments": segs, "language": result.get("language", language),
                    "duration": segs[-1]["end"] if segs else 0.0, "provider": self.provider_id}
        finally:
            try: os.remove(tmp)
            except: pass

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            import whisper
            return {"ok": True, "message": f"Model {'loaded' if self._model else 'available'}", "latency_ms": round((time.time()-t0)*1000,1)}
        except ImportError:
            return {"ok": False, "message": "whisper not installed", "latency_ms": 0}
