"""
Global LLM Provider & Model Registry — Complete 2026 Landscape.

Master catalog of all 40 providers, their models, capabilities, pricing,
and API configuration. Updated with live API data Feb 5, 2026.

Covers: OpenAI (20), Anthropic (3), Google DeepMind (4), Meta/Llama (3),
DeepSeek (3), Alibaba/Qwen (7), Mistral AI (4), xAI/Grok (12), Cohere (4),
Tencent/Hunyuan (3), Microsoft/Phi (2), Cerebras (1), Groq (3), NVIDIA (1),
G42/Inception (2), TII/Falcon (3), SambaNova (1), AWS/Bedrock (2),
Moonshot AI/Kimi (14), Zhipu AI (2), Z.ai (4), Perplexity (2), 01.AI (1),
Hugging Face (1), Together AI (2), Databricks (1), Venice.ai (27), Voyage AI (1),
AI Singapore (1), Upstage (1), Ollama (10 defaults + live detection),
IBM (1), Salesforce (2), ServiceNow (1), SAP (1), Oracle (1), Apple (1),
Baidu (1), Naver (1), Kyutai (1).
"""

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionModelRegistry")


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ProviderTier(Enum):
    """Provider classification tier."""
    HYPERSCALER = "hyperscaler"           # Big Tech (OpenAI, Google, Meta, Microsoft, Amazon, Apple)
    FRONTIER_LAB = "frontier_lab"         # Specialized labs (Anthropic, Mistral, Cohere, xAI, 01.AI, Kyutai)
    REGIONAL_GIANT = "regional_giant"     # Asian/Middle East (Alibaba, DeepSeek, Tencent, Baidu, G42, TII, Naver)
    ENTERPRISE_LEGACY = "enterprise_legacy"  # IBM, Salesforce, ServiceNow, SAP, Oracle
    HARDWARE_INFERENCE = "hardware_inference"  # Cerebras, Groq, SambaNova
    INFRASTRUCTURE = "infrastructure"     # Together AI, Hugging Face, NVIDIA, Databricks, Voyage AI
    LOCAL_PLATFORM = "local_platform"     # Ollama
    PRIVACY = "privacy"                   # Venice.ai
    REGIONAL_LAB = "regional_lab"         # AI Singapore, Upstage


class ModelCapability(Enum):
    TEXT_GENERATION = "text_generation"
    REASONING = "reasoning"
    CODING = "coding"
    VISION = "vision"
    AUDIO_INPUT = "audio_input"
    AUDIO_OUTPUT = "audio_output"
    IMAGE_GENERATION = "image_generation"
    VIDEO_GENERATION = "video_generation"
    VIDEO_UNDERSTANDING = "video_understanding"
    TOOL_USE = "tool_use"
    STREAMING = "streaming"
    JSON_MODE = "json_mode"
    EMBEDDINGS = "embeddings"
    RAG = "rag"
    SEARCH = "search"
    FINE_TUNING = "fine_tuning"
    BATCH = "batch"
    REALTIME_VOICE = "realtime_voice"
    LONG_CONTEXT = "long_context"
    MULTILINGUAL = "multilingual"
    ON_DEVICE = "on_device"
    MCP = "mcp"


class Architecture(Enum):
    DENSE_TRANSFORMER = "dense_transformer"
    MOE = "mixture_of_experts"
    HYBRID_MAMBA = "hybrid_mamba_transformer"
    SSM = "state_space_model"
    WAFER_SCALE = "wafer_scale"
    LPU = "lpu"
    RDU = "rdu"


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------

@dataclass
class ModelSpec:
    """Full specification for a single model."""
    id: str                                     # Model ID for API calls
    name: str                                   # Human-readable name
    provider: str                               # Provider key
    family: str = ""                            # Model family (e.g. "gpt-5", "claude-4.5")
    version: str = ""                           # Version string
    params_total: Optional[str] = None          # e.g. "685B", "235B-A22B"
    params_active: Optional[str] = None         # Active params for MoE
    architecture: Architecture = Architecture.DENSE_TRANSFORMER
    context_window: int = 128000                # Max context tokens
    max_output: int = 16384                     # Max output tokens
    capabilities: List[ModelCapability] = field(default_factory=list)
    input_cost_per_1m: float = 0.0              # USD per 1M input tokens
    output_cost_per_1m: float = 0.0             # USD per 1M output tokens
    languages: int = 1                          # Number of supported languages
    release_date: str = ""                      # YYYY-MM or YYYY-MM-DD
    license: str = "proprietary"                # "apache-2.0", "mit", "proprietary", etc.
    speed_tokens_per_sec: Optional[int] = None  # Benchmark inference speed
    notes: str = ""
    deprecated: bool = False
    aliases: List[str] = field(default_factory=list)


@dataclass
class ProviderSpec:
    """Full specification for a provider."""
    key: str                          # Internal key
    name: str                         # Display name
    tier: ProviderTier = ProviderTier.FRONTIER_LAB
    region: str = "US"                # Primary region
    api_base_url: str = ""
    api_key_env: str = ""             # Environment variable for API key
    api_format: str = "openai"        # "openai", "anthropic", "google", "custom"
    models: List[ModelSpec] = field(default_factory=list)
    description: str = ""
    website: str = ""
    supports_streaming: bool = True
    supports_tool_use: bool = True
    supports_batch: bool = False
    supports_fine_tuning: bool = False
    supports_embeddings: bool = False
    rank: int = 99                    # Global ranking (1-30)


# ---------------------------------------------------------------------------
# COMPLETE PROVIDER & MODEL REGISTRY
# ---------------------------------------------------------------------------

def _cap(*caps: ModelCapability) -> List[ModelCapability]:
    """Helper to build capability lists."""
    return list(caps)

_TEXT = ModelCapability.TEXT_GENERATION
_REASON = ModelCapability.REASONING
_CODE = ModelCapability.CODING
_VISION = ModelCapability.VISION
_AUDIO_IN = ModelCapability.AUDIO_INPUT
_AUDIO_OUT = ModelCapability.AUDIO_OUTPUT
_IMG_GEN = ModelCapability.IMAGE_GENERATION
_VID_GEN = ModelCapability.VIDEO_GENERATION
_VID_IN = ModelCapability.VIDEO_UNDERSTANDING
_TOOL = ModelCapability.TOOL_USE
_STREAM = ModelCapability.STREAMING
_JSON = ModelCapability.JSON_MODE
_EMBED = ModelCapability.EMBEDDINGS
_RAG = ModelCapability.RAG
_SEARCH = ModelCapability.SEARCH
_FT = ModelCapability.FINE_TUNING
_BATCH = ModelCapability.BATCH
_VOICE = ModelCapability.REALTIME_VOICE
_LONG_CTX = ModelCapability.LONG_CONTEXT
_MULTI_LANG = ModelCapability.MULTILINGUAL
_ON_DEVICE = ModelCapability.ON_DEVICE
_MCP = ModelCapability.MCP


