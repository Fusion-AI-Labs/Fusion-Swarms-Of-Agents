"""
Wake Word Detection - "Hey Fusion" voice activation.

Uses pvporcupine or vosk keyword spotting for always-on
wake word detection with low resource usage.
"""

import asyncio
import logging
import threading
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("FusionWakeWord")


class WakeWordDetector:
    """
    Always-on wake word detector using pvporcupine or vosk.

    Listens on the default microphone and triggers a callback
    when the wake word is detected.
    """

    def __init__(
        self,
        wake_word: str = "hey fusion",
        backend: str = "auto",  # "auto", "porcupine", "vosk"
        sensitivity: float = 0.5,
        callback: Optional[Callable[[], Any]] = None,
    ):
        self.wake_word = wake_word
        self.backend = backend
        self.sensitivity = sensitivity
        self.callback = callback
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._detector = None

    def start(self):
        """Start listening for the wake word."""
        if self._running:
            return

        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        self._running = True
        self._thread = threading.Thread(
            target=self._listen_loop,
            args=(backend,),
            daemon=True,
        )
        self._thread.start()
        logger.info(f"Wake word detector started (backend={backend}, word='{self.wake_word}')")

    def stop(self):
        """Stop listening."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
        if self._detector:
            try:
                self._detector.delete()
            except Exception:
                pass
            self._detector = None

    @property
    def is_running(self) -> bool:
        return self._running

    def _detect_backend(self) -> str:
        """Detect the best available backend."""
        try:
            import pvporcupine
            return "porcupine"
        except ImportError:
            pass
        try:
            import vosk
            return "vosk"
        except ImportError:
            pass
        logger.warning("No wake word backend available (install pvporcupine or vosk)")
        return "none"

    def _listen_loop(self, backend: str):
        """Main listening loop running in a background thread."""
        if backend == "porcupine":
            self._listen_porcupine()
        elif backend == "vosk":
            self._listen_vosk()
        else:
            logger.error("No wake word backend available")

    def _listen_porcupine(self):
        """Listen using pvporcupine."""
        try:
            import pvporcupine
            import pyaudio
            import struct

            porcupine = pvporcupine.create(
                keywords=["hey google"],  # Closest built-in; custom word needs PPT file
                sensitivities=[self.sensitivity],
            )
            self._detector = porcupine

            pa = pyaudio.PyAudio()
            stream = pa.open(
                rate=porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=porcupine.frame_length,
            )

            while self._running:
                pcm = stream.read(porcupine.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from(f"h" * porcupine.frame_length, pcm)
                keyword_index = porcupine.process(pcm)
                if keyword_index >= 0:
                    logger.info("Wake word detected!")
                    if self.callback:
                        self.callback()

            stream.close()
            pa.terminate()
        except Exception as e:
            logger.error(f"Porcupine wake word error: {e}")

    def _listen_vosk(self):
        """Listen using vosk keyword spotting."""
        try:
            import vosk
            import pyaudio
            import json as _json

            model = vosk.Model(lang="en-us")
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
                    text = result.get("text", "").lower()
                    if self.wake_word in text:
                        logger.info("Wake word detected (vosk)!")
                        if self.callback:
                            self.callback()

            stream.close()
            pa.terminate()
        except Exception as e:
            logger.error(f"Vosk wake word error: {e}")


# Singleton
_detector: Optional[WakeWordDetector] = None


def get_wake_word_detector(**kwargs) -> WakeWordDetector:
    global _detector
    if _detector is None:
        _detector = WakeWordDetector(**kwargs)
    return _detector
