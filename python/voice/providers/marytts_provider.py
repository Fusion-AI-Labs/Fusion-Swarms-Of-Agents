"""MaryTTS — Java-based open-source TTS server."""

import asyncio
import logging
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.marytts")

try:
    import httpx
except ImportError:
    httpx = None


@register_tts
class MaryTTS(BaseTTSProvider):
    provider_id = "marytts"
    provider_name = "MaryTTS"
    provider_type = "local"
    supports_streaming = False
    supports_ssml = True

    async def initialize(self) -> bool:
        if httpx is None:
            raise RuntimeError("httpx not installed. pip install httpx")
        server = self.config.get("sp_mary_server", "http://localhost:59125")
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{server}/version")
                self._ready = r.status_code == 200
                if self._ready: logger.info(f"MaryTTS connected: {r.text.strip()}")
        except Exception as e:
            logger.warning(f"MaryTTS not reachable: {e}"); self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        server = self.config.get("sp_mary_server", "http://localhost:59125")
        locale = self.config.get("sp_mary_locale", "en_US")
        voice_name = self.config.get("sp_mary_voice", voice)
        if voice_name == "default": voice_name = "cmu-slt-hsmm"
        audio_type = "WAVE" if output_format == "wav" else "AU"

        params = {
            "INPUT_TEXT": text,
            "INPUT_TYPE": "TEXT",
            "OUTPUT_TYPE": "AUDIO",
            "AUDIO": audio_type,
            "LOCALE": locale,
            "VOICE": voice_name,
        }
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(f"{server}/process", params=params)
            r.raise_for_status()
            return r.content

    async def list_voices(self) -> List[Dict[str, Any]]:
        server = self.config.get("sp_mary_server", "http://localhost:59125")
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{server}/voices")
                r.raise_for_status()
                voices = []
                for line in r.text.strip().split("\n"):
                    parts = line.split()
                    if parts:
                        voices.append({"id": parts[0], "name": parts[0],
                                       "gender": parts[1] if len(parts) > 1 else "U",
                                       "language": parts[2] if len(parts) > 2 else "en"})
                return voices
        except:
            return [{"id": "cmu-slt-hsmm", "name": "CMU SLT", "gender": "F", "language": "en-US"},
                    {"id": "cmu-bdl-hsmm", "name": "CMU BDL", "gender": "M", "language": "en-US"},
                    {"id": "dfki-pavoque-neutral-hsmm", "name": "DFKI Pavoque", "gender": "M", "language": "de"}]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        server = self.config.get("sp_mary_server", "http://localhost:59125")
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{server}/version")
                ok = r.status_code == 200
            return {"ok": ok, "message": r.text.strip() if ok else "unreachable", "latency_ms": round((time.time()-t0)*1000,1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}
