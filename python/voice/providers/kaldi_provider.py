"""Kaldi — Research-grade ASR toolkit, WebSocket or offline."""

import asyncio
import json
import logging
import os
import subprocess
import tempfile
import time
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.kaldi")


@register_stt
class KaldiSTT(BaseSTTProvider):
    provider_id = "kaldi"
    provider_name = "Kaldi"
    provider_type = "local"
    supports_streaming = True

    async def initialize(self) -> bool:
        server = self.config.get("sp_kaldi_server", "")
        model = self.config.get("sp_kaldi_model", "")
        if server:
            self._mode = "server"; self._ready = True
        elif model and os.path.isdir(model):
            self._mode = "offline"; self._ready = True
        else:
            try:
                import vosk; self._mode = "vosk_compat"; self._ready = True
            except ImportError:
                self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        if self._mode == "server":
            return await self._via_server(audio_data, language)
        elif self._mode == "vosk_compat":
            return await self._via_vosk(audio_data, language)
        return await self._via_offline(audio_data, audio_format, language)

    async def _via_server(self, audio_data: bytes, language: str) -> Dict[str, Any]:
        import websockets
        srv = self.config.get("sp_kaldi_server", "ws://localhost:2700")
        async with websockets.connect(srv) as ws:
            for i in range(0, len(audio_data), 8000):
                await ws.send(audio_data[i:i+8000])
            await ws.send('{"eof":1}')
            text = ""
            while True:
                d = json.loads(await ws.recv())
                if "text" in d: text = d["text"]; break
        return {"text": text, "segments": [], "language": language, "duration": 0.0, "provider": self.provider_id}

    async def _via_vosk(self, audio_data: bytes, language: str) -> Dict[str, Any]:
        import vosk
        rate = int(self.config.get("sp_kaldi_rate", 16000))
        mp = self.config.get("sp_kaldi_model", "")
        model = vosk.Model(mp) if mp and os.path.isdir(mp) else vosk.Model(lang=language[:2])
        rec = vosk.KaldiRecognizer(model, rate); rec.SetWords(True)
        for i in range(0, len(audio_data), 4000):
            rec.AcceptWaveform(audio_data[i:i+4000])
        r = json.loads(rec.FinalResult())
        return {"text": r.get("text",""), "segments": [], "language": language,
                "duration": len(audio_data)/(rate*2), "provider": self.provider_id}

    async def _via_offline(self, audio_data: bytes, fmt: str, language: str) -> Dict[str, Any]:
        mp = self.config.get("sp_kaldi_model", "")
        with tempfile.NamedTemporaryFile(suffix=f".{fmt}", delete=False) as f:
            f.write(audio_data); tmp = f.name
        try:
            r = await asyncio.to_thread(subprocess.run, ["bash", os.path.join(mp, "decode.sh"), tmp],
                                        capture_output=True, text=True, timeout=60)
            return {"text": r.stdout.strip() if r.returncode == 0 else "", "segments": [],
                    "language": language, "duration": 0.0, "provider": self.provider_id}
        finally:
            try: os.remove(tmp)
            except: pass

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        if hasattr(self, "_mode") and self._mode == "vosk_compat":
            r = await self._via_vosk(audio_chunk, "en")
            return {"partial": r["text"], "is_final": True}
        return {"partial": "", "is_final": False}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        modes = []
        if self.config.get("sp_kaldi_server"): modes.append("server")
        mp = self.config.get("sp_kaldi_model", "")
        if mp and os.path.isdir(mp): modes.append("offline")
        try:
            import vosk; modes.append("vosk_compat")
        except ImportError: pass
        return {"ok": bool(modes), "message": f"Modes: {', '.join(modes) or 'none'}", "latency_ms": round((time.time()-t0)*1000,1)}
