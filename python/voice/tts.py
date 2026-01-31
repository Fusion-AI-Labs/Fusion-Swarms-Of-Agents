"""
Text-to-Speech (TTS) - Voice output integration.

Wraps the existing kokoro_tts.py helper with additional
output management and streaming support.
"""

import asyncio
import logging
import os
import tempfile
from typing import Optional

logger = logging.getLogger("FusionTTS")


class TextToSpeech:
    """
    Text-to-speech engine integrating with kokoro_tts and system TTS.

    Supports multiple backends with automatic fallback.
    Supports switching between female English voices with different
    accents (American, British, French, Indian, Italian, Spanish,
    Brazilian, Japanese, Chinese).
    """

    def __init__(
        self,
        backend: str = "auto",  # "auto", "kokoro", "espeak", "piper"
        voice: str = "default",
        speed: float = 1.0,
        output_device: str = "default",
    ):
        self.backend = backend
        self.voice = voice
        self.speed = speed
        self.output_device = output_device

    def set_voice(self, profile_name: str) -> dict:
        """Switch voice profile (e.g. 'british-emma', 'french-siwis').

        Works with the Kokoro backend. For espeak, pass an espeak voice name.
        """
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            from python.helpers.kokoro_tts import set_voice
            return set_voice(profile_name)
        else:
            self.voice = profile_name
            return {"profile": profile_name, "backend": backend}

    def get_current_voice(self) -> dict:
        """Get the currently active voice profile."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            from python.helpers.kokoro_tts import get_current_voice
            return get_current_voice()
        return {"profile": self.voice, "backend": backend}

    def list_voices(self) -> dict:
        """List all available female English voice profiles."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            from python.helpers.kokoro_tts import list_voices
            return list_voices()
        elif backend == "espeak":
            return self._list_espeak_voices()
        return {"voices": [], "backend": backend}

    def list_voices_by_accent(self) -> dict:
        """List voices grouped by accent/country."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            from python.helpers.kokoro_tts import list_voices_by_accent
            return list_voices_by_accent()
        return {}

    def _list_espeak_voices(self) -> dict:
        """List espeak female English voices by accent."""
        return {
            "american":    {"voice_id": "en-us+f3", "accent": "American",    "country": "USA"},
            "british":     {"voice_id": "en-gb+f3", "accent": "British",     "country": "England"},
            "australian":  {"voice_id": "en-au+f3", "accent": "Australian",  "country": "Australia"},
            "scottish":    {"voice_id": "en-sc+f3", "accent": "Scottish",    "country": "Scotland"},
            "irish":       {"voice_id": "en-ie+f3", "accent": "Irish",       "country": "Ireland"},
            "south-african": {"voice_id": "en-za+f3", "accent": "South African", "country": "South Africa"},
            "indian":      {"voice_id": "en-in+f3", "accent": "Indian",      "country": "India"},
            "caribbean":   {"voice_id": "en-jm+f3", "accent": "Caribbean",   "country": "Jamaica"},
        }

    async def speak(self, text: str) -> bool:
        """Speak text aloud."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            return await self._speak_kokoro(text)
        elif backend == "espeak":
            return await self._speak_espeak(text)
        elif backend == "piper":
            return await self._speak_piper(text)
        else:
            logger.warning("No TTS backend available")
            return False

    async def synthesize_to_file(self, text: str, output_path: str) -> bool:
        """Synthesize speech to an audio file."""
        backend = self.backend
        if backend == "auto":
            backend = self._detect_backend()

        if backend == "kokoro":
            return await self._synthesize_kokoro(text, output_path)
        elif backend == "espeak":
            return await self._synthesize_espeak(text, output_path)
        elif backend == "piper":
            return await self._synthesize_piper(text, output_path)
        return False

    def _detect_backend(self) -> str:
        try:
            from python.helpers.kokoro_tts import speak
            return "kokoro"
        except ImportError:
            pass
        import shutil
        if shutil.which("espeak-ng") or shutil.which("espeak"):
            return "espeak"
        if shutil.which("piper"):
            return "piper"
        return "none"

    async def _speak_kokoro(self, text: str) -> bool:
        try:
            from python.helpers.kokoro_tts import speak
            speak(text)
            return True
        except Exception as e:
            logger.error(f"Kokoro TTS error: {e}")
            return False

    async def _speak_espeak(self, text: str) -> bool:
        try:
            cmd = "espeak-ng" if os.path.exists("/usr/bin/espeak-ng") else "espeak"
            proc = await asyncio.create_subprocess_exec(
                cmd, "-s", str(int(175 * self.speed)), text,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"espeak TTS error: {e}")
            return False

    async def _speak_piper(self, text: str) -> bool:
        try:
            proc = await asyncio.create_subprocess_shell(
                f"echo '{text}' | piper --output_raw | aplay -r 22050 -f S16_LE",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"Piper TTS error: {e}")
            return False

    async def _synthesize_kokoro(self, text: str, path: str) -> bool:
        try:
            from python.helpers.kokoro_tts import synthesize
            synthesize(text, path)
            return os.path.exists(path)
        except Exception as e:
            logger.error(f"Kokoro synthesize error: {e}")
            return False

    async def _synthesize_espeak(self, text: str, path: str) -> bool:
        try:
            cmd = "espeak-ng" if os.path.exists("/usr/bin/espeak-ng") else "espeak"
            proc = await asyncio.create_subprocess_exec(
                cmd, "-w", path, text,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"espeak synthesize error: {e}")
            return False

    async def _synthesize_piper(self, text: str, path: str) -> bool:
        try:
            proc = await asyncio.create_subprocess_shell(
                f"echo '{text}' | piper --output_file {path}",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"Piper synthesize error: {e}")
            return False


# Singleton
_tts: Optional[TextToSpeech] = None


def get_tts(**kwargs) -> TextToSpeech:
    global _tts
    if _tts is None:
        _tts = TextToSpeech(**kwargs)
    return _tts
