"""Kokoro — Local neural TTS engine (built-in to Fusion Swarms)."""

import asyncio
import logging
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.kokoro")


@register_tts
class KokoroTTS(BaseTTSProvider):
    provider_id = "kokoro"
    provider_name = "Kokoro"
    provider_type = "local"
    supports_streaming = False
    supports_ssml = False

    async def initialize(self) -> bool:
        try:
            from python.helpers.kokoro_tts import speak, is_available
            if is_available():
                self._ready = True
                logger.info("Kokoro TTS ready")
            else:
                self._ready = False
                logger.warning("Kokoro TTS not available")
        except ImportError:
            self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        from python.helpers.kokoro_tts import speak, synthesize_bytes
        speed = float(self.config.get("sp_kokoro_speed", 1.0))
        voice_name = self.config.get("tts_kokoro", voice)

        try:
            audio_bytes = await asyncio.to_thread(synthesize_bytes, text, voice=voice_name, speed=speed)
            return audio_bytes
        except Exception:
            # Fallback: speak to temp file
            import tempfile, os
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp = f.name
            try:
                await asyncio.to_thread(speak, text, output_file=tmp, voice=voice_name, speed=speed)
                with open(tmp, "rb") as f:
                    return f.read()
            finally:
                try: os.remove(tmp)
                except: pass

    async def list_voices(self) -> List[Dict[str, Any]]:
        try:
            from python.helpers.kokoro_tts import list_voices as kv
            voices = kv()
            return [{"id": v.get("id", v.get("name","")), "name": v.get("name",""),
                     "gender": v.get("gender","U"), "language": v.get("language","en")} for v in voices]
        except:
            return [
                {"id": "af_heart", "name": "Heart (US Female)", "gender": "F", "language": "en-US"},
                {"id": "af_bella", "name": "Bella (US Female)", "gender": "F", "language": "en-US"},
                {"id": "am_michael", "name": "Michael (US Male)", "gender": "M", "language": "en-US"},
                {"id": "bf_emma", "name": "Emma (UK Female)", "gender": "F", "language": "en-GB"},
            ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            from python.helpers.kokoro_tts import is_available
            ok = is_available()
            return {"ok": ok, "message": "ready" if ok else "model not loaded", "latency_ms": round((time.time()-t0)*1000,1)}
        except:
            return {"ok": False, "message": "kokoro_tts not available", "latency_ms": 0}