# =====================================================================
# 1. OpenAI (#1)
# =====================================================================
OPENAI = ProviderSpec(
    key="openai", name="OpenAI", tier=ProviderTier.HYPERSCALER, rank=1,
    region="US", api_base_url="https://api.openai.com/v1",
    api_key_env="OPENAI_API_KEY", api_format="openai",
    website="https://openai.com",
    description="GPT-5.2, o1, GPT-4.1 series. Agentic reasoning leader.",
    supports_streaming=True, supports_tool_use=True,
    supports_batch=True, supports_fine_tuning=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="gpt-5.2", name="GPT-5.2", provider="openai", family="gpt-5",
            version="5.2", context_window=400000, max_output=32768,
            architecture=Architecture.DENSE_TRANSFORMER,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _AUDIO_IN, _AUDIO_OUT, _TOOL, _STREAM, _JSON, _LONG_CTX, _BATCH, _MCP),
            input_cost_per_1m=5.0, output_cost_per_1m=15.0,
            release_date="2025-12", notes="Flagship. #1 on AI Intelligence Index v4.0. Agentic focus.",
            aliases=["gpt-5.2-thinking", "gpt-5.2-instant", "gpt-5.2-pro"],
        ),
        ModelSpec(
            id="gpt-5.1", name="GPT-5.1", provider="openai", family="gpt-5",
            version="5.1", context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _BATCH),
            input_cost_per_1m=3.0, output_cost_per_1m=12.0,
            release_date="2025-11", notes="Adaptive reasoning. Dynamic thinking time.",
            aliases=["gpt-5.1-chat-latest"],
        ),
        ModelSpec(
            id="gpt-5.1-codex", name="GPT-5.1 Codex", provider="openai", family="gpt-5",
            version="5.1-codex", context_window=256000, max_output=65536,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=3.0, output_cost_per_1m=12.0,
            release_date="2025-11", notes="Codex variant optimized for agentic coding.",
            aliases=["gpt-5.1-codex-mini", "codex-mini-latest"],
        ),
        ModelSpec(
            id="o1", name="o1", provider="openai", family="o1",
            version="1", context_window=200000, max_output=100000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=15.0, output_cost_per_1m=60.0,
            release_date="2025-01", notes="Reasoning-first model. Extended thinking.",
        ),
        ModelSpec(
            id="o4-mini", name="o4-mini", provider="openai", family="o4",
            version="mini", context_window=200000, max_output=100000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=1.1, output_cost_per_1m=4.4,
            release_date="2025-04", notes="Efficient reasoning model.",
        ),
        ModelSpec(
            id="gpt-4.1", name="GPT-4.1", provider="openai", family="gpt-4.1",
            version="4.1", context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX, _FT, _BATCH),
            input_cost_per_1m=2.0, output_cost_per_1m=8.0,
            release_date="2025-04", notes="1M context. Coding + instruction following.",
        ),
        ModelSpec(
            id="gpt-4.1-mini", name="GPT-4.1 Mini", provider="openai", family="gpt-4.1",
            version="4.1-mini", context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX, _FT, _BATCH),
            input_cost_per_1m=0.4, output_cost_per_1m=1.6,
            release_date="2025-04", notes="Cost-efficient workhorse.",
        ),
        ModelSpec(
            id="gpt-4.1-nano", name="GPT-4.1 Nano", provider="openai", family="gpt-4.1",
            version="4.1-nano", context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _LONG_CTX, _BATCH),
            input_cost_per_1m=0.1, output_cost_per_1m=0.4,
            release_date="2025-04", notes="Ultra-cheap. Classification, routing, extraction.",
        ),
        ModelSpec(
            id="gpt-image-1", name="GPT Image 1", provider="openai", family="gpt-image",
            capabilities=_cap(_IMG_GEN, _VISION),
            input_cost_per_1m=5.0, output_cost_per_1m=40.0,
            release_date="2025-04", notes="Native image generation.",
        ),
        ModelSpec(
            id="gpt-5", name="GPT-5", provider="openai", family="gpt-5",
            version="5.0", context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _BATCH),
            input_cost_per_1m=4.0, output_cost_per_1m=12.0,
            release_date="2025-09", notes="Base GPT-5 model. Strong general-purpose reasoning.",
            aliases=["gpt-5-chat-latest"],
        ),
        ModelSpec(
            id="gpt-5-pro", name="GPT-5 Pro", provider="openai", family="gpt-5",
            version="5.0-pro", context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=10.0, output_cost_per_1m=30.0,
            release_date="2025-09", notes="Premium reasoning variant. Extended thinking.",
        ),
        ModelSpec(
            id="gpt-5-mini", name="GPT-5 Mini", provider="openai", family="gpt-5",
            version="5.0-mini", context_window=256000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _BATCH),
            input_cost_per_1m=0.8, output_cost_per_1m=3.2,
            release_date="2025-09", notes="Cost-efficient GPT-5 variant.",
        ),
        ModelSpec(
            id="gpt-5-nano", name="GPT-5 Nano", provider="openai", family="gpt-5",
            version="5.0-nano", context_window=256000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _BATCH),
            input_cost_per_1m=0.15, output_cost_per_1m=0.6,
            release_date="2025-09", notes="Ultra-cheap GPT-5 for classification and routing.",
        ),
        ModelSpec(
            id="gpt-5-codex", name="GPT-5 Codex", provider="openai", family="gpt-5",
            version="5.0-codex", context_window=256000, max_output=65536,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=3.0, output_cost_per_1m=12.0,
            release_date="2025-09", notes="GPT-5 Codex variant for agentic coding tasks.",
        ),
        ModelSpec(
            id="gpt-5-search-api", name="GPT-5 Search API", provider="openai", family="gpt-5",
            version="5.0-search", context_window=256000, max_output=16384,
            capabilities=_cap(_TEXT, _SEARCH, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=3.0, output_cost_per_1m=12.0,
            release_date="2025-09", notes="Search-augmented generation with web grounding.",
        ),
        ModelSpec(
            id="gpt-4o", name="GPT-4o", provider="openai", family="gpt-4o",
            version="4o", context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _VISION, _AUDIO_IN, _AUDIO_OUT, _TOOL, _STREAM, _JSON, _FT, _BATCH),
            input_cost_per_1m=2.5, output_cost_per_1m=10.0,
            release_date="2024-05", notes="Omni model. Native multimodal (text, vision, audio).",
        ),
        ModelSpec(
            id="gpt-4o-mini", name="GPT-4o Mini", provider="openai", family="gpt-4o",
            version="4o-mini", context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _FT, _BATCH),
            input_cost_per_1m=0.15, output_cost_per_1m=0.6,
            release_date="2024-07", notes="Cost-efficient multimodal model.",
        ),
        ModelSpec(
            id="computer-use-preview", name="Computer Use Preview", provider="openai",
            family="computer-use", context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=3.0, output_cost_per_1m=12.0,
            release_date="2025-03", notes="Agentic computer use — GUI interaction and automation.",
        ),
        ModelSpec(
            id="gpt-audio", name="GPT Audio", provider="openai", family="gpt-audio",
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _AUDIO_IN, _AUDIO_OUT, _STREAM),
            release_date="2025-06", notes="Audio-native model for speech tasks.",
        ),
        ModelSpec(
            id="gpt-4o-transcribe", name="GPT-4o Transcribe", provider="openai", family="gpt-4o",
            version="4o-transcribe", context_window=128000,
            capabilities=_cap(_AUDIO_IN, _TEXT, _STREAM),
            release_date="2025-03", notes="Optimized for speech-to-text transcription.",
        ),
        ModelSpec(
            id="gpt-4o-mini-transcribe", name="GPT-4o Mini Transcribe", provider="openai",
            family="gpt-4o", version="4o-mini-transcribe", context_window=128000,
            capabilities=_cap(_AUDIO_IN, _TEXT, _STREAM),
            release_date="2025-03", notes="Cost-efficient transcription model.",
        ),
    ],
)

# =====================================================================
# 2. Anthropic (#2)
# =====================================================================
ANTHROPIC = ProviderSpec(
    key="anthropic", name="Anthropic", tier=ProviderTier.FRONTIER_LAB, rank=2,
    region="US", api_base_url="https://api.anthropic.com",
    api_key_env="ANTHROPIC_API_KEY", api_format="anthropic",
    website="https://anthropic.com",
    description="Claude 4.5 Opus/Sonnet/Haiku. Enterprise leader (~32% market). #1 WebDev, SWE-bench.",
    supports_streaming=True, supports_tool_use=True,
    supports_batch=True, supports_fine_tuning=False, supports_embeddings=False,
    models=[
        ModelSpec(
            id="claude-opus-4-5-20251101", name="Claude Opus 4.5", provider="anthropic", family="claude-4.5",
            version="opus-4.5", context_window=200000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MCP, _BATCH),
            input_cost_per_1m=15.0, output_cost_per_1m=75.0,
            release_date="2025-11", notes="#1 LMArena WebDev. Extended thinking. 49 pts Intelligence Index.",
            aliases=["claude-opus-4-5"],
        ),
        ModelSpec(
            id="claude-sonnet-4-20250514", name="Claude Sonnet 4", provider="anthropic", family="claude-4",
            version="sonnet-4", context_window=200000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MCP, _BATCH),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            release_date="2025-05", notes="77.2% SWE-bench Verified. Best coding value.",
            aliases=["claude-sonnet-4"],
        ),
        ModelSpec(
            id="claude-haiku-3-5-20241022", name="Claude Haiku 3.5", provider="anthropic", family="claude-3.5",
            version="haiku-3.5", context_window=200000, max_output=8192,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _BATCH),
            input_cost_per_1m=0.8, output_cost_per_1m=4.0,
            release_date="2024-10", notes="Fast, cost-efficient. Great for classification.",
            aliases=["claude-haiku-3-5"],
        ),
    ],
)

# =====================================================================
# 3. Google DeepMind (#3)
# =====================================================================
GOOGLE = ProviderSpec(
    key="google", name="Google DeepMind", tier=ProviderTier.HYPERSCALER, rank=3,
    region="US", api_base_url="https://generativelanguage.googleapis.com",
    api_key_env="GOOGLE_API_KEY", api_format="google",
    website="https://deepmind.google",
    description="Gemini 3 Pro (1501 Elo, 2M context). First to break 1500 LMArena barrier.",
    supports_streaming=True, supports_tool_use=True,
    supports_batch=True, supports_fine_tuning=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="gemini-3-pro", name="Gemini 3 Pro", provider="google", family="gemini-3",
            version="3-pro", context_window=2000000, max_output=65536,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _AUDIO_IN, _AUDIO_OUT, _VID_IN, _TOOL, _STREAM, _JSON, _LONG_CTX, _SEARCH, _MULTI_LANG),
            input_cost_per_1m=1.25, output_cost_per_1m=10.0,
            release_date="2025-11", notes="1501 LMArena Elo. 91.9% GPQA Diamond. Deep Think mode. 41% Humanity's Last Exam.",
            aliases=["gemini-3-pro-preview"],
        ),
        ModelSpec(
            id="gemini-3-flash", name="Gemini 3 Flash", provider="google", family="gemini-3",
            version="3-flash", context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _AUDIO_IN, _VID_IN, _TOOL, _STREAM, _JSON, _LONG_CTX, _SEARCH),
            input_cost_per_1m=0.15, output_cost_per_1m=0.6,
            release_date="2025-11", notes="Ultra-low latency. Multimodal native.",
        ),
        ModelSpec(
            id="gemini-2.5-pro", name="Gemini 2.5 Pro", provider="google", family="gemini-2.5",
            version="2.5-pro", context_window=1000000, max_output=65536,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _AUDIO_IN, _VID_IN, _TOOL, _STREAM, _JSON, _LONG_CTX),
            input_cost_per_1m=1.25, output_cost_per_1m=10.0,
            release_date="2025-03",
        ),
        ModelSpec(
            id="gemini-2.5-flash", name="Gemini 2.5 Flash", provider="google", family="gemini-2.5",
            version="2.5-flash", context_window=1000000, max_output=65536,
            capabilities=_cap(_TEXT, _CODE, _VISION, _AUDIO_IN, _VID_IN, _TOOL, _STREAM, _JSON, _LONG_CTX),
            input_cost_per_1m=0.15, output_cost_per_1m=0.6,
            release_date="2025-03",
        ),
    ],
)

