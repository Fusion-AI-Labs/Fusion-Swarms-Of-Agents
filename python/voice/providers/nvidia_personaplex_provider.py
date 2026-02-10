"""NVIDIA Personaplex — Real-time speech-to-speech AI via local Moshi server.

Personaplex provides full-duplex voice conversations with:
  - Real-time TTS (text-to-speech) with voice conditioning
  - Real-time STT (speech-to-text) with streaming
  - Persona/prompt control for character customization
  - Full-duplex operation (interruptions supported)

Architecture:
  - Rust Core: WebSocket client + Mimi codec (rust_core/src/personaplex/)
  - Python Bridge: This provider interfaces with Rust via PyO3 bindings
  - Moshi Server: Local GPU server running the 7B parameter model
"""

import asyncio
import json
import logging
import os
import struct
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

from python.voice.providers import BaseSTTProvider, BaseTTSProvider, register_stt, register_tts

logger = logging.getLogger("provider.nvidia_personaplex")

# Default configuration
DEFAULT_SAMPLE_RATE = 24000
DEFAULT_VOICE = "NATF2"
DEFAULT_WEBSOCKET_PORT = 8998

# Available voice embeddings (from Personaplex repo)
VOICE_EMBEDDINGS = {
    # Natural Female voices
    "NATF0": {"name": "Natural Female 0", "gender": "F", "description": "Soft, gentle"},
    "NATF1": {"name": "Natural Female 1", "gender": "F", "description": "Clear, professional"},
    "NATF2": {"name": "Natural Female 2", "gender": "F", "description": "Warm, conversational"},
    "NATF3": {"name": "Natural Female 3", "gender": "F", "description": "Energetic, bright"},
    # Natural Male voices
    "NATM0": {"name": "Natural Male 0", "gender": "M", "description": "Deep, calm"},
    "NATM1": {"name": "Natural Male 1", "gender": "M", "description": "Friendly, approachable"},
    "NATM2": {"name": "Natural Male 2", "gender": "M", "description": "Professional, authoritative"},
    "NATM3": {"name": "Natural Male 3", "gender": "M", "description": "Youthful, casual"},
    # Variety Female voices
    "VARF0": {"name": "Variety Female 0", "gender": "F", "description": "Animated, expressive"},
    "VARF1": {"name": "Variety Female 1", "gender": "F", "description": "Smooth, sophisticated"},
    "VARF2": {"name": "Variety Female 2", "gender": "F", "description": "Playful, energetic"},
    "VARF3": {"name": "Variety Female 3", "gender": "F", "description": "Serious, focused"},
    "VARF4": {"name": "Variety Female 4", "gender": "F", "description": "Melodic, soothing"},
    # Variety Male voices
    "VARM0": {"name": "Variety Male 0", "gender": "M", "description": "Robust, confident"},
    "VARM1": {"name": "Variety Male 1", "gender": "M", "description": "Soft-spoken, thoughtful"},
    "VARM2": {"name": "Variety Male 2", "gender": "M", "description": "Dynamic, engaging"},
    "VARM3": {"name": "Variety Male 3", "gender": "M", "description": "Measured, precise"},
    "VARM4": {"name": "Variety Male 4", "gender": "M", "description": "Cheerful, upbeat"},
}

# Default personas
DEFAULT_PERSONAS = {
    "default": "You are a helpful AI assistant.",
    "professional": "You are a professional business assistant. Speak clearly and concisely.",
    "friendly": "You are a friendly and warm conversational partner. Be casual and approachable.",
    "teacher": "You are a patient teacher who explains complex topics simply.",
    "creative": "You are a creative storyteller with a vivid imagination.",
}


def _get_config(key: str, default: Any = None) -> Any:
    """Get configuration from environment or config dict."""
    return os.environ.get(f"PERSONAPLEX_{key}", default)


def _load_fusion_core() -> Optional[Any]:
    """Try to import the fusion_core Rust bindings.
    
    Returns the module if available, None otherwise.
    """
    try:
        # Try multiple import paths
        try:
            import fusion_core
            return fusion_core
        except ImportError:
            # Try with project root in path
            import sys
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            rust_core_path = os.path.join(project_root, "rust_core", "target", "release")
            if rust_core_path not in sys.path:
                sys.path.insert(0, rust_core_path)
            
            import fusion_core
            return fusion_core
    except ImportError as e:
        logger.debug(f"fusion_core not available: {e}")
        return None


