"""xAI Grok — Realtime voice agent via WebSocket API (wss://api.x.ai/v1/realtime).

xAI does NOT have REST TTS/STT endpoints. All audio goes through the
WebSocket realtime protocol:
  - TTS: send text via conversation.item.create → collect response.output_audio.delta
  - STT: send audio via input_audio_buffer.append → get transcription.completed
"""

import asyncio
import base64
import json
import logging
import os
import struct
import time
from typing import Any, Dict, List

from python.voice.providers import BaseSTTProvider, BaseTTSProvider, register_stt, register_tts

logger = logging.getLogger("provider.xai")

WS_ENDPOINT = "wss://api.x.ai/v1/realtime"
DEFAULT_SAMPLE_RATE = 24000
DEFAULT_VOICE = "Ara"
VOICES = [
    {"id": "Ara", "name": "Ara", "gender": "F", "language": "en", "description": "Warm, conversational"},
    {"id": "Rex", "name": "Rex", "gender": "M", "language": "en", "description": "Professional, clear"},
    {"id": "Sal", "name": "Sal", "gender": "N", "language": "en", "description": "Balanced, neutral"},
    {"id": "Eve", "name": "Eve", "gender": "F", "language": "en", "description": "Energetic, expressive"},
    {"id": "Leo", "name": "Leo", "gender": "M", "language": "en", "description": "Authoritative, confident"},
]


def _key():
    return os.environ.get("XAI_API_KEY", "")


def _pcm_to_wav(pcm: bytes, sample_rate: int = DEFAULT_SAMPLE_RATE, channels: int = 1, sample_width: int = 2) -> bytes:
    """Wrap raw PCM16 LE bytes in a WAV header."""
    data_len = len(pcm)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_len,
        b"WAVE",
        b"fmt ",
        16,                                  # fmt chunk size
        1,                                   # PCM format
        channels,
        sample_rate,
        sample_rate * channels * sample_width,  # byte rate
        channels * sample_width,             # block align
        sample_width * 8,                    # bits per sample
        b"data",
        data_len,
    )
    return header + pcm


async def _decode_to_pcm16_mono(audio_bytes: bytes, audio_format: str, sample_rate: int) -> bytes:
    """Decode common audio containers/codecs to raw PCM16 LE mono at sample_rate.

    The xAI realtime STT endpoint expects PCM audio in the session-configured rate.
    Browsers typically record `audio/webm` (Opus), so we decode+resample via ffmpeg.
    """
    fmt = (audio_format or "").lower().strip()
    if fmt in {"pcm", "pcm16", "s16le", "raw"}:
        return audio_bytes

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "s16le",
        "pipe:1",
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as e:
        raise RuntimeError("ffmpeg not found — cannot decode audio for xAI STT") from e

    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(input=audio_bytes), timeout=20.0)
    except asyncio.TimeoutError as e:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        await proc.wait()
        raise RuntimeError("ffmpeg timed out decoding audio") from e

    if proc.returncode != 0:
        err = (stderr or b"").decode(errors="ignore").strip()
        raise RuntimeError(f"ffmpeg decode failed: {err or 'unknown error'}")

    if not stdout:
        raise RuntimeError("ffmpeg decode produced no audio")

    return stdout


async def _ws_connect(timeout: float = 15.0):
    """Open an authenticated WebSocket to xAI realtime endpoint."""
    import websockets
    key = _key()
    if not key:
        raise RuntimeError("XAI_API_KEY not set")
    ws = await asyncio.wait_for(
        websockets.connect(
            WS_ENDPOINT,
            additional_headers={"Authorization": f"Bearer {key}"},
            max_size=50 * 1024 * 1024,  # 50 MB for large audio
        ),
        timeout=timeout,
    )
    return ws


async def _send(ws, msg: dict):
    """Send a JSON message on the WebSocket."""
    await ws.send(json.dumps(msg))


async def _recv_until(ws, target_type: str, timeout: float = 30.0, collect_types: list | None = None):
    """Receive messages until a message of target_type arrives.
    Returns (target_message, collected_messages_of_collect_types).
    """
    collected = []
    deadline = asyncio.get_event_loop().time() + timeout
    while True:
        remaining = deadline - asyncio.get_event_loop().time()
        if remaining <= 0:
            raise TimeoutError(f"Timed out waiting for {target_type}")
        raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
        data = json.loads(raw)
        msg_type = data.get("type", "")
        if collect_types and msg_type in collect_types:
            collected.append(data)
        if msg_type == target_type:
            return data, collected
        if msg_type == "error":
            raise RuntimeError(f"xAI error: {data}")