# =====================================================================
# 4. Meta AI / Llama (#4)
# =====================================================================
META = ProviderSpec(
    key="meta", name="Meta AI", tier=ProviderTier.HYPERSCALER, rank=4,
    region="US", api_format="openai",
    website="https://ai.meta.com",
    description="Llama 4 Scout (10M context) / Maverick (400B MoE). Open weights.",
    models=[
        ModelSpec(
            id="llama-4-maverick", name="Llama 4 Maverick", provider="meta", family="llama-4",
            params_total="400B", architecture=Architecture.MOE,
            context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            license="llama-4", release_date="2025-04",
            notes="Enterprise workhorse. 400B MoE. Strong tool orchestration.",
        ),
        ModelSpec(
            id="llama-4-scout", name="Llama 4 Scout", provider="meta", family="llama-4",
            params_total="109B", architecture=Architecture.MOE,
            context_window=10000000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            license="llama-4", release_date="2025-04",
            notes="10M token context. Analyze entire legal docs, codebases in one pass.",
        ),
        ModelSpec(
            id="llama-3.3-70b", name="Llama 3.3 70B", provider="meta", family="llama-3.3",
            params_total="70B", context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            license="llama-3.1", release_date="2024-12",
        ),
    ],
)

# =====================================================================
# 5. DeepSeek (#5)
# =====================================================================
DEEPSEEK = ProviderSpec(
    key="deepseek", name="DeepSeek", tier=ProviderTier.FRONTIER_LAB, rank=5,
    region="China", api_base_url="https://api.deepseek.com",
    api_key_env="DEEPSEEK_API_KEY", api_format="openai",
    website="https://deepseek.com",
    description="V3.2 Speciale (685B MoE). Gold medal IOI 2025. Revolutionary pricing ($0.27/1M input).",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="deepseek-chat", name="DeepSeek V3.2", provider="deepseek", family="deepseek-v3",
            version="3.2", params_total="685B", params_active="37B",
            architecture=Architecture.MOE,
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            input_cost_per_1m=0.27, output_cost_per_1m=1.10,
            release_date="2025-12", notes="GPT-5 level at 1/30th cost. Thinking integrated into tool-use.",
            aliases=["deepseek-v3.2"],
        ),
        ModelSpec(
            id="deepseek-reasoner", name="DeepSeek R1", provider="deepseek", family="deepseek-r1",
            version="r1", params_total="685B", params_active="37B",
            architecture=Architecture.MOE,
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM),
            input_cost_per_1m=0.55, output_cost_per_1m=2.19,
            release_date="2025-01", license="mit",
            notes="Reasoning specialist. Gold medal IOI/AIME.",
        ),
        ModelSpec(
            id="deepseek-v3.2-speciale", name="DeepSeek V3.2 Speciale", provider="deepseek",
            family="deepseek-v3", version="3.2-speciale",
            params_total="685B", architecture=Architecture.MOE,
            context_window=128000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=0.55, output_cost_per_1m=2.19,
            release_date="2025-12", notes="Specialized for math/coding. IOI 2025 gold.",
        ),
    ],
)

# =====================================================================
# 6. Alibaba Cloud / Qwen (#6)
# =====================================================================
ALIBABA = ProviderSpec(
    key="alibaba", name="Alibaba Cloud (Qwen)", tier=ProviderTier.REGIONAL_GIANT, rank=6,
    region="China", api_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key_env="DASHSCOPE_API_KEY", api_format="openai",
    website="https://qwenlm.github.io",
    description="Qwen 3 series. 235B MoE with Thinking Mode. 119 languages. Apache 2.0.",
    supports_streaming=True, supports_tool_use=True,
    supports_fine_tuning=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="qwen3-235b-a22b", name="Qwen3-235B-A22B", provider="alibaba", family="qwen3",
            params_total="235B", params_active="22B", architecture=Architecture.MOE,
            context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX, _MULTI_LANG),
            license="apache-2.0", languages=119, release_date="2025-04",
            notes="Flagship. Thinking/non-thinking modes. 256K context, extendable to 1M.",
        ),
        ModelSpec(
            id="qwen3-max", name="Qwen3-Max (Jan 2026)", provider="alibaba", family="qwen3",
            context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _SEARCH, _LONG_CTX),
            release_date="2026-01",
            notes="Outperforms Claude 4 Opus non-thinking and DeepSeek V3.1. Integrated web search + code interpreter.",
            aliases=["qwen3-max-2026-01-23", "qwen3-max-thinking"],
        ),
        ModelSpec(
            id="qwen3-coder-480b", name="Qwen3-Coder-480B-A35B", provider="alibaba",
            family="qwen3-coder", params_total="480B", params_active="35B",
            architecture=Architecture.MOE, context_window=256000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            license="apache-2.0", release_date="2025-09",
            notes="SOTA open agentic coding. Comparable to Claude Sonnet on coding.",
        ),
        ModelSpec(
            id="qwen3-next-80b", name="Qwen3-Next-80B-A3B", provider="alibaba",
            family="qwen3-next", params_total="80B", params_active="3B",
            architecture=Architecture.MOE, context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            license="apache-2.0", release_date="2025-09",
            notes="Hybrid attention + multi-token prediction. Qwen3-32B quality at <10% cost.",
        ),
        ModelSpec(
            id="qwen3-32b", name="Qwen3-32B", provider="alibaba", family="qwen3",
            params_total="32B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            license="apache-2.0", release_date="2025-04",
        ),
        ModelSpec(
            id="qwen3-14b", name="Qwen3-14B", provider="alibaba", family="qwen3",
            params_total="14B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            license="apache-2.0", release_date="2025-04",
        ),
        ModelSpec(
            id="qwen3-8b", name="Qwen3-8B", provider="alibaba", family="qwen3",
            params_total="8B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG, _ON_DEVICE),
            license="apache-2.0", release_date="2025-04",
        ),
    ],
)

# =====================================================================
# 7. Mistral AI (#7)
# =====================================================================
MISTRAL = ProviderSpec(
    key="mistral", name="Mistral AI", tier=ProviderTier.FRONTIER_LAB, rank=7,
    region="France", api_base_url="https://api.mistral.ai/v1",
    api_key_env="MISTRAL_API_KEY", api_format="openai",
    website="https://mistral.ai",
    description="Mistral Large 3 (675B MoE, 41B active). Euro-Sovereign. Apache 2.0.",
    supports_streaming=True, supports_tool_use=True,
    supports_fine_tuning=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="mistral-large-3", name="Mistral Large 3", provider="mistral", family="mistral-3",
            params_total="675B", params_active="41B", architecture=Architecture.MOE,
            context_window=256000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX, _MULTI_LANG),
            license="apache-2.0", release_date="2025-12",
            notes="#2 OSS non-reasoning on LMArena. Trained on 3000 H200 GPUs.",
            aliases=["mistral-large-latest"],
        ),
        ModelSpec(
            id="magistral-medium", name="Magistral Medium", provider="mistral",
            family="magistral", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-06", notes="Reasoning model with chain-of-thought.",
        ),
        ModelSpec(
            id="devstral-small-2", name="Devstral Small 2", provider="mistral",
            family="devstral", params_total="24B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            license="apache-2.0", release_date="2025-12",
            notes="Beats Qwen3 Coder Flash 30B at coding.",
        ),
        ModelSpec(
            id="ministral-3b", name="Ministral 3B", provider="mistral", family="ministral-3",
            params_total="3B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _ON_DEVICE),
            license="apache-2.0", release_date="2025-12",
            notes="Edge deployment: drones, cars, robots, phones, laptops.",
        ),
    ],
)

# =====================================================================
# 8. Cerebras (#8)
# =====================================================================
CEREBRAS = ProviderSpec(
    key="cerebras", name="Cerebras", tier=ProviderTier.HARDWARE_INFERENCE, rank=8,
    region="US", api_base_url="https://api.cerebras.ai/v1",
    api_key_env="CEREBRAS_API_KEY", api_format="openai",
    website="https://cerebras.ai",
    description="World's fastest inference. CS-3 Wafer-Scale Engine. 2,700 tokens/sec on Llama 3 70B.",
    models=[
        ModelSpec(
            id="llama-3.3-70b", name="Llama 3.3 70B (Cerebras)", provider="cerebras",
            params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            speed_tokens_per_sec=2700, release_date="2025-01",
            notes="2,700 tokens/sec. Wafer-scale acceleration.",
        ),
    ],
)

# =====================================================================
# 9. Groq (#9)
# =====================================================================
GROQ = ProviderSpec(
    key="groq", name="Groq", tier=ProviderTier.HARDWARE_INFERENCE, rank=9,
    region="US", api_base_url="https://api.groq.com/openai/v1",
    api_key_env="GROQ_API_KEY", api_format="openai",
    website="https://groq.com",
    description="LPU Architecture. Ultra-low latency. 300+ tokens/sec deterministic.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="llama-3.3-70b-versatile", name="Llama 3.3 70B (Groq)", provider="groq",
            params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=0.59, output_cost_per_1m=0.79,
            speed_tokens_per_sec=300, release_date="2025-01",
        ),
        ModelSpec(
            id="deepseek-r1-distill-llama-70b", name="DeepSeek R1 Distill 70B (Groq)",
            provider="groq", params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM),
            input_cost_per_1m=0.75, output_cost_per_1m=0.99,
        ),
        ModelSpec(
            id="qwen-qwq-32b", name="QwQ 32B (Groq)", provider="groq",
            params_total="32B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM),
            input_cost_per_1m=0.29, output_cost_per_1m=0.39,
        ),
    ],
)

