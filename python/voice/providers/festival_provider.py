"""Festival — Classic open-source TTS system."""

import asyncio
import logging
import os
import subprocess
import tempfile
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.festival")


@register_tts
class FestivalTTS(BaseTTSProvider):
    provider_id = "festival"
    provider_name = "Festival"
    provider_type = "local"
    supports_streaming = False
    supports_ssml = False

    async def initialize(self) -> bool:
        try:
            r = await asyncio.to_thread(subprocess.run, ["text2wave", "--help"],
                                        capture_output=True, timeout=5)
            self._ready = True
            logger.info("Festival text2wave available")
        except FileNotFoundError:
            self._ready = False; logger.warning("Festival (text2wave) not found")
        except Exception as e:
            self._ready = False; logger.error(f"Festival init: {e}")
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        voice_name = self.config.get("sp_festival_voice", voice)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            out = f.name
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w") as f:
            f.write(text); txt = f.name
        try:
            cmd = ["text2wave", txt, "-o", out]
            if voice_name and voice_name != "default":
                cmd = ["text2wave", txt, "-o", out, "-eval", f"(voice_{voice_name})"]
            r = await asyncio.to_thread(subprocess.run, cmd, capture_output=True, timeout=30)
            if r.returncode != 0:
                raise RuntimeError(f"Festival failed: {r.stderr.decode()}")
            with open(out, "rb") as f:
                return f.read()
        finally:
            for p in (out, txt):
                try: os.remove(p)
                except: pass

    async def list_voices(self) -> List[Dict[str, Any]]:
        return [
            {"id": "kal_diphone", "name": "KAL Diphone (Male)", "gender": "M", "language": "en-US"},
            {"id": "rab_diphone", "name": "RAB Diphone (Male)", "gender": "M", "language": "en-GB"},
            {"id": "cmu_us_slt_arctic_hts", "name": "CMU SLT Arctic", "gender": "F", "language": "en-US"},
            {"id": "cmu_us_awb_arctic_hts", "name": "CMU AWB Arctic", "gender": "M", "language": "en-US"},
        ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            await asyncio.to_thread(subprocess.run, ["text2wave", "--help"], capture_output=True, timeout=5)
            return {"ok": True, "message": "Festival available", "latency_ms": round((time.time()-t0)*1000,1)}
        except:
            return {"ok": False, "message": "text2wave not found", "latency_ms": 0}
