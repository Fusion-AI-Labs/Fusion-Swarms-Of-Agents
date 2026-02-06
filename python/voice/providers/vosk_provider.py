"""Vosk — Lightweight offline STT, minimal CPU resources."""

import asyncio
import json
import logging
import os
import subprocess
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.vosk")


@register_stt
class VoskSTT(BaseSTTProvider):
    provider_id = "vosk"
    provider_name = "Vosk"
    provider_type = "local"
    supports_streaming = True

    _model = None
    _model_path = ""

    async def initialize(self) -> bool:
        path = self.config.get("sp_vosk_path", "")
        name = self.config.get("sp_vosk_model", "vosk-model-small-en-us-0.15")
        try:
            import vosk
            vosk.SetLogLevel(-1)
            use = path if path and os.path.isdir(path) else name
            if VoskSTT._model is None or VoskSTT._model_path != use:
                logger.info(f"Loading Vosk: {use}")
                VoskSTT._model = vosk.Model(use)
                VoskSTT._model_path = use
            self._ready = True
        except ImportError:
            raise RuntimeError("vosk not installed. pip install vosk")
        except Exception as e:
            logger.error(f"Vosk init: {e}"); self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready or self._model is None: await self.initialize()
        import vosk
        rate = int(self.config.get("sp_vosk_rate", 16000))
        if audio_format != "wav":
            audio_data = await self._to_wav(audio_data, audio_format, rate)
        rec = vosk.KaldiRecognizer(self._model, rate)
        rec.SetWords(True)
        for i in range(0, len(audio_data), 4000):
            rec.AcceptWaveform(audio_data[i:i+4000])
        result = json.loads(rec.FinalResult())
        words = result.get("result", [])
        segs = [{"word": w["word"], "start": w.get("start",0), "end": w.get("end",0), "confidence": w.get("conf",0)} for w in words]
        return {"text": result.get("text",""), "segments": segs, "language": language,
                "duration": len(audio_data)/(rate*2), "provider": self.provider_id}

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        if not self._ready or self._model is None: await self.initialize()
        import vosk
        rate = int(self.config.get("sp_vosk_rate", 16000))
        if not hasattr(self, "_srec"):
            self._srec = vosk.KaldiRecognizer(self._model, rate)
            self._srec.SetWords(True)
        if self._srec.AcceptWaveform(audio_chunk):
            r = json.loads(self._srec.Result())
            return {"partial": r.get("text",""), "is_final": True}
        p = json.loads(self._srec.PartialResult())
        return {"partial": p.get("partial",""), "is_final": False}

    async def _to_wav(self, data: bytes, fmt: str, rate: int) -> bytes:
        with tempfile.NamedTemporaryFile(suffix=f".{fmt}", delete=False) as f:
            f.write(data); ip = f.name
        op = ip + ".wav"
        try:
            await asyncio.to_thread(subprocess.run, ["ffmpeg","-y","-i",ip,"-ar",str(rate),"-ac","1","-f","wav",op],
                                    capture_output=True, check=True)
            with open(op,"rb") as f: return f.read()
        finally:
            for p in (ip,op):
                try: os.remove(p)
                except: pass

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            import vosk
            return {"ok": True, "message": f"Model {'loaded' if self._model else 'available'}", "latency_ms": round((time.time()-t0)*1000,1)}
        except ImportError:
            return {"ok": False, "message": "vosk not installed", "latency_ms": 0}