# =====================================================================
# 10. Tencent / Hunyuan (#10)
# =====================================================================
TENCENT = ProviderSpec(
    key="tencent", name="Tencent (Hunyuan)", tier=ProviderTier.REGIONAL_GIANT, rank=10,
    region="China", api_key_env="TENCENT_API_KEY",
    website="https://hunyuan.tencent.com",
    description="Hunyuan 2.0 (406B MoE, 32B active). Hunyuan-T1 hybrid Mamba. Image 3.0 (80B).",
    models=[
        ModelSpec(
            id="hunyuan-2.0", name="Hunyuan 2.0", provider="tencent", family="hunyuan",
            params_total="406B", params_active="32B", architecture=Architecture.MOE,
            context_window=256000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-12",
            notes="Tau2-Bench: 17.1→72.4. Massive agent/coding improvement.",
        ),
        ModelSpec(
            id="hunyuan-t1", name="Hunyuan-T1", provider="tencent", family="hunyuan",
            params_active="52B", architecture=Architecture.HYBRID_MAMBA,
            context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM),
            speed_tokens_per_sec=70, release_date="2025-03",
            notes="60-80 tok/s. Surpasses GPT-4.5 and DeepSeek R1 on some benchmarks.",
        ),
        ModelSpec(
            id="hunyuan-image-3.0", name="Hunyuan Image 3.0", provider="tencent",
            family="hunyuan-image", params_total="80B",
            capabilities=_cap(_IMG_GEN, _VISION),
            release_date="2025-09",
            notes="Largest open-source image gen model. #8 LM Arena (1152 score).",
        ),
    ],
)

# =====================================================================
# 11. Microsoft (#11)
# =====================================================================
MICROSOFT = ProviderSpec(
    key="microsoft", name="Microsoft", tier=ProviderTier.HYPERSCALER, rank=11,
    region="US", website="https://azure.microsoft.com/ai",
    description="Phi-4 (SLM leader), Orca 3. Copilot 25x growth. Azure OpenAI host.",
    models=[
        ModelSpec(
            id="phi-4", name="Phi-4", provider="microsoft", family="phi",
            params_total="14B", context_window=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM, _JSON, _ON_DEVICE),
            license="mit", release_date="2024-12",
            notes="Small Language Model leader. Strong reasoning for size.",
        ),
        ModelSpec(
            id="phi-4-mini", name="Phi-4-mini", provider="microsoft", family="phi",
            params_total="3.8B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON, _ON_DEVICE),
            license="mit", release_date="2025-02",
        ),
    ],
)

# =====================================================================
# 12. Cohere (#12)
# =====================================================================
COHERE = ProviderSpec(
    key="cohere", name="Cohere", tier=ProviderTier.FRONTIER_LAB, rank=12,
    region="Canada", api_base_url="https://api.cohere.com/v2",
    api_key_env="COHERE_API_KEY", api_format="openai",
    website="https://cohere.com",
    description="Command A (successor to R+). RAG specialist. Command A Reasoning + Vision.",
    supports_streaming=True, supports_tool_use=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="command-a", name="Command A", provider="cohere", family="command-a",
            params_total="111B", context_window=256000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _RAG, _LONG_CTX, _MULTI_LANG),
            input_cost_per_1m=2.5, output_cost_per_1m=10.0,
            release_date="2025-03", notes="150% throughput of R+ on 2 GPUs. RAG leader.",
            aliases=["command-a-03-2025"],
        ),
        ModelSpec(
            id="command-a-reasoning", name="Command A Reasoning", provider="cohere",
            family="command-a", params_total="111B", context_window=256000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _RAG),
            release_date="2025-06", notes="Hybrid reasoning for complex agentic tasks.",
        ),
        ModelSpec(
            id="command-a-vision", name="Command A Vision", provider="cohere",
            family="command-a", context_window=256000,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON, _RAG),
            release_date="2025-09", notes="First Cohere model with visual understanding.",
        ),
        ModelSpec(
            id="embed-v4", name="Embed v4", provider="cohere",
            capabilities=_cap(_EMBED, _RAG, _MULTI_LANG),
            notes="State-of-the-art embeddings for retrieval.",
        ),
    ],
)

# =====================================================================
# 13. xAI / Grok (#13)
# =====================================================================
XAI = ProviderSpec(
    key="xai", name="xAI", tier=ProviderTier.FRONTIER_LAB, rank=13,
    region="US", api_base_url="https://api.x.ai/v1",
    api_key_env="XAI_API_KEY", api_format="openai",
    website="https://x.ai",
    description="Grok 4.1 (reasoning native, 50% Humanity's Last Exam). Real-time X data.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="grok-4-0709", name="Grok 4", provider="xai", family="grok-4",
            context_window=130000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _SEARCH),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            release_date="2025-07",
            notes="First model 50% on Humanity's Last Exam. Always-reasoning.",
            aliases=["grok-4"],
        ),
        ModelSpec(
            id="grok-4-1-fast-reasoning", name="Grok 4.1 Fast Reasoning", provider="xai", family="grok-4",
            context_window=130000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _SEARCH),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            release_date="2025-10",
            notes="65% hallucination reduction. Reasoning-enabled fast variant.",
            aliases=["grok-4.1-fast"],
        ),
        ModelSpec(
            id="grok-4-1-fast-non-reasoning", name="Grok 4.1 Fast Non-Reasoning", provider="xai",
            family="grok-4", context_window=130000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _SEARCH),
            input_cost_per_1m=2.0, output_cost_per_1m=10.0,
            release_date="2025-10",
            notes="Fast variant without extended reasoning. Lower cost.",
        ),
        ModelSpec(
            id="grok-4-fast-reasoning", name="Grok 4 Fast Reasoning", provider="xai", family="grok-4",
            context_window=130000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            release_date="2025-07", notes="Grok 4 fast with reasoning enabled.",
        ),
        ModelSpec(
            id="grok-4-fast-non-reasoning", name="Grok 4 Fast Non-Reasoning", provider="xai",
            family="grok-4", context_window=130000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=2.0, output_cost_per_1m=10.0,
            release_date="2025-07", notes="Grok 4 fast without reasoning. Lower cost, higher speed.",
        ),
        ModelSpec(
            id="grok-3", name="Grok 3", provider="xai", family="grok-3",
            context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _SEARCH),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            release_date="2025-02", notes="200K GPU training. Strong AIME/GPQA.",
        ),
        ModelSpec(
            id="grok-3-mini", name="Grok 3 Mini", provider="xai", family="grok-3",
            context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=0.3, output_cost_per_1m=0.5,
            release_date="2025-02", notes="Lightweight Grok 3 variant.",
        ),
        ModelSpec(
            id="grok-code-fast-1", name="Grok Code Fast 1", provider="xai", family="grok-code",
            context_window=130000, max_output=65536,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            input_cost_per_1m=2.0, output_cost_per_1m=10.0,
            release_date="2025-10", notes="Specialized for fast coding tasks.",
        ),
        ModelSpec(
            id="grok-2-vision-1212", name="Grok 2 Vision", provider="xai", family="grok-2",
            context_window=32768,
            capabilities=_cap(_TEXT, _VISION, _STREAM, _JSON),
            input_cost_per_1m=2.0, output_cost_per_1m=10.0,
            release_date="2024-12", notes="Grok 2 with vision capabilities.",
        ),
        ModelSpec(
            id="grok-2-image-1212", name="Grok 2 Image", provider="xai", family="grok-2",
            context_window=32768,
            capabilities=_cap(_IMG_GEN, _TEXT),
            input_cost_per_1m=2.0, output_cost_per_1m=10.0,
            release_date="2024-12", notes="Grok 2 image generation model.",
        ),
        ModelSpec(
            id="grok-imagine-image", name="Grok Imagine Image", provider="xai", family="grok-imagine",
            capabilities=_cap(_IMG_GEN, _TEXT, _VISION),
            release_date="2025-10", notes="Next-gen image generation from xAI.",
        ),
        ModelSpec(
            id="grok-imagine-video", name="Grok Imagine Video", provider="xai", family="grok-imagine",
            capabilities=_cap(_VID_GEN, _TEXT),
            release_date="2025-10", notes="Video generation model from xAI.",
        ),
    ],
)

# =====================================================================
# 14. NVIDIA (#14)
# =====================================================================
NVIDIA = ProviderSpec(
    key="nvidia", name="NVIDIA", tier=ProviderTier.INFRASTRUCTURE, rank=14,
    region="US", api_base_url="https://integrate.api.nvidia.com/v1",
    api_key_env="NVIDIA_API_KEY", api_format="openai",
    website="https://build.nvidia.com",
    description="Nemotron-4 340B, NVLM. NIM microservices. Synthetic data generation.",
    models=[
        ModelSpec(
            id="nemotron-4-340b", name="Nemotron-4 340B", provider="nvidia",
            params_total="340B", capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON),
            release_date="2024-06", notes="Optimized for synthetic data generation.",
        ),
    ],
)

# =====================================================================
# 15. G42 / Inception (#15)
# =====================================================================
G42 = ProviderSpec(
    key="g42", name="G42 / Inception", tier=ProviderTier.REGIONAL_GIANT, rank=15,
    region="UAE", website="https://g42.ai",
    description="Jais 2 (70B) Arabic-first. K2 Think V2 with Cerebras. Arabic leader.",
    models=[
        ModelSpec(
            id="jais-2-70b", name="Jais 2 70B", provider="g42", family="jais",
            params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _MULTI_LANG),
            release_date="2025-06", notes="Leading Arabic-first model.",
        ),
        ModelSpec(
            id="k2-think-v2", name="K2 Think V2", provider="g42", family="k2",
            params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM),
            release_date="2025-09", notes="70B reasoning system launched with Cerebras.",
        ),
    ],
)

