"""Piper — Fast local neural TTS, lightweight ONNX models."""

import asyncio
import logging
import os
import subprocess
import tempfile
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.piper")


@register_tts
class PiperTTS(BaseTTSProvider):
    provider_id = "piper"
    provider_name = "Piper"
    provider_type = "local"
    supports_streaming = True

    async def initialize(self) -> bool:
        binary = self.config.get("sp_piper_bin", "piper")
        try:
            r = await asyncio.to_thread(subprocess.run, [binary, "--version"], capture_output=True, text=True, timeout=5)
            self._ready = r.returncode == 0
            if self._ready: logger.info(f"Piper available: {r.stdout.strip()}")
        except FileNotFoundError:
            # Try Python piper-tts package
            try:
                from piper import PiperVoice
                self._ready = True; self._use_python = True
            except ImportError:
                self._ready = False
                logger.warning("Piper binary not found and piper-tts not installed")
        except Exception as e:
            logger.error(f"Piper init: {e}"); self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "default", model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        model_path = self.config.get("sp_piper_model", "")
        binary = self.config.get("sp_piper_bin", "piper")
        speaker = self.config.get("sp_piper_speaker", "0")
        rate = int(self.config.get("sp_piper_rate", 22050))

        if hasattr(self, "_use_python") and self._use_python:
            return await self._synth_python(text, model_path, speaker, rate)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            out_path = f.name
        try:
            cmd = [binary, "--model", model_path, "--output_file", out_path]
            if speaker != "0": cmd += ["--speaker", speaker]
            proc = await asyncio.to_thread(subprocess.run, cmd, input=text.encode(),
                                           capture_output=True, timeout=30)
            if proc.returncode != 0:
                raise RuntimeError(f"Piper failed: {proc.stderr.decode()}")
            with open(out_path, "rb") as f:
                return f.read()
        finally:
            try: os.remove(out_path)
            except: pass

    async def _synth_python(self, text: str, model_path: str, speaker: str, rate: int) -> bytes:
        from piper import PiperVoice
        import wave, io
        voice = PiperVoice.load(model_path)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            voice.synthesize(text, wf, speaker_id=int(speaker) if speaker.isdigit() else 0)
        return buf.getvalue()

    async def synthesize_stream(self, text: str, voice: str = "default", **kwargs):
        """Stream synthesis via piper --output-raw piped."""
        binary = self.config.get("sp_piper_bin", "piper")
        model_path = self.config.get("sp_piper_model", "")
        proc = await asyncio.create_subprocess_exec(
            binary, "--model", model_path, "--output-raw",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        proc.stdin.write(text.encode()); proc.stdin.write_eof()
        while True:
            chunk = await proc.stdout.read(4096)
            if not chunk: break
            yield chunk
        await proc.wait()

    async def list_voices(self) -> List[Dict[str, Any]]:
        return [
            {"id": "en_US-lessac-medium", "name": "Lessac (US Medium)", "gender": "F", "language": "en-US"},
            {"id": "en_US-amy-medium", "name": "Amy (US Medium)", "gender": "F", "language": "en-US"},
            {"id": "en_US-ryan-medium", "name": "Ryan (US Medium)", "gender": "M", "language": "en-US"},
            {"id": "en_GB-alan-medium", "name": "Alan (GB Medium)", "gender": "M", "language": "en-GB"},
            {"id": "de_DE-thorsten-medium", "name": "Thorsten (DE)", "gender": "M", "language": "de-DE"},
            {"id": "fr_FR-siwis-medium", "name": "Siwis (FR)", "gender": "F", "language": "fr-FR"},
        ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        binary = self.config.get("sp_piper_bin", "piper")
        try:
            r = await asyncio.to_thread(subprocess.run, [binary, "--version"], capture_output=True, timeout=5)
            ok = r.returncode == 0
        except:
            try:
                from piper import PiperVoice; ok = True
            except ImportError:
                ok = False
        return {"ok": ok, "message": "available" if ok else "not installed", "latency_ms": round((time.time()-t0)*1000,1)}
