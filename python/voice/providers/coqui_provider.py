"""Coqui TTS — Open-source neural TTS with voice cloning."""

import asyncio
import io
import logging
import os
import tempfile
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.coqui")


@register_tts
class CoquiTTS(BaseTTSProvider):
    provider_id = "coqui"
    provider_name = "Coqui TTS"
    provider_type = "local"
    supports_streaming = False
    supports_ssml = False

    _tts = None
    _model_name = ""

    async def initialize(self) -> bool:
        model = self.config.get("sp_coqui_model", "tts_models/en/ljspeech/tacotron2-DDC")
        gpu = self.config.get("sp_coqui_gpu", True)
        try:
            from TTS.api import TTS as CoquiEngine
            if CoquiTTS._tts is None or CoquiTTS._model_name != model:
                logger.info(f"Loading Coqui TTS: {model}")
                CoquiTTS._tts = CoquiEngine(model_name=model, gpu=gpu)
                CoquiTTS._model_name = model
            self._ready = True
        except ImportError:
            raise RuntimeError("coqui-tts not installed. pip install TTS")
        except Exception as e:
            logger.error(f"Coqui init: {e}"); self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready or self._tts is None: await self.initialize()
        speaker = self.config.get("sp_coqui_speaker", "")
        speaker_wav = self.config.get("sp_coqui_speaker_wav", "")
        lang = self.config.get("sp_coqui_lang", "en")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            out = f.name
        try:
            synth_kwargs = {"text": text, "file_path": out}
            if speaker: synth_kwargs["speaker"] = speaker
            if speaker_wav and os.path.isfile(speaker_wav):
                synth_kwargs["speaker_wav"] = speaker_wav
            if lang: synth_kwargs["language"] = lang

            await asyncio.to_thread(self._tts.tts_to_file, **synth_kwargs)
            with open(out, "rb") as f:
                return f.read()
        finally:
            try: os.remove(out)
            except: pass

    async def list_voices(self) -> List[Dict[str, Any]]:
        if self._tts is None:
            return []
        try:
            speakers = await asyncio.to_thread(lambda: self._tts.speakers if hasattr(self._tts, 'speakers') and self._tts.speakers else [])
            return [{"id": s, "name": s, "gender": "U", "language": "en"} for s in speakers]
        except:
            return []

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            from TTS.api import TTS
            return {"ok": True, "message": f"Model {'loaded' if self._tts else 'available'}", "latency_ms": round((time.time()-t0)*1000,1)}
        except ImportError:
            return {"ok": False, "message": "coqui-tts not installed", "latency_ms": 0}