# =====================================================================
# 16. TII / Falcon (#16)
# =====================================================================
TII = ProviderSpec(
    key="tii", name="TII (Falcon)", tier=ProviderTier.REGIONAL_GIANT, rank=16,
    region="UAE", website="https://falconllm.tii.ae",
    description="Falcon 3 (1B-10B). #1 Hugging Face leaderboard at release. Multimodal + video.",
    models=[
        ModelSpec(
            id="falcon-3-10b", name="Falcon 3 10B", provider="tii", family="falcon-3",
            params_total="10B", context_window=32768,
            capabilities=_cap(_TEXT, _CODE, _VISION, _VID_IN, _AUDIO_IN, _STREAM, _MULTI_LANG),
            license="apache-2.0", release_date="2024-12",
            notes="SOTA <13B. Upscaled from 7B with 2T additional tokens. Video + audio support.",
        ),
        ModelSpec(
            id="falcon-3-7b", name="Falcon 3 7B", provider="tii", family="falcon-3",
            params_total="7B", context_window=32768,
            capabilities=_cap(_TEXT, _CODE, _VISION, _STREAM),
            license="apache-2.0", release_date="2024-12",
            notes="Trained on 14T tokens. #1 HF leaderboard at release.",
        ),
        ModelSpec(
            id="falcon-mamba-7b", name="Falcon Mamba 7B", provider="tii", family="falcon-mamba",
            params_total="7B", architecture=Architecture.SSM,
            context_window=32768,
            capabilities=_cap(_TEXT, _CODE, _STREAM),
            license="apache-2.0", release_date="2024-12",
            notes="First open-source State Space Language Model (SSLM).",
        ),
    ],
)

# =====================================================================
# 17. SambaNova (#17)
# =====================================================================
SAMBANOVA = ProviderSpec(
    key="sambanova", name="SambaNova", tier=ProviderTier.HARDWARE_INFERENCE, rank=17,
    region="US", api_base_url="https://api.sambanova.ai/v1",
    api_key_env="SAMBANOVA_API_KEY", api_format="openai",
    website="https://sambanova.ai",
    description="DataScale SN40L with RDU. 1,000+ tokens/sec on Llama 3 540B.",
    models=[
        ModelSpec(
            id="llama-4-maverick", name="Llama 4 Maverick (SambaNova)", provider="sambanova",
            context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            speed_tokens_per_sec=1000, notes="RDU-accelerated. 1000+ tok/s.",
        ),
    ],
)

# =====================================================================
# 18. AWS Bedrock (#18)
# =====================================================================
AWS = ProviderSpec(
    key="aws", name="AWS (Bedrock)", tier=ProviderTier.HYPERSCALER, rank=18,
    region="US", api_format="custom",
    api_key_env="AWS_ACCESS_KEY_ID",
    website="https://aws.amazon.com/bedrock",
    description="Cloud aggregator hosting Claude, Llama, Titan, Cohere, Mistral.",
    models=[
        ModelSpec(
            id="amazon.titan-text-v2", name="Amazon Titan Text V2", provider="aws",
            capabilities=_cap(_TEXT, _STREAM, _JSON, _EMBED),
            release_date="2025-01",
        ),
        ModelSpec(
            id="amazon.titan-image-v2", name="Amazon Titan Image V2", provider="aws",
            capabilities=_cap(_IMG_GEN),
        ),
    ],
)

# =====================================================================
# 19. Moonshot AI / Kimi (#19)
# =====================================================================
MOONSHOT = ProviderSpec(
    key="moonshot", name="Moonshot AI", tier=ProviderTier.FRONTIER_LAB, rank=19,
    region="China", api_base_url="https://api.moonshot.ai/v1",
    api_key_env="MOONSHOT_API_KEY", api_format="openai",
    website="https://moonshot.ai",
    description="Kimi K2.5 series. Strong reasoning rivalling GPT-4o. Vision + thinking modes.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="kimi-k2.5", name="Kimi K2.5", provider="moonshot", family="kimi-k2",
            context_window=262144, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-06", notes="Flagship. 262K context. Rivals GPT-4o on reasoning.",
            aliases=["kimi-latest"],
        ),
        ModelSpec(
            id="kimi-k2-thinking", name="Kimi K2 Thinking", provider="moonshot", family="kimi-k2",
            context_window=131072, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-06", notes="Extended thinking mode for complex reasoning.",
        ),
        ModelSpec(
            id="kimi-k2-thinking-turbo", name="Kimi K2 Thinking Turbo", provider="moonshot",
            family="kimi-k2", context_window=131072, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-06", notes="Fast thinking variant. Optimized latency.",
        ),
        ModelSpec(
            id="kimi-k2-turbo-preview", name="Kimi K2 Turbo Preview", provider="moonshot",
            family="kimi-k2", context_window=131072, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-06", notes="Turbo speed variant for utility tasks.",
        ),
        ModelSpec(
            id="kimi-k2-0711-preview", name="Kimi K2 0711 Preview", provider="moonshot",
            family="kimi-k2", context_window=131072,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-07", notes="July 2025 preview release.",
        ),
        ModelSpec(
            id="kimi-k2-0905-preview", name="Kimi K2 0905 Preview", provider="moonshot",
            family="kimi-k2", context_window=131072,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            release_date="2025-09", notes="September 2025 preview release.",
        ),
        ModelSpec(
            id="moonshot-v1-auto", name="Moonshot V1 Auto", provider="moonshot",
            family="moonshot-v1", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="Auto context-length selection (8k/32k/128k).",
        ),
        ModelSpec(
            id="moonshot-v1-128k", name="Moonshot V1 128K", provider="moonshot",
            family="moonshot-v1", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _LONG_CTX),
            notes="128K context window variant.",
        ),
        ModelSpec(
            id="moonshot-v1-32k", name="Moonshot V1 32K", provider="moonshot",
            family="moonshot-v1", context_window=32000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="32K context window variant.",
        ),
        ModelSpec(
            id="moonshot-v1-8k", name="Moonshot V1 8K", provider="moonshot",
            family="moonshot-v1", context_window=8000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="8K context window variant. Fastest.",
        ),
        ModelSpec(
            id="moonshot-v1-128k-vision-preview", name="Moonshot V1 128K Vision", provider="moonshot",
            family="moonshot-v1", context_window=128000,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            notes="128K vision-enabled preview.",
        ),
        ModelSpec(
            id="moonshot-v1-32k-vision-preview", name="Moonshot V1 32K Vision", provider="moonshot",
            family="moonshot-v1", context_window=32000,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON),
            notes="32K vision-enabled preview.",
        ),
        ModelSpec(
            id="moonshot-v1-8k-vision-preview", name="Moonshot V1 8K Vision", provider="moonshot",
            family="moonshot-v1", context_window=8000,
            capabilities=_cap(_TEXT, _VISION, _STREAM, _JSON),
            notes="8K vision-enabled preview. Fastest vision model.",
        ),
    ],
)

# =====================================================================
# 19.4 Qwen3-VL Vision-Language (#19.4)
# =====================================================================
QWEN3VL = ProviderSpec(
    key="qwen3vl", name="Qwen3-VL (Alibaba)", tier=ProviderTier.FRONTIER_LAB, rank=19,
    region="China", api_base_url="http://localhost:11434",
    api_key_env="DASHSCOPE_API_KEY", api_format="openai",
    website="https://github.com/QwenLM/Qwen3-VL",
    description="Qwen3-VL - State-of-the-art vision-language model. 77.6% OpenCompass (beats GPT-4o). Native high-res, UI code generation.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="qwen3-vl:8b", name="Qwen3-VL 8B (Ollama)", provider="qwen3vl", family="qwen3-vl",
            context_window=256000, max_output=8192,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-10",
            notes="Best local vision model. 6GB VRAM. Screenshot→HTML/CSS, UI replication.",
            aliases=["qwen3-vl-8b", "qwen3-vl"],
        ),
        ModelSpec(
            id="qwen3-vl:4b", name="Qwen3-VL 4B (Ollama)", provider="qwen3vl", family="qwen3-vl",
            context_window=128000, max_output=8192,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON),
            release_date="2025-10",
            notes="Edge deployment. 3GB VRAM. Fast inference.",
            aliases=["qwen3-vl-4b"],
        ),
        ModelSpec(
            id="qwen3-vl-32b-instruct", name="Qwen3-VL 32B", provider="qwen3vl", family="qwen3-vl",
            context_window=256000, max_output=8192,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-10",
            notes="Balanced performance. ~70GB VRAM. Cloud or high-end local.",
        ),
        ModelSpec(
            id="qwen3-vl-235b-a22b-instruct", name="Qwen3-VL 235B MoE", provider="qwen3vl", family="qwen3-vl",
            context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-10",
            notes="Best quality. 48B active params. ~100GB VRAM. Beats GPT-4o on vision.",
        ),
    ],
)

# =====================================================================
# 19.5 MiniMax AI (#19.5) - INSERTED AFTER MOONSHOT
# =====================================================================
MINIMAX = ProviderSpec(
    key="minimax", name="MiniMax AI", tier=ProviderTier.FRONTIER_LAB, rank=19,
    region="China", api_base_url="https://api.minimax.chat/v1",
    api_key_env="MINIMAX_API_KEY", api_format="openai",
    website="https://platform.minimax.io",
    description="MiniMax-M2.1 - Agentic coding specialist. 74% SWE-bench, 88.6% VIBE. Superior multilingual + full-stack dev.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="MiniMax-M2.1", name="MiniMax-M2.1", provider="minimax", family="minimax-m2",
            context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX, _MULTI_LANG),
            input_cost_per_1m=2.0, output_cost_per_1m=8.0,  # Estimated, verify with MiniMax
            release_date="2025-02", 
            notes="74% SWE-bench (near-Claude). 88.6% VIBE (full-stack leader). 72.5% multilingual coding. Best for agentic coding.",
            aliases=["minimax-m2.1", "minimax-latest"],
        ),
        ModelSpec(
            id="MiniMax-Text-01", name="MiniMax-Text-01", provider="minimax", family="minimax-text",
            context_window=1000000, max_output=32768,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _LONG_CTX),
            release_date="2025-02",
            notes="Text-only variant for simpler coding tasks.",
        ),
    ],
)

