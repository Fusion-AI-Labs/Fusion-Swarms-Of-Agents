"""faster-whisper — CTranslate2-optimized Whisper, 4x faster STT."""

import asyncio
import logging
import os
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.faster_whisper")


@register_stt
class FasterWhisperSTT(BaseSTTProvider):
    provider_id = "faster_whisper"
    provider_name = "faster-whisper"
    provider_type = "local"
    supports_streaming = True

    _model = None
    _model_name = ""

    async def initialize(self) -> bool:
        model_size = self.config.get("sp_fw_model", "base")
        device = self.config.get("sp_fw_device", "cuda")
        compute = self.config.get("sp_fw_compute", "float16")
        try:
            from faster_whisper import WhisperModel
            if FasterWhisperSTT._model is None or FasterWhisperSTT._model_name != model_size:
                logger.info(f"Loading faster-whisper: {model_size} on {device} ({compute})")
                FasterWhisperSTT._model = WhisperModel(model_size, device=device, compute_type=compute)
                FasterWhisperSTT._model_name = model_size
            self._ready = True
        except ImportError:
            raise RuntimeError("faster-whisper not installed. pip install faster-whisper")
        except Exception as e:
            logger.error(f"faster-whisper init: {e}"); self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready or self._model is None: await self.initialize()
        beam = int(self.config.get("sp_fw_beam", 5))
        vad = self.config.get("sp_fw_vad", True)
        wts = self.config.get("sp_fw_word_ts", False)
        lang = self.config.get("sp_fw_lang", "") or None

        with tempfile.NamedTemporaryFile(suffix=f".{audio_format}", delete=False) as f:
            f.write(audio_data); tmp = f.name
        try:
            segs_gen, info = await asyncio.to_thread(
                self._model.transcribe, tmp, beam_size=beam, language=lang,
                vad_filter=vad, word_timestamps=wts)
            parts, segs = [], []
            for s in segs_gen:
                parts.append(s.text)
                d = {"start": s.start, "end": s.end, "text": s.text}
                if wts and s.words:
                    d["words"] = [{"word": w.word, "start": w.start, "end": w.end, "probability": w.probability} for w in s.words]
                segs.append(d)
            return {"text": " ".join(parts).strip(), "segments": segs, "language": info.language,
                    "language_probability": info.language_probability, "duration": info.duration, "provider": self.provider_id}
        finally:
            try: os.remove(tmp)
            except: pass

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            from faster_whisper import WhisperModel
            return {"ok": True, "message": f"Model {'loaded' if self._model else 'available'}", "latency_ms": round((time.time()-t0)*1000,1)}
        except ImportError:
            return {"ok": False, "message": "faster-whisper not installed", "latency_ms": 0}
