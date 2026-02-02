"""
Base Provider Adapter — Common interface for all LLM providers.

All provider adapters inherit from BaseProvider and implement
the unified generation, streaming, and capability interfaces.
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Callable

logger = logging.getLogger("FusionProviders")


class Modality(Enum):
    """Supported input/output modalities."""
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    EMBEDDING = "embedding"


class ProviderStatus(Enum):
    """Provider health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


@dataclass
class ProviderCapabilities:
    """What a provider/model can do."""
    text_generation: bool = True
    streaming: bool = True
    tool_calling: bool = False
    vision: bool = False
    audio_input: bool = False
    audio_output: bool = False
    image_generation: bool = False
    embeddings: bool = False
    fine_tuning: bool = False
    batch_api: bool = False
    json_mode: bool = False
    structured_output: bool = False
    max_context: int = 128000
    max_output: int = 16384
    supported_modalities: List[Modality] = field(
        default_factory=lambda: [Modality.TEXT]
    )


@dataclass
class UnifiedMessage:
    """A provider-agnostic message."""
    role: str  # "system", "user", "assistant", "developer", "tool"
    content: Any  # str, list of content parts, or structured data
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContentPart:
    """A single content part within a message (text, image, audio)."""
    type: str  # "text", "image_url", "image_base64", "audio", "video_frame"
    data: Any = None  # The actual content
    mime_type: Optional[str] = None
    detail: Optional[str] = None  # "low", "high", "auto" for images


@dataclass
class GenerationConfig:
    """Unified generation configuration."""
    model: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    top_p: float = 1.0
    stop: Optional[List[str]] = None
    stream: bool = False
    json_mode: bool = False
    json_schema: Optional[Dict] = None
    tools: Optional[List[Dict]] = None
    tool_choice: Optional[str] = None  # "auto", "none", "required", or tool name
    reasoning_effort: Optional[str] = None  # "low", "medium", "high"
    seed: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class UnifiedResponse:
    """Provider-agnostic response format."""
    text: str = ""
    role: str = "assistant"
    model: str = ""
    provider: str = ""
    finish_reason: Optional[str] = None
    tool_calls: List[Dict] = field(default_factory=list)
    usage: Dict[str, int] = field(default_factory=dict)  # prompt_tokens, completion_tokens, total_tokens
    reasoning: Optional[str] = None
    refusal: Optional[str] = None
    raw: Optional[Any] = None  # Original provider response
    latency_ms: float = 0.0
    cost_estimate: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StreamDelta:
    """A single streaming chunk."""
    text: str = ""
    reasoning: str = ""
    tool_call_id: Optional[str] = None
    tool_name: Optional[str] = None
    tool_args: str = ""
    finish_reason: Optional[str] = None
    usage: Optional[Dict[str, int]] = None


class BaseProvider(ABC):
    """
    Abstract base class for all LLM provider adapters.

    Every provider must implement generate() and stream().
    Optional methods have default no-op implementations.
    """

    def __init__(self, name: str, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url
        self._status = ProviderStatus.UNKNOWN
        self._last_check: float = 0.0
        self._latency_samples: List[float] = []
        self._error_count: int = 0
        self._request_count: int = 0

    @abstractmethod
    async def generate(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> UnifiedResponse:
        """Generate a response from the model."""
        ...

    @abstractmethod
    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
    ) -> AsyncIterator[StreamDelta]:
        """Stream a response from the model."""
        ...

    async def health_check(self) -> ProviderStatus:
        """Check if the provider is healthy."""
        try:
            start = time.time()
            test_msg = [UnifiedMessage(role="user", content="Hi")]
            test_cfg = GenerationConfig(max_tokens=5, temperature=0)
            config_model = self._get_default_model()
            if not config_model:
                self._status = ProviderStatus.UNAVAILABLE
                return self._status
            test_cfg.model = config_model
            resp = await self.generate(test_msg, test_cfg)
            latency = (time.time() - start) * 1000
            self._latency_samples.append(latency)
            if len(self._latency_samples) > 20:
                self._latency_samples = self._latency_samples[-20:]
            if resp.text:
                self._status = ProviderStatus.HEALTHY
            else:
                self._status = ProviderStatus.DEGRADED
        except Exception as e:
            logger.warning(f"Health check failed for {self.name}: {e}")
            self._status = ProviderStatus.UNAVAILABLE
        self._last_check = time.time()
        return self._status

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        """Return capabilities for this provider/model. Override per provider."""
        return ProviderCapabilities()

    def list_models(self) -> List[Dict[str, Any]]:
        """List available models. Override per provider."""
        return []

    async def list_models_live(self) -> List[Dict[str, Any]]:
        """Query the provider's API for real-time model list.

        For OpenAI-compatible providers, queries /v1/models.
        Falls back to list_models() (static MODEL_CAPS) on failure.
        Override per provider for custom APIs.
        """
        # Default: return static list
        result = self.list_models()
        if asyncio.iscoroutine(result):
            result = await result
        return result

    def _get_default_model(self) -> Optional[str]:
        """Return a default model name for health checks. Override per provider."""
        return None

    def get_status(self) -> Dict[str, Any]:
        """Get provider status summary."""
        avg_latency = (
            sum(self._latency_samples) / len(self._latency_samples)
            if self._latency_samples
            else 0
        )
        return {
            "name": self.name,
            "status": self._status.value,
            "avg_latency_ms": round(avg_latency, 1),
            "error_count": self._error_count,
            "request_count": self._request_count,
            "last_check": self._last_check,
        }

    def _record_request(self, latency_ms: float, error: bool = False):
        """Record request metrics."""
        self._request_count += 1
        self._latency_samples.append(latency_ms)
        if len(self._latency_samples) > 50:
            self._latency_samples = self._latency_samples[-50:]
        if error:
            self._error_count += 1

    def _convert_messages(self, messages: List[UnifiedMessage]) -> List[Dict]:
        """Convert UnifiedMessages to provider-native format. Override per provider."""
        result = []
        for msg in messages:
            entry = {"role": msg.role, "content": msg.content}
            if msg.name:
                entry["name"] = msg.name
            if msg.tool_call_id:
                entry["tool_call_id"] = msg.tool_call_id
            result.append(entry)
        return result
