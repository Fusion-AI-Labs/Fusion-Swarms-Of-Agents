"""
Speech-to-Text (STT) - Voice input via whisper.cpp or vosk streaming.

Provides real-time speech transcription for Talk Mode.
"""

import asyncio
import logging
import tempfile
import threading
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("FusionSTT")


class SpeechToText:
    """
    Real-time speech-to-text engine.

    Supports whisper.cpp for high-quality transcription
    and vosk for low-latency streaming.
    """

    def __init__(
        self,
        backend: str = "auto",  # "auto", "whisper", "vosk"
        model: str = "base",   # whisper model size
        language: str = "en",
        on_transcript: Optional[Callable[[str], Any]] = None,
    ):
        self.backend = backend
        self.model = model
        self.language = language
        self.on_transcript = on_transcript
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start_streaming(self):
        """Start real-time speech recognition."""
        if self._running:
            return

        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        self._running = True
        self._thread = threading.Thread(
            target=self._stream_loop,
            args=(backend,),
            daemon=True,
        )
        self._thread.start()
        logger.info(f"STT streaming started (backend={backend})")

    def stop_streaming(self):
        """Stop real-time speech recognition."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    async def transcribe_file(self, audio_path: str) -> str:
        """Transcribe an audio file."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "whisper":
            return await self._transcribe_whisper(audio_path)
        elif backend == "vosk":
            return await self._transcribe_vosk(audio_path)
        return ""

    def _detect_backend(self) -> str:
        try:
            from python.helpers.whisper import transcribe
            return "whisper"
        except ImportError:
            pass
        try:
            import vosk
            return "vosk"
        except ImportError:
            pass
        logger.warning("No STT backend available")
        return "none"

    def _stream_loop(self, backend: str):
        """Streaming transcription loop."""
        if backend == "vosk":
            self._stream_vosk()
        elif backend == "whisper":
            self._stream_whisper_chunked()
        else:
            logger.error("No STT backend available")

    def _stream_vosk(self):
        """Stream with vosk for low-latency results."""
        try:
            import vosk
            import pyaudio
            import json as _json

            model = vosk.Model(lang=self.language)
            rec = vosk.KaldiRecognizer(model, 16000)

            pa = pyaudio.PyAudio()
            stream = pa.open(
                rate=16000, channels=1, format=pyaudio.paInt16,
                input=True, frames_per_buffer=4000,
            )

            while self._running:
                data = stream.read(4000, exception_on_overflow=False)
                if rec.AcceptWaveform(data):
                    result = _json.loads(rec.Result())
                    text = result.get("text", "").strip()
                    if text and self.on_transcript:
                        self.on_transcript(text)

            stream.close()
            pa.terminate()
        except Exception as e:
            logger.error(f"Vosk STT error: {e}")

    def _stream_whisper_chunked(self):
        """Stream with whisper using chunked recording."""
        try:
            import pyaudio
            import wave

            pa = pyaudio.PyAudio()
            chunk_seconds = 5

            while self._running:
                # Record a chunk
                stream = pa.open(
                    rate=16000, channels=1, format=pyaudio.paInt16,
                    input=True, frames_per_buffer=1024,
                )
                frames = []
                for _ in range(0, int(16000 / 1024 * chunk_seconds)):
                    if not self._running:
                        break
                    data = stream.read(1024, exception_on_overflow=False)
                    frames.append(data)
                stream.close()

                if not self._running:
                    break

                # Save temp WAV and transcribe
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    wf = wave.open(tmp.name, "wb")
                    wf.setnchannels(1)
                    wf.setsampwidth(pa.get_sample_size(pyaudio.paInt16))
                    wf.setframerate(16000)
                    wf.writeframes(b"".join(frames))
                    wf.close()

                    # Use whisper helper
                    try:
                        from python.helpers.whisper import transcribe
                        text = transcribe(tmp.name)
                        if text and text.strip() and self.on_transcript:
                            self.on_transcript(text.strip())
                    except Exception as e:
                        logger.error(f"Whisper transcription error: {e}")

            pa.terminate()
        except Exception as e:
            logger.error(f"Whisper STT streaming error: {e}")

    async def _transcribe_whisper(self, audio_path: str) -> str:
        """Transcribe a file with whisper."""
        try:
            from python.helpers.whisper import transcribe
            return transcribe(audio_path) or ""
        except Exception as e:
            logger.error(f"Whisper file transcription error: {e}")
            return ""

    async def _transcribe_vosk(self, audio_path: str) -> str:
        """Transcribe a file with vosk."""
        try:
            import vosk
            import wave
            import json as _json

            model = vosk.Model(lang=self.language)
            wf = wave.open(audio_path, "rb")
            rec = vosk.KaldiRecognizer(model, wf.getframerate())

            results = []
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                if rec.AcceptWaveform(data):
                    r = _json.loads(rec.Result())
                    results.append(r.get("text", ""))
            r = _json.loads(rec.FinalResult())
            results.append(r.get("text", ""))
            wf.close()
            return " ".join(r for r in results if r)
        except Exception as e:
            logger.error(f"Vosk file transcription error: {e}")
            return ""


# Singleton
_stt: Optional[SpeechToText] = None


def get_stt(**kwargs) -> SpeechToText:
    global _stt
    if _stt is None:
        _stt = SpeechToText(**kwargs)
    return _stt