# =====================================================================
# 20. Zhipu AI / GLM (#20)
# =====================================================================
ZHIPU = ProviderSpec(
    key="zhipu", name="Zhipu AI", tier=ProviderTier.FRONTIER_LAB, rank=20,
    region="China", api_base_url="https://open.bigmodel.cn/api/paas/v4",
    api_key_env="ZHIPU_API_KEY", api_format="openai",
    website="https://zhipuai.cn",
    description="GLM-4 Series. GLM-4.7 Thinking leads open-source rankings (coding 89%, reasoning 95%).",
    models=[
        ModelSpec(
            id="glm-4.7-thinking", name="GLM-4.7 Thinking", provider="zhipu", family="glm-4",
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            release_date="2025-11",
            notes="#1 open-source. Coding 89%, reasoning 95%. Free to download.",
        ),
        ModelSpec(
            id="glm-4", name="GLM-4", provider="zhipu", family="glm-4",
            context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            release_date="2024-06", notes="Top-tier C-Eval performance.",
        ),
    ],
)

# =====================================================================
# 20b. Z.ai (International Zhipu / GLM)
# =====================================================================
ZAI = ProviderSpec(
    key="zai", name="Z.ai", tier=ProviderTier.FRONTIER_LAB, rank=20,
    region="Global", api_base_url="https://api.z.ai/api/paas/v4",
    api_key_env="ZAI_API_KEY", api_format="openai",
    website="https://z.ai",
    description="Z.ai (international GLM). GLM-4.5/4.6/4.7 models. Coding 89%, reasoning 95%.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        ModelSpec(
            id="glm-4.7", name="GLM-4.7", provider="zai", family="glm-4",
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            release_date="2025-11",
            notes="#1 open-source. Coding 89%, reasoning 95%. Free to download.",
        ),
        ModelSpec(
            id="glm-4.6", name="GLM-4.6", provider="zai", family="glm-4",
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            release_date="2025-09",
            notes="Strong multilingual reasoning model.",
        ),
        ModelSpec(
            id="glm-4.5", name="GLM-4.5", provider="zai", family="glm-4",
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            release_date="2025-06",
            notes="General-purpose GLM with vision support.",
        ),
        ModelSpec(
            id="glm-4.5-air", name="GLM-4.5 Air", provider="zai", family="glm-4",
            context_window=128000, max_output=16384,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            release_date="2025-06",
            notes="Lightweight GLM-4.5 variant. Fast and cost-efficient.",
        ),
    ],
)

# =====================================================================
# 21. Perplexity AI (#21)
# =====================================================================
PERPLEXITY = ProviderSpec(
    key="perplexity", name="Perplexity AI", tier=ProviderTier.FRONTIER_LAB, rank=21,
    region="US", api_base_url="https://api.perplexity.ai",
    api_key_env="PERPLEXITY_API_KEY", api_format="openai",
    website="https://perplexity.ai",
    description="Sonar models optimized for search-augmented generation.",
    supports_streaming=True,
    models=[
        ModelSpec(
            id="sonar-pro", name="Sonar Pro", provider="perplexity", family="sonar",
            context_window=200000,
            capabilities=_cap(_TEXT, _SEARCH, _STREAM, _JSON, _RAG),
            input_cost_per_1m=3.0, output_cost_per_1m=15.0,
            notes="Search-optimized. Citations included.",
        ),
        ModelSpec(
            id="sonar", name="Sonar", provider="perplexity", family="sonar",
            context_window=128000,
            capabilities=_cap(_TEXT, _SEARCH, _STREAM, _JSON, _RAG),
            input_cost_per_1m=1.0, output_cost_per_1m=5.0,
        ),
    ],
)

# =====================================================================
# 22. 01.AI (#22)
# =====================================================================
ZERO_ONE = ProviderSpec(
    key="01ai", name="01.AI", tier=ProviderTier.FRONTIER_LAB, rank=22,
    region="China", website="https://01.ai",
    description="Yi-Lightning series. Bilingual Chinese/English specialist.",
    models=[
        ModelSpec(
            id="yi-lightning", name="Yi-Lightning", provider="01ai", family="yi",
            context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON, _MULTI_LANG),
            release_date="2024-10",
        ),
    ],
)

# =====================================================================
# 23. Hugging Face (#23)
# =====================================================================
HUGGINGFACE = ProviderSpec(
    key="huggingface", name="Hugging Face", tier=ProviderTier.INFRASTRUCTURE, rank=23,
    region="US", api_base_url="https://api-inference.huggingface.co",
    api_key_env="HUGGINGFACE_API_KEY", api_format="openai",
    website="https://huggingface.co",
    description="Community hub. Inference Endpoints. H4/Zephyr. Model hosting for all.",
    supports_embeddings=True,
    models=[
        ModelSpec(
            id="zephyr-7b", name="Zephyr 7B", provider="huggingface",
            params_total="7B", capabilities=_cap(_TEXT, _CODE, _STREAM),
            license="apache-2.0",
        ),
    ],
)

# =====================================================================
# 24. Together AI (#24)
# =====================================================================
TOGETHER = ProviderSpec(
    key="together", name="Together AI", tier=ProviderTier.INFRASTRUCTURE, rank=24,
    region="US", api_base_url="https://api.together.xyz/v1",
    api_key_env="TOGETHER_API_KEY", api_format="openai",
    website="https://together.ai",
    description="Infrastructure provider. RedPajama, fast Llama/Qwen hosting.",
    supports_streaming=True, supports_tool_use=True, supports_embeddings=True,
    models=[
        ModelSpec(
            id="meta-llama/Llama-4-Maverick-17B-128E-Instruct-FP8",
            name="Llama 4 Maverick (Together)", provider="together",
            context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
        ),
        ModelSpec(
            id="Qwen/Qwen3-235B-A22B", name="Qwen3-235B (Together)", provider="together",
            context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
        ),
    ],
)

# =====================================================================
# 25. Databricks (#25)
# =====================================================================
DATABRICKS = ProviderSpec(
    key="databricks", name="Databricks", tier=ProviderTier.INFRASTRUCTURE, rank=25,
    region="US", website="https://databricks.com",
    description="DBRX (MoE for coding). Enterprise data platform.",
    models=[
        ModelSpec(
            id="dbrx-instruct", name="DBRX Instruct", provider="databricks",
            params_total="132B", params_active="36B", architecture=Architecture.MOE,
            context_window=32768,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON),
            license="dbrx", release_date="2024-03",
        ),
    ],
)

