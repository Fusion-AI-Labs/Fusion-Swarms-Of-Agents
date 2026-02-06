"""NVIDIA Riva — GPU-accelerated streaming ASR + TTS via gRPC."""

import asyncio
import io
import logging
import struct
import time
from typing import Any, Dict, List

from python.voice.providers import BaseSTTProvider, BaseTTSProvider, register_stt, register_tts

logger = logging.getLogger("provider.nvidia_riva")


def _get_riva(server_url: str, use_ssl: bool = False):
    try:
        import riva.client as rc
        auth = rc.Auth(ssl_cert=None, use_ssl=use_ssl, uri=server_url) if use_ssl else rc.Auth(uri=server_url)
        return auth, rc
    except ImportError:
        raise RuntimeError("nvidia-riva-client not installed. pip install nvidia-riva-client")


def _pcm_to_wav(pcm: bytes, rate: int = 22050, ch: int = 1, sw: int = 2) -> bytes:
    buf = io.BytesIO()
    ds = len(pcm)
    buf.write(b"RIFF"); buf.write(struct.pack("<I", 36 + ds)); buf.write(b"WAVE")
    buf.write(b"fmt "); buf.write(struct.pack("<IHHIIHH", 16, 1, ch, rate, rate * ch * sw, ch * sw, sw * 8))
    buf.write(b"data"); buf.write(struct.pack("<I", ds)); buf.write(pcm)
    return buf.getvalue()


@register_stt
class NvidiaRivaSTT(BaseSTTProvider):
    provider_id = "nvidia_riva"
    provider_name = "NVIDIA Riva"
    provider_type = "local"
    supports_streaming = True

    async def initialize(self) -> bool:
        try:
            srv = self.config.get("sp_riva_server", "localhost:50051")
            self._auth, self._rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
            self._asr = self._rc.ASRService(self._auth)
            self._ready = True
        except Exception as e:
            logger.error(f"Riva STT init: {e}"); self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en-US", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        srv = self.config.get("sp_riva_server", "localhost:50051")
        auth, rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
        asr = rc.ASRService(auth)
        lang = self.config.get("sp_riva_lang", language)
        cfg = rc.RecognitionConfig(language_code=lang, max_alternatives=1,
                                   enable_automatic_punctuation=True, audio_channel_count=1)
        model = self.config.get("sp_riva_stt_model", "")
        if model: cfg.model = model
        resp = await asyncio.to_thread(asr.offline_recognize, audio_data, cfg)
        text, segs = "", []
        for r in resp.results:
            for a in r.alternatives:
                text += a.transcript + " "
                segs.append({"text": a.transcript, "confidence": a.confidence})
        return {"text": text.strip(), "segments": segs, "language": lang, "duration": 0.0, "provider": self.provider_id}

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        srv = self.config.get("sp_riva_server", "localhost:50051")
        auth, rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
        asr = rc.ASRService(auth)
        lang = self.config.get("sp_riva_lang", "en-US")
        scfg = rc.StreamingRecognitionConfig(
            config=rc.RecognitionConfig(language_code=lang, max_alternatives=1, enable_automatic_punctuation=True),
            interim_results=True)
        responses = asr.streaming_response_generator(audio_chunks=iter([audio_chunk]), streaming_config=scfg)
        partial, is_final = "", False
        for r in responses:
            for res in r.results:
                partial = res.alternatives[0].transcript
                if res.is_final: is_final = True
        return {"partial": partial, "is_final": is_final}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            srv = self.config.get("sp_riva_server", "localhost:50051")
            _get_riva(srv, self.config.get("sp_riva_ssl", False))
            return {"ok": True, "message": f"Connected {srv}", "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}


@register_tts
class NvidiaRivaTTS(BaseTTSProvider):
    provider_id = "nvidia_riva"
    provider_name = "NVIDIA Riva"
    provider_type = "local"
    supports_streaming = True
    supports_ssml = True

    async def initialize(self) -> bool:
        try:
            srv = self.config.get("sp_riva_server", "localhost:50051")
            self._auth, self._rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
            self._tts = self._rc.SpeechSynthesisService(self._auth)
            self._ready = True
        except Exception as e:
            logger.error(f"Riva TTS init: {e}"); self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "English-US-Female-1",
                         model: str = "default", output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        srv = self.config.get("sp_riva_server", "localhost:50051")
        auth, rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
        tts = rc.SpeechSynthesisService(auth)
        voice_name = self.config.get("sp_riva_voice", voice)
        lang = self.config.get("sp_riva_lang", "en-US")
        resp = await asyncio.to_thread(tts.synthesize, text, voice_name=voice_name,
                                       language_code=lang, sample_rate_hz=22050)
        audio = resp.audio
        return _pcm_to_wav(audio, 22050) if output_format == "wav" else audio

    async def synthesize_stream(self, text: str, voice: str = "default", **kwargs):
        srv = self.config.get("sp_riva_server", "localhost:50051")
        auth, rc = _get_riva(srv, self.config.get("sp_riva_ssl", False))
        tts = rc.SpeechSynthesisService(auth)
        voice_name = self.config.get("sp_riva_voice", voice)
        for resp in tts.synthesize_online(text, voice_name=voice_name, language_code="en-US", sample_rate_hz=22050):
            yield resp.audio

    async def list_voices(self) -> List[Dict[str, Any]]:
        return [{"id": "English-US-Female-1", "name": "US Female 1", "gender": "F", "language": "en-US"},
                {"id": "English-US-Male-1", "name": "US Male 1", "gender": "M", "language": "en-US"}]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            srv = self.config.get("sp_riva_server", "localhost:50051")
            _get_riva(srv, self.config.get("sp_riva_ssl", False))
            return {"ok": True, "message": f"Connected {srv}", "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}