# ── TTS ──────────────────────────────────────────────────────────
@register_tts
class XaiTTS(BaseTTSProvider):
    provider_id = "xai"
    provider_name = "xAI Grok"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready:
            logger.warning("XAI_API_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = DEFAULT_VOICE, model: str = "default",
                         output_format: str = "wav", **kwargs) -> bytes:
        """Send text through the realtime WebSocket → collect audio deltas → return audio bytes."""
        if not self._ready:
            await self.initialize()
        if not self._ready:
            raise RuntimeError("XAI_API_KEY not set — cannot synthesize")

        voice_name = self.config.get("xai_voice", voice)
        sample_rate = int(self.config.get("sp_xai_sample_rate", DEFAULT_SAMPLE_RATE))

        ws = await _ws_connect()
        try:
            # 1) Configure session for TTS
            await _send(ws, {
                "type": "session.update",
                "session": {
                    "voice": voice_name,
                    "instructions": "You are a text-to-speech engine. Speak the user's text exactly as given, with no additions.",
                    "modalities": ["text", "audio"],
                    "audio": {
                        "output": {
                            "format": {"type": "audio/pcm", "rate": sample_rate}
                        }
                    }
                }
            })
            # Wait for session.updated confirmation
            await _recv_until(ws, "session.updated", timeout=10)

            # 2) Send the text as a conversation item
            await _send(ws, {
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": text}]
                }
            })

            # 3) Request audio response
            await _send(ws, {
                "type": "response.create",
                "response": {"modalities": ["audio"]}
            })

            # 4) Collect audio deltas until response.done
            pcm_chunks = []
            _, collected = await _recv_until(
                ws, "response.done", timeout=60,
                collect_types=["response.output_audio.delta"]
            )
            for chunk in collected:
                delta = chunk.get("delta", "")
                if delta:
                    pcm_chunks.append(base64.b64decode(delta))

            pcm_data = b"".join(pcm_chunks)
            logger.info(f"xAI TTS: synthesized {len(text)} chars → {len(pcm_data)} bytes PCM ({sample_rate}Hz)")

            # 5) Convert to requested format
            if output_format == "pcm":
                return pcm_data
            return _pcm_to_wav(pcm_data, sample_rate=sample_rate)

        finally:
            await ws.close()

    async def synthesize_stream(self, text: str, voice: str = DEFAULT_VOICE, **kwargs):
        """Yield PCM audio chunks as they arrive from the WebSocket."""
        if not self._ready:
            await self.initialize()

        voice_name = self.config.get("xai_voice", voice)
        sample_rate = int(self.config.get("sp_xai_sample_rate", DEFAULT_SAMPLE_RATE))

        ws = await _ws_connect()
        try:
            await _send(ws, {
                "type": "session.update",
                "session": {
                    "voice": voice_name,
                    "instructions": "Speak the user's text exactly as given.",
                    "modalities": ["text", "audio"],
                    "audio": {
                        "output": {
                            "format": {"type": "audio/pcm", "rate": sample_rate}
                        }
                    }
                }
            })
            await _recv_until(ws, "session.updated", timeout=10)

            await _send(ws, {
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": text}]
                }
            })
            await _send(ws, {
                "type": "response.create",
                "response": {"modalities": ["audio"]}
            })

            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=60)
                data = json.loads(raw)
                msg_type = data.get("type", "")
                if msg_type == "response.output_audio.delta":
                    delta = data.get("delta", "")
                    if delta:
                        yield base64.b64decode(delta)
                elif msg_type == "response.done":
                    break
                elif msg_type == "error":
                    raise RuntimeError(f"xAI stream error: {data}")
        finally:
            await ws.close()

    async def list_voices(self) -> List[Dict[str, Any]]:
        return list(VOICES)

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        key = _key()
        if not key:
            return {"ok": False, "message": "XAI_API_KEY missing", "latency_ms": 0}
        try:
            ws = await _ws_connect(timeout=8)
            await _send(ws, {
                "type": "session.update",
                "session": {"voice": "Ara", "modalities": ["text"]}
            })
            await _recv_until(ws, "session.updated", timeout=8)
            await ws.close()
            latency = round((time.time() - t0) * 1000, 1)
            return {"ok": True, "message": f"WebSocket connected ({latency}ms)", "latency_ms": latency}
        except Exception as e:
            latency = round((time.time() - t0) * 1000, 1)
            return {"ok": False, "message": f"WebSocket failed: {e}", "latency_ms": latency}