# =====================================================================
# 26. Venice.ai (#26)
# =====================================================================
VENICE = ProviderSpec(
    key="venice", name="Venice.ai", tier=ProviderTier.PRIVACY, rank=26,
    region="US", api_base_url="https://api.venice.ai/api/v1",
    api_key_env="VENICE_API_KEY", api_format="openai",
    website="https://venice.ai",
    description="Uncensored/private cloud. 27 models from top providers. No logging. Privacy-first.",
    supports_streaming=True, supports_tool_use=True,
    models=[
        # === Anthropic proxied ===
        ModelSpec(
            id="claude-opus-45", name="Claude Opus 4.5 (Venice)", provider="venice",
            family="claude-4.5", context_window=200000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            notes="Anthropic Claude Opus 4.5 via Venice privacy layer.",
        ),
        ModelSpec(
            id="claude-sonnet-45", name="Claude Sonnet 4.5 (Venice)", provider="venice",
            family="claude-4.5", context_window=200000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            notes="Anthropic Claude Sonnet 4.5 via Venice.",
        ),
        # === OpenAI proxied ===
        ModelSpec(
            id="openai-gpt-52", name="GPT-5.2 (Venice)", provider="venice",
            family="gpt-5", context_window=256000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON),
            notes="OpenAI GPT-5.2 via Venice privacy layer.",
        ),
        ModelSpec(
            id="openai-gpt-52-codex", name="GPT-5.2 Codex (Venice)", provider="venice",
            family="gpt-5", context_window=256000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="OpenAI GPT-5.2 Codex via Venice.",
        ),
        ModelSpec(
            id="openai-gpt-oss-120b", name="GPT-OSS 120B (Venice)", provider="venice",
            family="gpt-oss", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="OpenAI open-source 120B model via Venice.",
        ),
        # === Google proxied ===
        ModelSpec(
            id="gemini-3-pro-preview", name="Gemini 3 Pro (Venice)", provider="venice",
            family="gemini-3", context_window=1000000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            notes="Google Gemini 3 Pro via Venice.",
        ),
        ModelSpec(
            id="gemini-3-flash-preview", name="Gemini 3 Flash (Venice)", provider="venice",
            family="gemini-3", context_window=1000000,
            capabilities=_cap(_TEXT, _CODE, _VISION, _TOOL, _STREAM, _JSON, _LONG_CTX),
            notes="Google Gemini 3 Flash via Venice.",
        ),
        ModelSpec(
            id="google-gemma-3-27b-it", name="Gemma 3 27B (Venice)", provider="venice",
            family="gemma-3", params_total="27B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _VISION, _STREAM, _JSON),
            notes="Google Gemma 3 27B instruction-tuned via Venice.",
        ),
        # === xAI proxied ===
        ModelSpec(
            id="grok-41-fast", name="Grok 4.1 Fast (Venice)", provider="venice",
            family="grok-4", context_window=130000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            notes="xAI Grok 4.1 Fast via Venice.",
        ),
        ModelSpec(
            id="grok-code-fast-1", name="Grok Code Fast 1 (Venice)", provider="venice",
            family="grok-code", context_window=130000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="xAI Grok Code Fast via Venice.",
        ),
        # === DeepSeek proxied ===
        ModelSpec(
            id="deepseek-v3.2", name="DeepSeek V3.2 (Venice)", provider="venice",
            family="deepseek-v3", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            notes="DeepSeek V3.2 via Venice privacy layer.",
        ),
        # === Moonshot/Kimi proxied ===
        ModelSpec(
            id="kimi-k2-5", name="Kimi K2.5 (Venice)", provider="venice",
            family="kimi-k2", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            notes="Moonshot Kimi K2.5 via Venice.",
        ),
        ModelSpec(
            id="kimi-k2-thinking", name="Kimi K2 Thinking (Venice)", provider="venice",
            family="kimi-k2", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM, _JSON),
            notes="Moonshot Kimi K2 Thinking via Venice.",
        ),
        # === Qwen proxied ===
        ModelSpec(
            id="qwen3-235b-a22b-instruct-2507", name="Qwen3-235B Instruct (Venice)", provider="venice",
            family="qwen3", params_total="235B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG),
            notes="Alibaba Qwen3-235B instruction-tuned via Venice.",
        ),
        ModelSpec(
            id="qwen3-235b-a22b-thinking-2507", name="Qwen3-235B Thinking (Venice)", provider="venice",
            family="qwen3", params_total="235B", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM, _JSON, _MULTI_LANG),
            notes="Alibaba Qwen3-235B with thinking mode via Venice.",
        ),
        ModelSpec(
            id="qwen3-coder-480b-a35b-instruct", name="Qwen3 Coder 480B (Venice)", provider="venice",
            family="qwen3-coder", params_total="480B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="Alibaba Qwen3-Coder-480B via Venice. Top-tier open coding model.",
        ),
        ModelSpec(
            id="qwen3-next-80b", name="Qwen3-Next 80B (Venice)", provider="venice",
            family="qwen3-next", params_total="80B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="Alibaba Qwen3-Next-80B via Venice.",
        ),
        ModelSpec(
            id="qwen3-vl-235b-a22b", name="Qwen3 VL 235B (Venice)", provider="venice",
            family="qwen3-vl", params_total="235B", context_window=128000,
            capabilities=_cap(_TEXT, _VISION, _TOOL, _STREAM, _JSON),
            notes="Alibaba Qwen3-VL vision-language model via Venice.",
        ),
        ModelSpec(
            id="qwen3-4b", name="Qwen3 4B (Venice)", provider="venice",
            family="qwen3", params_total="4B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON, _ON_DEVICE),
            notes="Lightweight Qwen3 via Venice.",
        ),
        # === Mistral proxied ===
        ModelSpec(
            id="mistral-31-24b", name="Mistral 3.1 24B (Venice)", provider="venice",
            family="mistral-3", params_total="24B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="Mistral AI 24B model via Venice.",
        ),
        # === MiniMax proxied ===
        ModelSpec(
            id="minimax-m21", name="MiniMax M21 (Venice)", provider="venice",
            family="minimax", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            notes="MiniMax M21 via Venice privacy layer.",
        ),
        # === Meta Llama proxied ===
        ModelSpec(
            id="hermes-3-llama-3.1-405b", name="Hermes 3 Llama 3.1 405B (Venice)", provider="venice",
            family="llama-3.1", params_total="405B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="NousResearch Hermes 3 fine-tune of Llama 3.1 405B via Venice.",
        ),
        ModelSpec(
            id="llama-3.3-70b", name="Llama 3.3 70B (Venice)", provider="venice",
            family="llama-3.3", params_total="70B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON),
            notes="Meta Llama 3.3 70B uncensored via Venice.",
        ),
        ModelSpec(
            id="llama-3.2-3b", name="Llama 3.2 3B (Venice)", provider="venice",
            family="llama-3.2", params_total="3B", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON, _ON_DEVICE),
            notes="Lightweight Meta Llama 3.2 via Venice.",
        ),
        # === Z.ai proxied ===
        ModelSpec(
            id="zai-org-glm-4.7", name="GLM-4.7 (Venice)", provider="venice",
            family="glm-4", context_window=128000,
            capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON),
            notes="Zhipu/Z.ai GLM-4.7 via Venice.",
        ),
        ModelSpec(
            id="zai-org-glm-4.7-flash", name="GLM-4.7 Flash (Venice)", provider="venice",
            family="glm-4", context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            notes="Zhipu/Z.ai GLM-4.7 Flash (fast) via Venice.",
        ),
        # === Venice Native ===
        ModelSpec(
            id="venice-uncensored", name="Venice Uncensored", provider="venice",
            context_window=128000,
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON),
            notes="Venice's own uncensored model. No content filtering, no logging.",
        ),
    ],
)

# =====================================================================
# 27. Voyage AI (#27)
# =====================================================================
VOYAGE = ProviderSpec(
    key="voyage", name="Voyage AI", tier=ProviderTier.INFRASTRUCTURE, rank=27,
    region="US", api_base_url="https://api.voyageai.com/v1",
    api_key_env="VOYAGE_API_KEY",
    website="https://voyageai.com",
    description="State-of-the-art retrieval/embedding models.",
    supports_embeddings=True,
    models=[
        ModelSpec(
            id="voyage-3-large", name="Voyage 3 Large", provider="voyage",
            capabilities=_cap(_EMBED, _RAG),
            notes="SOTA retrieval embeddings.",
        ),
    ],
)

# =====================================================================
# 28. AI Singapore (#28)
# =====================================================================
AI_SINGAPORE = ProviderSpec(
    key="ai_singapore", name="AI Singapore", tier=ProviderTier.REGIONAL_LAB, rank=28,
    region="Singapore", website="https://aisingapore.org",
    description="SEA-LION / MERaLiON v2. SE Asia language champion.",
    models=[
        ModelSpec(
            id="meralion-v2", name="MERaLiON v2", provider="ai_singapore",
            capabilities=_cap(_TEXT, _VISION, _AUDIO_IN, _STREAM, _MULTI_LANG),
            release_date="2025-06",
            notes="Multimodal champion for Southeast Asian languages.",
        ),
    ],
)

# =====================================================================
# 29. Upstage (#29)
# =====================================================================
UPSTAGE = ProviderSpec(
    key="upstage", name="Upstage", tier=ProviderTier.REGIONAL_LAB, rank=29,
    region="Korea", api_base_url="https://api.upstage.ai/v1",
    api_key_env="UPSTAGE_API_KEY", api_format="openai",
    website="https://upstage.ai",
    description="Solar Pro. Small Language Model specialist.",
    models=[
        ModelSpec(
            id="solar-pro", name="Solar Pro", provider="upstage", family="solar",
            capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON),
            notes="Enterprise SLM. Document processing specialist.",
        ),
    ],
)

# =====================================================================
# 30. Ollama (#30 - Local Platform)
# =====================================================================
OLLAMA = ProviderSpec(
    key="ollama", name="Ollama", tier=ProviderTier.LOCAL_PLATFORM, rank=30,
    region="Global", api_base_url="http://localhost:11434",
    api_format="openai",
    website="https://ollama.com",
    description="Universal local runtime for Llama 4, Qwen 3, Gemma, Mistral, DeepSeek on Mac/Linux/Windows.",
    supports_streaming=True, supports_tool_use=True,
    supports_fine_tuning=True, supports_embeddings=True,
    models=[
        # These are dynamically discovered — these are common defaults
        ModelSpec(id="llama3.2", name="Llama 3.2", provider="ollama", capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _ON_DEVICE)),
        ModelSpec(id="llama4:maverick", name="Llama 4 Maverick (local)", provider="ollama", capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _STREAM)),
        ModelSpec(id="qwen3:32b", name="Qwen3 32B (local)", provider="ollama", capabilities=_cap(_TEXT, _REASON, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG)),
        ModelSpec(id="qwen3:8b", name="Qwen3 8B (local)", provider="ollama", capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON, _MULTI_LANG, _ON_DEVICE)),
        ModelSpec(id="deepseek-r1:70b", name="DeepSeek R1 70B (local)", provider="ollama", capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM)),
        ModelSpec(id="mistral-large", name="Mistral Large 3 (local)", provider="ollama", capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON)),
        ModelSpec(id="gemma3:27b", name="Gemma 3 27B (local)", provider="ollama", capabilities=_cap(_TEXT, _CODE, _VISION, _STREAM, _JSON)),
        ModelSpec(id="phi4", name="Phi-4 (local)", provider="ollama", capabilities=_cap(_TEXT, _CODE, _STREAM, _JSON, _ON_DEVICE)),
        ModelSpec(id="nomic-embed-text", name="Nomic Embed (local)", provider="ollama", capabilities=_cap(_EMBED)),
        ModelSpec(id="glm4", name="GLM-4 (local)", provider="ollama", capabilities=_cap(_TEXT, _REASON, _CODE, _STREAM)),
    ],
)

