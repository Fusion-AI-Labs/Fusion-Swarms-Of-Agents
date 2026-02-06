"""
Speech Provider Registry — Base classes and auto-discovery for TTS/STT providers.

Each provider lives in its own file under python/voice/providers/.
Providers self-register via @register_tts / @register_stt decorators.
"""

import abc
import asyncio
import importlib
import logging
import os
import pkgutil
from typing import Any, Dict, List, Optional, Type

logger = logging.getLogger("SpeechProviders")

# ── Registries ──────────────────────────────────────────────────
_tts_providers: Dict[str, Type["BaseTTSProvider"]] = {}
_stt_providers: Dict[str, Type["BaseSTTProvider"]] = {}
_provider_instances: Dict[str, Any] = {}


# ── Base Classes ────────────────────────────────────────────────
class BaseSTTProvider(abc.ABC):
    """Abstract base for all Speech-to-Text providers."""

    provider_id: str = ""
    provider_name: str = ""
    provider_type: str = "local"  # "local" or "cloud"
    supports_streaming: bool = False
    supports_batch: bool = True

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self._ready = False

    async def initialize(self) -> bool:
        """Initialize the provider (load models, validate API keys, etc).
        Returns True if ready to use."""
        self._ready = True
        return True

    @abc.abstractmethod
    async def transcribe(
        self,
        audio_data: bytes,
        audio_format: str = "wav",
        language: str = "en",
        **kwargs,
    ) -> Dict[str, Any]:
        """Transcribe audio bytes.
        Returns: {"text": str, "segments": list, "language": str, "duration": float}
        """
        ...

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        """Process a streaming audio chunk. Override for streaming support.
        Returns: {"partial": str, "is_final": bool}
        """
        raise NotImplementedError(f"{self.provider_id} does not support streaming STT")

    async def health_check(self) -> Dict[str, Any]:
        """Check if the provider is operational.
        Returns: {"ok": bool, "message": str, "latency_ms": float}
        """
        return {"ok": self._ready, "message": "initialized" if self._ready else "not initialized", "latency_ms": 0}

    def get_config_schema(self) -> List[Dict[str, Any]]:
        """Return configuration fields for this provider."""
        return []

    @property
    def is_ready(self) -> bool:
        return self._ready


class BaseTTSProvider(abc.ABC):
    """Abstract base for all Text-to-Speech providers."""

    provider_id: str = ""
    provider_name: str = ""
    provider_type: str = "local"  # "local" or "cloud"
    supports_streaming: bool = False
    supports_ssml: bool = False

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self._ready = False

    async def initialize(self) -> bool:
        """Initialize the provider. Returns True if ready."""
        self._ready = True
        return True

    @abc.abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: str = "default",
        model: str = "default",
        output_format: str = "wav",
        **kwargs,
    ) -> bytes:
        """Synthesize text to audio bytes (PCM/WAV/MP3/OGG)."""
        ...

    async def synthesize_stream(self, text: str, voice: str = "default", **kwargs):
        """Yield audio chunks for streaming TTS. Override for streaming support.
        Yields: bytes chunks
        """
        raise NotImplementedError(f"{self.provider_id} does not support streaming TTS")

    async def list_voices(self) -> List[Dict[str, Any]]:
        """Return available voices: [{"id": str, "name": str, "gender": str, "language": str}]"""
        return []

    async def health_check(self) -> Dict[str, Any]:
        return {"ok": self._ready, "message": "initialized" if self._ready else "not initialized", "latency_ms": 0}

    def get_config_schema(self) -> List[Dict[str, Any]]:
        return []

    @property
    def is_ready(self) -> bool:
        return self._ready


# ── Registration Decorators ─────────────────────────────────────
def register_stt(cls: Type[BaseSTTProvider]) -> Type[BaseSTTProvider]:
    """Decorator to register an STT provider class."""
    pid = cls.provider_id
    if not pid:
        raise ValueError(f"STT provider class {cls.__name__} has no provider_id")
    _stt_providers[pid] = cls
    logger.debug(f"Registered STT provider: {pid}")
    return cls


def register_tts(cls: Type[BaseTTSProvider]) -> Type[BaseTTSProvider]:
    """Decorator to register a TTS provider class."""
    pid = cls.provider_id
    if not pid:
        raise ValueError(f"TTS provider class {cls.__name__} has no provider_id")
    _tts_providers[pid] = cls
    logger.debug(f"Registered TTS provider: {pid}")
    return cls


# ── Provider Access ─────────────────────────────────────────────
def get_stt_provider(provider_id: str, config: Dict[str, Any] | None = None) -> BaseSTTProvider:
    """Get or create an STT provider instance."""
    key = f"stt:{provider_id}"
    if key not in _provider_instances:
        cls = _stt_providers.get(provider_id)
        if not cls:
            raise ValueError(f"Unknown STT provider: {provider_id}. Available: {list(_stt_providers.keys())}")
        _provider_instances[key] = cls(config)
    elif config:
        _provider_instances[key].config.update(config)
    return _provider_instances[key]


def get_tts_provider(provider_id: str, config: Dict[str, Any] | None = None) -> BaseTTSProvider:
    """Get or create a TTS provider instance."""
    key = f"tts:{provider_id}"
    if key not in _provider_instances:
        cls = _tts_providers.get(provider_id)
        if not cls:
            raise ValueError(f"Unknown TTS provider: {provider_id}. Available: {list(_tts_providers.keys())}")
        _provider_instances[key] = cls(config)
    elif config:
        _provider_instances[key].config.update(config)
    return _provider_instances[key]


def list_stt_providers() -> Dict[str, Dict[str, Any]]:
    """Return all registered STT providers with metadata."""
    result = {}
    for pid, cls in _stt_providers.items():
        result[pid] = {
            "id": pid,
            "name": cls.provider_name,
            "type": cls.provider_type,
            "streaming": cls.supports_streaming,
            "batch": cls.supports_batch,
        }
    return result


def list_tts_providers() -> Dict[str, Dict[str, Any]]:
    """Return all registered TTS providers with metadata."""
    result = {}
    for pid, cls in _tts_providers.items():
        result[pid] = {
            "id": pid,
            "name": cls.provider_name,
            "type": cls.provider_type,
            "streaming": cls.supports_streaming,
            "ssml": cls.supports_ssml,
        }
    return result


def reset_provider(provider_id: str):
    """Remove cached instance so next get_*_provider creates fresh one."""
    for prefix in ("stt:", "tts:"):
        key = f"{prefix}{provider_id}"
        _provider_instances.pop(key, None)


# ── Auto-Discovery ──────────────────────────────────────────────
_discovered = False

def discover_providers():
    """Import all provider modules in this package to trigger @register_* decorators."""
    global _discovered
    if _discovered:
        return
    _discovered = True

    pkg_dir = os.path.dirname(__file__)
    for finder, name, ispkg in pkgutil.iter_modules([pkg_dir]):
        if name.startswith("_"):
            continue
        try:
            importlib.import_module(f"python.voice.providers.{name}")
            logger.debug(f"Loaded provider module: {name}")
        except Exception as e:
            logger.warning(f"Failed to load provider module {name}: {e}")


def ensure_discovered():
    """Call this before any provider lookup to guarantee all providers are loaded."""
    if not _discovered:
        discover_providers()