@register_tts
@register_stt
class NvidiaPersonaplexProvider(BaseTTSProvider, BaseSTTProvider):
    """NVIDIA Personaplex speech-to-speech AI provider.
    
    Combines TTS and STT in a single full-duplex conversation model.
    Runs locally on GPU for low latency and privacy.
    """
    
    # Provider metadata
    provider_id = "nvidia_personaplex"
    provider_name = "NVIDIA Personaplex"
    provider_type = "local"
    supports_streaming = True
    supports_ssml = False
    supports_batch = True
    
    def __init__(self, config: Dict[str, Any] | None = None):
        super().__init__(config)
        self._rust_service: Optional[Any] = None
        
        # Load configuration with priority: passed config > environment > defaults
        self._websocket_port = int(self._get_config("websocket_port", DEFAULT_WEBSOCKET_PORT))
        self._voice = self._get_config("voice", DEFAULT_VOICE)
        self._persona = self._get_config("persona", "default")
        self._custom_prompt = self._get_config("custom_prompt", "")
        self._cuda_device = int(self._get_config("cuda_device", 0))
        self._model_path = self._get_config("model_path", "")
        self._voice_path = self._get_config("voice_path", "./data/personaplex/voices")
        self._max_gpu_memory = int(self._get_config("max_gpu_memory", 0))
        self._enabled = self._get_config("enabled", "true").lower() == "true"
        
        self._fusion_core = _load_fusion_core()
    
    def _get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value with priority:
        1. Passed config dict
        2. Environment variable (PERSONAPLEX_*)
        3. Default value
        """
        # Check passed config first
        if key in self.config:
            return self.config[key]
        # Check environment variable
        env_val = os.environ.get(f"PERSONAPLEX_{key.upper()}")
        if env_val is not None:
            return env_val
        # Return default
        return default
        
    async def initialize(self) -> bool:
        """Initialize the Personaplex service.
        
        Starts the Rust core service which manages:
        - Moshi server communication
        - Mimi audio codec
        - WebSocket client
        """
        if self._ready:
            return True
            
        logger.info("Initializing NVIDIA Personaplex provider...")
        
        # Check CUDA availability
        cuda_ok = await self._check_cuda()
        if not cuda_ok:
            logger.error("CUDA not available - Personaplex requires GPU")
            return False
        
        # Start Rust service
        if not await self._start_rust_service():
            logger.error("Failed to start Rust Personaplex service")
            return False
        
        # Wait for service to be ready
        if not await self._wait_for_ready():
            logger.error("Personaplex service did not become ready")
            return False
        
        self._ready = True
        logger.info("NVIDIA Personaplex provider ready")
        return True
    
    async def shutdown(self):
        """Shutdown the Personaplex service."""
        logger.info("Shutting down NVIDIA Personaplex provider...")
        
        if self._rust_service:
            try:
                self._rust_service.shutdown()
            except Exception as e:
                logger.warning(f"Error shutting down Rust service: {e}")
            self._rust_service = None
        
        self._ready = False
        logger.info("NVIDIA Personaplex provider stopped")
    
    async def _check_cuda(self) -> bool:
        """Check if CUDA is available via Rust bindings or nvidia-smi."""
        # Try Rust bindings first
        if self._fusion_core:
            try:
                result = await self._fusion_core.check_cuda()
                if result.get("available", False):
                    gpu_count = result.get("gpu_count", 0)
                    logger.info(f"CUDA available via Rust: {gpu_count} GPU(s)")
                    return True
            except Exception as e:
                logger.debug(f"Rust CUDA check failed: {e}")
        
        # Fallback to nvidia-smi
        try:
            proc = await asyncio.create_subprocess_exec(
                "nvidia-smi", "-L",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=5)
            if proc.returncode == 0:
                gpu_count = len([l for l in stdout.decode().split('\n') if 'GPU' in l])
                logger.info(f"CUDA available via nvidia-smi: {gpu_count} GPU(s)")
                return True
        except Exception as e:
            logger.warning(f"nvidia-smi check failed: {e}")
        
        return False
    
    async def _start_rust_service(self) -> bool:
        """Start the Rust Personaplex service."""
        logger.info("Starting Rust Personaplex service...")
        
        if self._fusion_core:
            try:
                # Create new PersonaplexService instance
                self._rust_service = self._fusion_core.PersonaplexService()
                
                # Initialize the service
                result = await self._rust_service.initialize(
                    self._websocket_port,
                    DEFAULT_SAMPLE_RATE,
                )
                
                if result.get("success", False):
                    logger.info(f"Rust service initialized on port {self._websocket_port}")
                    return True
                else:
                    logger.error(f"Rust service init failed: {result}")
                    return False
            except Exception as e:
                logger.error(f"Failed to start Rust service: {e}")
                self._rust_service = None
                return False
        else:
            # Stub implementation when Rust bindings not available
            logger.warning("fusion_core not available - using stub implementation")
            await asyncio.sleep(0.5)
            return True
    
    async def _wait_for_ready(self, timeout: float = 30.0) -> bool:
        """Wait for the service to become ready."""
        # If we have a Rust service instance, check its health directly
        if self._rust_service:
            try:
                result = await self._rust_service.health_check()
                if result.get("ok", False):
                    return True
            except Exception as e:
                logger.warning(f"Health check failed: {e}")
        
        # Otherwise, poll health_check
        start = time.time()
        while time.time() - start < timeout:
            health = await self.health_check()
            if health.get("ok", False):
                return True
            await asyncio.sleep(0.5)
        return False
    
    async def synthesize(
        self,
        text: str,
        voice: str = "default",
        model: str = "default",
        output_format: str = "wav",
        **kwargs,
    ) -> bytes:
        """Synthesize text to speech using Personaplex.
        
        Note: Personaplex is conversational, so this initiates a conversation
        turn and returns the audio response.
        """
        if not self._ready:
            await self.initialize()
        
        voice = voice if voice != "default" else self._voice
        persona_prompt = self._get_persona_prompt()
        
        logger.debug(f"Synthesizing with Personaplex: voice={voice}, text={text[:50]}...")
        
        if self._rust_service:
            try:
                # Convert text to audio data (placeholder)
                text_bytes = text.encode('utf-8')
                result = await self._rust_service.process_audio(
                    text_bytes,
                    voice,
                    persona_prompt,
                )
                
                if result.get("audio"):
                    return bytes(result["audio"])
            except Exception as e:
                logger.error(f"Rust synthesis failed: {e}")
        
        # Fallback: return silent WAV
        return self._generate_silent_wav(1.0)
    
    async def synthesize_stream(
        self,
        text: str,
        voice: str = "default",
        **kwargs,
    ) -> AsyncGenerator[bytes, None]:
        """Stream audio chunks for real-time TTS.
        
        Yields audio chunks as they become available.
        """
        if not self._ready:
            await self.initialize()
        
        voice = voice if voice != "default" else self._voice
        persona_prompt = self._get_persona_prompt()
        
        logger.debug(f"Streaming synthesis with Personaplex: voice={voice}")
        
        if self._rust_service:
            try:
                # Process and yield chunks
                text_bytes = text.encode('utf-8')
                result = await self._rust_service.process_audio(
                    text_bytes,
                    voice,
                    persona_prompt,
                )
                
                if result.get("audio"):
                    yield bytes(result["audio"])
                else:
                    yield self._generate_silent_wav(0.1)
            except Exception as e:
                logger.error(f"Streaming synthesis failed: {e}")
                yield self._generate_silent_wav(0.1)
        else:
            yield self._generate_silent_wav(0.1)
    
    async def transcribe(
        self,
        audio_data: bytes,
        audio_format: str = "wav",
        language: str = "en",
        **kwargs,
    ) -> Dict[str, Any]:
        """Transcribe audio to text using Personaplex.
        
        In a full-duplex conversation, this sends audio and receives
        both the transcription and the AI's response.
        """
        if not self._ready:
            await self.initialize()
        
        logger.debug(f"Transcribing with Personaplex: format={audio_format}, size={len(audio_data)}")
        
        if self._rust_service:
            try:
                result = await self._rust_service.process_audio(
                    audio_data,
                    None,  # No voice for transcription
                    None,  # No persona for transcription
                )
                
                return {
                    "text": result.get("text", ""),
                    "segments": [],
                    "language": language,
                    "duration": 0.0,
                    "provider": self.provider_id,
                }
            except Exception as e:
                logger.error(f"Transcription failed: {e}")
        
        return {
            "text": "",
            "segments": [],
            "language": language,
            "duration": 0.0,
            "provider": self.provider_id,
        }
    
    async def transcribe_stream(
        self,
        audio_chunk: bytes,
        **kwargs,
    ) -> Dict[str, Any]:
        """Process a streaming audio chunk.
        
        Returns partial transcription results.
        """
        if not self._ready:
            await self.initialize()
        
        if self._rust_service:
            try:
                result = await self._rust_service.process_audio(
                    audio_chunk,
                    None,
                    None,
                )
                return {
                    "partial": result.get("text", ""),
                    "is_final": result.get("is_complete", False),
                }
            except Exception as e:
                logger.error(f"Streaming transcription failed: {e}")
        
        return {
            "partial": "",
            "is_final": False,
        }
    
    def _get_persona_prompt(self) -> str:
        """Get the current persona prompt."""
        if self._custom_prompt:
            return self._custom_prompt
        return DEFAULT_PERSONAS.get(self._persona, DEFAULT_PERSONAS["default"])
    
    async def list_voices(self) -> List[Dict[str, Any]]:
        """Return available voice embeddings."""
        voices = []
        for voice_id, info in VOICE_EMBEDDINGS.items():
            voices.append({
                "id": voice_id,
                "name": info["name"],
                "gender": info["gender"],
                "language": "en",
                "description": info["description"],
            })
        return voices
    
    async def list_personas(self) -> Dict[str, str]:
        """Return available persona templates."""
        return DEFAULT_PERSONAS.copy()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check if the Personaplex service is healthy."""
        t0 = time.time()
        
        if not self._ready:
            # Check if we can at least verify CUDA
            cuda_ok = await self._check_cuda()
            return {
                "ok": False,
                "message": "Not initialized",
                "cuda_available": cuda_ok,
                "latency_ms": round((time.time() - t0) * 1000, 1),
            }
        
        # Check Rust service health
        if self._rust_service:
            try:
                result = await self._rust_service.health_check()
                result["latency_ms"] = round((time.time() - t0) * 1000, 1)
                result["voice"] = self._voice
                result["persona"] = self._persona
                return result
            except Exception as e:
                logger.error(f"Health check failed: {e}")
                return {
                    "ok": False,
                    "message": str(e),
                    "latency_ms": round((time.time() - t0) * 1000, 1),
                }
        
        return {
            "ok": True,
            "message": "Stub mode - no Rust service",
            "latency_ms": round((time.time() - t0) * 1000, 1),
            "cuda_available": True,
            "voice": self._voice,
            "persona": self._persona,
        }
    
    def get_config_schema(self) -> List[Dict[str, Any]]:
        """Return configuration fields for this provider."""
        return [
            {
                "name": "voice",
                "type": "select",
                "label": "Voice",
                "options": list(VOICE_EMBEDDINGS.keys()),
                "default": DEFAULT_VOICE,
            },
            {
                "name": "persona",
                "type": "select",
                "label": "Persona",
                "options": list(DEFAULT_PERSONAS.keys()),
                "default": "default",
            },
            {
                "name": "custom_prompt",
                "type": "textarea",
                "label": "Custom System Prompt",
                "default": "",
            },
            {
                "name": "websocket_port",
                "type": "number",
                "label": "WebSocket Port",
                "default": DEFAULT_WEBSOCKET_PORT,
            },
            {
                "name": "cuda_device",
                "type": "number",
                "label": "CUDA Device ID",
                "default": 0,
            },
            {
                "name": "model_path",
                "type": "text",
                "label": "Model Path (optional)",
                "default": "",
            },
        ]
    
    def _generate_silent_wav(self, duration_secs: float) -> bytes:
        """Generate a silent WAV file for stub implementation."""
        sample_rate = DEFAULT_SAMPLE_RATE
        num_samples = int(sample_rate * duration_secs)
        pcm_data = b"\x00\x00" * num_samples  # Silent PCM16
        
        # WAV header
        header = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF",
            36 + len(pcm_data),
            b"WAVE",
            b"fmt ",
            16,  # fmt chunk size
            1,   # PCM format
            1,   # channels
            sample_rate,
            sample_rate * 2,  # byte rate
            2,   # block align
            16,  # bits per sample
            b"data",
            len(pcm_data),
        )
        
        return header + pcm_data


# Convenience function for direct access
def get_provider(config: Dict[str, Any] | None = None) -> NvidiaPersonaplexProvider:
    """Get or create a Personaplex provider instance."""
    from python.voice.providers import get_tts_provider
    return get_tts_provider("nvidia_personaplex", config)