# =====================================================================
# Enterprise & Legacy (not ranked in top 30 but included for completeness)
# =====================================================================
IBM = ProviderSpec(
    key="ibm", name="IBM", tier=ProviderTier.ENTERPRISE_LEGACY,
    region="US", website="https://ibm.com/granite",
    api_key_env="WATSONX_API_KEY",
    description="Granite 4.0 (Hybrid Mamba-2). ISO 42001. 95% Stanford Transparency Index.",
    models=[
        ModelSpec(
            id="granite-4.0-8b", name="Granite 4.0 8B", provider="ibm", family="granite-4",
            params_total="8B", architecture=Architecture.HYBRID_MAMBA,
            capabilities=_cap(_TEXT, _CODE, _TOOL, _STREAM, _JSON),
            license="apache-2.0", release_date="2025-10",
            notes="70% RAM reduction vs transformers. ISO 42001 certified.",
        ),
    ],
)

SALESFORCE = ProviderSpec(
    key="salesforce", name="Salesforce", tier=ProviderTier.ENTERPRISE_LEGACY,
    region="US", website="https://salesforce.com",
    description="XGen-7B, CodeGen 2.5. Deep Agentforce integration.",
    models=[
        ModelSpec(id="xgen-7b", name="XGen-7B", provider="salesforce", capabilities=_cap(_TEXT, _CODE)),
        ModelSpec(id="codegen-2.5", name="CodeGen 2.5", provider="salesforce", capabilities=_cap(_CODE)),
    ],
)

SERVICENOW = ProviderSpec(
    key="servicenow", name="ServiceNow", tier=ProviderTier.ENTERPRISE_LEGACY,
    region="US", website="https://servicenow.com",
    description="StarCoder2 co-creator. 'Now LLM' for workflow automation.",
    models=[
        ModelSpec(id="starcoder2-15b", name="StarCoder2 15B", provider="servicenow",
                  params_total="15B", capabilities=_cap(_CODE, _STREAM), license="bigcode-openrail-m"),
    ],
)

SAP = ProviderSpec(
    key="sap", name="SAP", tier=ProviderTier.ENTERPRISE_LEGACY,
    region="Germany", website="https://sap.com",
    description="Joule copilot with 2,400+ skills. Agent Builder GA. Multi-model hub (Claude, Gemini, Mistral).",
    models=[
        ModelSpec(id="joule", name="Joule", provider="sap",
                  capabilities=_cap(_TEXT, _TOOL, _RAG),
                  notes="350 AI features. Joule Studio agent builder. Bidirectional M365 Copilot integration."),
    ],
)

ORACLE = ProviderSpec(
    key="oracle", name="Oracle", tier=ProviderTier.ENTERPRISE_LEGACY,
    region="US", website="https://oracle.com/cloud/ai",
    description="OCI Supercluster. Hosting Cohere Command A for enterprise RAG.",
    models=[
        ModelSpec(id="cohere-command-a", name="Cohere Command A (OCI)", provider="oracle",
                  capabilities=_cap(_TEXT, _RAG, _TOOL, _STREAM)),
    ],
)

APPLE = ProviderSpec(
    key="apple", name="Apple", tier=ProviderTier.HYPERSCALER,
    region="US", website="https://apple.com/ai",
    description="OpenELM 2, MM1. On-device efficiency via Apple Intelligence.",
    models=[
        ModelSpec(id="openelm-2", name="OpenELM 2", provider="apple",
                  capabilities=_cap(_TEXT, _ON_DEVICE), license="apple",
                  notes="On-device Apple Intelligence foundation."),
    ],
)

BAIDU = ProviderSpec(
    key="baidu", name="Baidu", tier=ProviderTier.REGIONAL_GIANT,
    region="China", website="https://yiyan.baidu.com",
    api_key_env="BAIDU_API_KEY",
    description="Ernie Bot 4.5 / Wenxin Yiyan. Deep Baidu Search integration.",
    models=[
        ModelSpec(id="ernie-bot-4.5", name="Ernie Bot 4.5", provider="baidu",
                  capabilities=_cap(_TEXT, _REASON, _CODE, _VISION, _TOOL, _SEARCH, _STREAM, _MULTI_LANG),
                  release_date="2025-06"),
    ],
)

NAVER = ProviderSpec(
    key="naver", name="Naver", tier=ProviderTier.REGIONAL_GIANT,
    region="Korea", website="https://clova.ai",
    description="HyperCLOVA X. Sovereign AI of South Korea.",
    models=[
        ModelSpec(id="hyperclova-x", name="HyperCLOVA X", provider="naver",
                  capabilities=_cap(_TEXT, _CODE, _SEARCH, _STREAM, _MULTI_LANG),
                  notes="Korean language sovereign AI."),
    ],
)

KYUTAI = ProviderSpec(
    key="kyutai", name="Kyutai", tier=ProviderTier.FRONTIER_LAB,
    region="France", website="https://kyutai.org",
    description="Moshi. Real-time voice-to-voice model.",
    models=[
        ModelSpec(id="moshi", name="Moshi", provider="kyutai",
                  capabilities=_cap(_VOICE, _AUDIO_IN, _AUDIO_OUT, _STREAM),
                  license="apache-2.0", notes="Real-time voice-to-voice. Open source."),
    ],
)


# =====================================================================
# MASTER REGISTRY
# =====================================================================

ALL_PROVIDERS: Dict[str, ProviderSpec] = {
    p.key: p for p in [
        OPENAI, ANTHROPIC, GOOGLE, META, DEEPSEEK, ALIBABA, MISTRAL,
        CEREBRAS, GROQ, TENCENT, MICROSOFT, COHERE, XAI, NVIDIA,
        G42, TII, SAMBANOVA, AWS, MOONSHOT, ZHIPU, ZAI,
        PERPLEXITY, ZERO_ONE, HUGGINGFACE, TOGETHER, DATABRICKS,
        VENICE, VOYAGE, AI_SINGAPORE, UPSTAGE, OLLAMA,
        IBM, SALESFORCE, SERVICENOW, SAP, ORACLE, APPLE,
        BAIDU, NAVER, KYUTAI,
    ]
}

RANKED_PROVIDERS: List[ProviderSpec] = sorted(
    [p for p in ALL_PROVIDERS.values() if p.rank <= 30],
    key=lambda p: p.rank,
)


# =====================================================================
# Lookup Functions
# =====================================================================

def get_provider(key: str) -> Optional[ProviderSpec]:
    """Get a provider by key."""
    return ALL_PROVIDERS.get(key)


def get_model(model_id: str) -> Optional[ModelSpec]:
    """Find a model by ID across all providers."""
    for provider in ALL_PROVIDERS.values():
        for model in provider.models:
            if model.id == model_id or model_id in model.aliases:
                return model
    return None


def get_provider_for_model(model_id: str) -> Optional[ProviderSpec]:
    """Find which provider hosts a given model."""
    model_lower = model_id.lower()
    for provider in ALL_PROVIDERS.values():
        for model in provider.models:
            if model.id.lower() == model_lower or model_lower in [a.lower() for a in model.aliases]:
                return provider
    # Heuristic fallback
    patterns = {
        "gpt": "openai", "o1": "openai", "o4": "openai", "codex": "openai",
        "claude": "anthropic",
        "gemini": "google",
        "llama": "meta",  # or ollama
        "deepseek": "deepseek",
        "qwen": "alibaba",
        "mistral": "mistral", "ministral": "mistral", "devstral": "mistral", "magistral": "mistral",
        "grok": "xai",
        "command": "cohere",
        "phi": "microsoft",
        "falcon": "tii",
        "granite": "ibm",
        "jais": "g42",
        "hunyuan": "tencent",
        "glm": "zai",
        "zai": "zai",
        "yi-": "01ai",
        "sonar": "perplexity",
        "solar": "upstage",
        "ernie": "baidu",
        "hyperclova": "naver",
        "moshi": "kyutai",
        "kimi": "moonshot",
    }
    for pattern, provider_key in patterns.items():
        if pattern in model_lower:
            return ALL_PROVIDERS.get(provider_key)
    return None


def list_models_by_capability(capability: ModelCapability) -> List[ModelSpec]:
    """List all models with a specific capability."""
    results = []
    for provider in ALL_PROVIDERS.values():
        for model in provider.models:
            if capability in model.capabilities:
                results.append(model)
    return results


def get_cheapest_model(capability: ModelCapability = ModelCapability.TEXT_GENERATION) -> Optional[ModelSpec]:
    """Find the cheapest model with a given capability (excludes free/local)."""
    candidates = [
        m for m in list_models_by_capability(capability)
        if m.input_cost_per_1m > 0
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda m: m.input_cost_per_1m)


def get_fastest_model() -> Optional[ModelSpec]:
    """Find the fastest model by inference speed."""
    all_models = []
    for provider in ALL_PROVIDERS.values():
        for model in provider.models:
            if model.speed_tokens_per_sec:
                all_models.append(model)
    if not all_models:
        return None
    return max(all_models, key=lambda m: m.speed_tokens_per_sec or 0)


def get_openai_compatible_providers() -> List[ProviderSpec]:
    """List all providers using OpenAI-compatible API format."""
    return [p for p in ALL_PROVIDERS.values() if p.api_format == "openai"]


def get_top_n(n: int = 10) -> List[ProviderSpec]:
    """Get top N ranked providers."""
    return RANKED_PROVIDERS[:n]


def summary() -> Dict[str, Any]:
    """Get a summary of the full registry."""
    total_models = sum(len(p.models) for p in ALL_PROVIDERS.values())
    total_providers = len(ALL_PROVIDERS)
    return {
        "total_providers": total_providers,
        "total_models": total_models,
        "ranked_top_30": len(RANKED_PROVIDERS),
        "tiers": {t.value: sum(1 for p in ALL_PROVIDERS.values() if p.tier == t)
                  for t in ProviderTier},
        "openai_compatible": len(get_openai_compatible_providers()),
        "updated": "2026-02-05",
    }