# ── STT ──────────────────────────────────────────────────────────
@register_stt
class XaiSTT(BaseSTTProvider):
    provider_id = "xai"
    provider_name = "xAI Grok"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready:
            logger.warning("XAI_API_KEY not set")
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en", **kwargs) -> Dict[str, Any]:
        """Send audio via the realtime WebSocket → get transcription back."""
        if not self._ready:
            await self.initialize()
        if not self._ready:
            raise RuntimeError("XAI_API_KEY not set — cannot transcribe")

        sample_rate = int(self.config.get("sp_xai_sample_rate", DEFAULT_SAMPLE_RATE))

        pcm = await _decode_to_pcm16_mono(audio_data, audio_format=audio_format, sample_rate=sample_rate)

        # Try a few likely transcription model identifiers. xAI's realtime API is
        # OpenAI-compatible, but model IDs may differ across deployments.
        candidates = [
            self.config.get("sp_xai_stt_model"),
            self.config.get("xai_stt_model"),
            "base",
            "whisper-1",
            "grok-4-voice",
        ]
        seen = set()
        stt_models = []
        for m in candidates:
            if not m:
                continue
            m = str(m)
            if m in seen:
                continue
            seen.add(m)
            stt_models.append(m)

        ws = None
        try:
            # 1) Configure session for STT with transcription enabled
            session_base = {
                "modalities": ["text"],
                "turn_detection": {"type": "server_vad"},
                "audio": {
                    "input": {
                        "format": {"type": "audio/pcm", "rate": sample_rate}
                    }
                }
            }

            for stt_model in stt_models:
                ws = await _ws_connect()
                try:
                    session = dict(session_base)
                    session["input_audio_transcription"] = {"model": stt_model}
                    await _send(ws, {"type": "session.update", "session": session})
                    await _recv_until(ws, "session.updated", timeout=10)
                    break
                except Exception as e:
                    try:
                        await ws.close()
                    except Exception:
                        pass
                    ws = None

            # Final attempt: some deployments may not require/accept a model field
            if ws is None:
                ws = await _ws_connect()
                await _send(ws, {"type": "session.update", "session": dict(session_base)})
                await _recv_until(ws, "session.updated", timeout=10)

            # 2) Send audio in ~24KB chunks (1 second at 24kHz/16bit)
            chunk_size = sample_rate * 2  # 1 second of PCM16
            for i in range(0, len(pcm), chunk_size):
                chunk = pcm[i:i + chunk_size]
                b64 = base64.b64encode(chunk).decode()
                await _send(ws, {
                    "type": "input_audio_buffer.append",
                    "audio": b64
                })

            # 3) Commit the audio buffer
            await _send(ws, {"type": "input_audio_buffer.commit"})

            # 4) Wait for transcription result
            transcript_text = ""
            deadline = asyncio.get_event_loop().time() + 30
            while True:
                remaining = deadline - asyncio.get_event_loop().time()
                if remaining <= 0:
                    break
                raw = await asyncio.wait_for(ws.recv(), timeout=remaining)
                data = json.loads(raw)
                msg_type = data.get("type", "")

                if msg_type == "conversation.item.input_audio_transcription.completed":
                    transcript_text = data.get("transcript", "")
                    break
                elif msg_type == "response.done":
                    # Might get a text response instead
                    break
                elif msg_type == "error":
                    raise RuntimeError(f"xAI transcription error: {data}")

            logger.info(f"xAI STT: transcribed {len(pcm)} bytes → '{transcript_text[:80]}...'")
            return {
                "text": transcript_text,
                "segments": [],
                "language": language,
                "duration": len(pcm) / (sample_rate * 2),
                "provider": self.provider_id,
            }
        finally:
            if ws:
                await ws.close()

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        """Stream a single audio chunk through the realtime WebSocket."""
        result = await self.transcribe(audio_chunk, audio_format="pcm", **kwargs)
        return {"partial": result["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        key = _key()
        if not key:
            return {"ok": False, "message": "XAI_API_KEY missing", "latency_ms": 0}
        try:
            ws = await _ws_connect(timeout=8)
            await _send(ws, {
                "type": "session.update",
                "session": {"modalities": ["text"]}
            })
            await _recv_until(ws, "session.updated", timeout=8)
            await ws.close()
            latency = round((time.time() - t0) * 1000, 1)
            return {"ok": True, "message": f"WebSocket connected ({latency}ms)", "latency_ms": latency}
        except Exception as e:
            latency = round((time.time() - t0) * 1000, 1)
            return {"ok": False, "message": f"WebSocket failed: {e}", "latency_ms": latency}
