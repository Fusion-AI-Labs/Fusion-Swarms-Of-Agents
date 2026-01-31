"""
Provider Failover & Response Normalization — PROV-008, PROV-009.

Automatically fails over to backup providers when primary fails.
Normalizes all provider responses to a unified format.
"""

import logging
import time
from typing import Any, AsyncIterator, Dict, List, Optional

from python.providers.base import (
    BaseProvider,
    GenerationConfig,
    ProviderStatus,
    StreamDelta,
    UnifiedMessage,
    UnifiedResponse,
)
from python.providers.health import HealthMonitor, get_health_monitor

logger = logging.getLogger("FusionProviders.Failover")


class ProviderManager:
    """
    Manages multiple providers with automatic failover, routing,
    response normalization, and capability-based selection.

    This is the main entry point for all LLM operations in Fusion Swarms.
    """

    def __init__(self, health_monitor: Optional[HealthMonitor] = None):
        self._providers: Dict[str, BaseProvider] = {}
        self._priority_order: List[str] = []
        self._health = health_monitor or get_health_monitor()
        self._fallback_chains: Dict[str, List[str]] = {}

    def register_provider(self, provider: BaseProvider, priority: int = 50):
        """Register a provider. Lower priority number = tried first."""
        self._providers[provider.name] = provider
        self._health.register(provider)
        self._priority_order.append(provider.name)
        self._priority_order.sort(
            key=lambda n: self._get_priority(n, priority)
        )

    def _get_priority(self, name: str, default: int = 50) -> int:
        """Get provider priority (lower = higher priority)."""
        built_in = {
            "ollama": 10,
            "openai": 20,
            "anthropic": 25,
            "google": 30,
            "azure": 35,
            "deepseek": 36,
            "mistral": 37,
            "cerebras": 38,
            "groq": 39,
            "openrouter": 40,
            "meta": 41,
            "qwen": 42,
            "xai": 43,
            "cohere": 44,
            "tencent": 45,
            "nvidia": 46,
            "microsoft": 47,
            "together": 48,
            "sambanova": 49,
            "perplexity": 50,
            "huggingface": 51,
            "aws": 52,
            "moonshot": 53,
            "zhipu": 54,
            "yi": 55,
            "databricks": 56,
            "venice": 57,
            "tii": 58,
            "g42": 59,
            "ibm": 60,
            "baidu": 61,
            "naver": 62,
            "voyage": 63,
            "upstage": 64,
            "aisg": 65,
        }
        return built_in.get(name, default)

    def set_fallback_chain(self, primary: str, fallbacks: List[str]):
        """Configure explicit fallback chain for a provider."""
        self._fallback_chains[primary] = fallbacks

    def get_provider(self, name: str) -> Optional[BaseProvider]:
        """Get a specific provider by name."""
        return self._providers.get(name)

    def _get_fallback_order(self, preferred: Optional[str] = None) -> List[str]:
        """Get ordered list of providers to try."""
        if preferred and preferred in self._fallback_chains:
            chain = [preferred] + self._fallback_chains[preferred]
            return [p for p in chain if p in self._providers]
        if preferred:
            others = [p for p in self._priority_order if p != preferred]
            return [preferred] + others
        return list(self._priority_order)

    async def generate(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
        preferred_provider: Optional[str] = None,
        max_retries: int = 3,
    ) -> UnifiedResponse:
        """
        Generate with automatic failover.

        Tries the preferred provider first, then falls back through
        the chain until one succeeds.
        """
        provider_name = self._extract_provider(config.model, preferred_provider)
        order = self._get_fallback_order(provider_name)
        last_error = None

        for attempt, name in enumerate(order[:max_retries]):
            provider = self._providers.get(name)
            if not provider:
                continue

            status = self._health._records.get(name)
            if status and status.status == ProviderStatus.UNAVAILABLE:
                if time.time() - status.last_check < 60:
                    logger.debug(f"Skipping unavailable provider: {name}")
                    continue

            try:
                model = config.model
                if not self._model_belongs_to(model, name):
                    model = provider._get_default_model() or model

                cfg = GenerationConfig(
                    model=model,
                    temperature=config.temperature,
                    max_tokens=config.max_tokens,
                    top_p=config.top_p,
                    stop=config.stop,
                    stream=False,
                    json_mode=config.json_mode,
                    json_schema=config.json_schema,
                    tools=config.tools,
                    tool_choice=config.tool_choice,
                    reasoning_effort=config.reasoning_effort,
                    seed=config.seed,
                    metadata=config.metadata,
                )

                resp = await provider.generate(messages, cfg)
                resp.provider = name
                return resp

            except Exception as e:
                last_error = e
                logger.warning(f"Provider {name} failed (attempt {attempt + 1}): {e}")
                continue

        raise RuntimeError(
            f"All providers failed after {max_retries} attempts. Last error: {last_error}"
        )

    async def stream(
        self,
        messages: List[UnifiedMessage],
        config: GenerationConfig,
        preferred_provider: Optional[str] = None,
        max_retries: int = 3,
    ) -> AsyncIterator[StreamDelta]:
        """Stream with automatic failover."""
        provider_name = self._extract_provider(config.model, preferred_provider)
        order = self._get_fallback_order(provider_name)
        last_error = None

        for attempt, name in enumerate(order[:max_retries]):
            provider = self._providers.get(name)
            if not provider:
                continue
            try:
                model = config.model
                if not self._model_belongs_to(model, name):
                    model = provider._get_default_model() or model

                cfg = GenerationConfig(
                    model=model,
                    temperature=config.temperature,
                    max_tokens=config.max_tokens,
                    top_p=config.top_p,
                    stop=config.stop,
                    stream=True,
                    json_mode=config.json_mode,
                    tools=config.tools,
                    tool_choice=config.tool_choice,
                    reasoning_effort=config.reasoning_effort,
                    metadata=config.metadata,
                )

                async for delta in provider.stream(messages, cfg):
                    yield delta
                return

            except Exception as e:
                last_error = e
                logger.warning(f"Stream provider {name} failed: {e}")
                continue

        raise RuntimeError(f"All stream providers failed. Last error: {last_error}")

    def _extract_provider(self, model: str, preferred: Optional[str]) -> Optional[str]:
        """Infer provider from model name."""
        if preferred:
            return preferred
        model_lower = model.lower()
        # OpenAI
        if any(p in model_lower for p in ["gpt-", "o3", "o4", "o1", "gpt-image"]):
            return "openai"
        if "claude" in model_lower:
            return "anthropic"
        if "gemini" in model_lower:
            return "google"
        if "deepseek" in model_lower:
            return "deepseek"
        if "grok" in model_lower or "aurora" in model_lower:
            return "xai"
        if "mistral" in model_lower or "codestral" in model_lower or "pixtral" in model_lower or "magistral" in model_lower or "devstral" in model_lower or "ministral" in model_lower:
            return "mistral"
        if "command" in model_lower or "embed-" in model_lower and "cohere" in model_lower:
            return "cohere"
        if "llama" in model_lower and ("meta/" in model_lower or "llama-4" in model_lower or "llama-3" in model_lower):
            return "meta"
        if "qwen" in model_lower or "qwq" in model_lower:
            return "qwen"
        if "phi-" in model_lower or "mai-1" in model_lower:
            return "microsoft"
        if "hunyuan" in model_lower:
            return "tencent"
        if "glm" in model_lower or "cogview" in model_lower:
            return "zhipu"
        if "yi-" in model_lower:
            return "yi"
        if "sonar" in model_lower or "r1-1776" in model_lower:
            return "perplexity"
        if "ernie" in model_lower:
            return "baidu"
        if "granite" in model_lower:
            return "ibm"
        if "falcon" in model_lower:
            return "tii"
        if "jais" in model_lower:
            return "g42"
        if "kimi" in model_lower or "moonshot" in model_lower:
            return "moonshot"
        if "solar" in model_lower:
            return "upstage"
        if "sea-lion" in model_lower:
            return "aisg"
        if "hcx-" in model_lower or "hyperclova" in model_lower:
            return "naver"
        if "nova" in model_lower and "amazon" in model_lower:
            return "aws"
        if "dbrx" in model_lower or "databricks" in model_lower:
            return "databricks"
        if "voyage" in model_lower or "rerank" in model_lower:
            return "voyage"
        if "nvidia/" in model_lower or "nemotron" in model_lower:
            return "nvidia"
        # Ollama local models
        if ":" in model_lower or "/" not in model_lower:
            return "ollama"
        if "/" in model_lower:
            return "openrouter"
        return None

    def _model_belongs_to(self, model: str, provider: str) -> bool:
        """Check if a model name belongs to a provider."""
        mapping = {
            "openai": ["gpt", "o3", "o4", "o1", "dall-e", "gpt-image", "whisper", "tts"],
            "anthropic": ["claude"],
            "google": ["gemini"],
            "deepseek": ["deepseek"],
            "xai": ["grok", "aurora"],
            "mistral": ["mistral", "codestral", "pixtral", "magistral", "devstral", "ministral"],
            "cohere": ["command", "embed-", "rerank"],
            "meta": ["llama"],
            "qwen": ["qwen", "qwq"],
            "microsoft": ["phi", "mai"],
            "tencent": ["hunyuan"],
            "zhipu": ["glm", "cogview", "cogvideo"],
            "yi": ["yi-"],
            "perplexity": ["sonar", "r1-1776"],
            "baidu": ["ernie"],
            "ibm": ["granite"],
            "tii": ["falcon"],
            "g42": ["jais"],
            "moonshot": ["kimi", "moonshot"],
            "upstage": ["solar"],
            "nvidia": ["nvidia/", "nemotron"],
            "ollama": [],
            "openrouter": [],
            "azure": ["gpt"],
            "together": [],
            "groq": [],
            "cerebras": [],
            "sambanova": [],
            "huggingface": [],
            "aws": ["amazon"],
            "databricks": ["dbrx", "databricks"],
            "venice": [],
            "voyage": ["voyage", "rerank"],
            "aisg": ["sea-lion"],
            "naver": ["hcx"],
        }
        prefixes = mapping.get(provider, [])
        if not prefixes:
            return True
        return any(model.lower().startswith(p) or p in model.lower() for p in prefixes)

    def get_status(self) -> Dict[str, Any]:
        """Get status of all providers."""
        return {
            "providers": {
                name: p.get_status()
                for name, p in self._providers.items()
            },
            "priority_order": self._priority_order,
            "fallback_chains": self._fallback_chains,
        }

    def list_all_models(self) -> List[Dict[str, Any]]:
        """List all models across all providers."""
        all_models = []
        for name, provider in self._providers.items():
            models = provider.list_models()
            if isinstance(models, list):
                all_models.extend(models)
        return all_models


# Singleton
_manager: Optional[ProviderManager] = None


def get_provider_manager() -> ProviderManager:
    """Get the singleton ProviderManager, auto-registering available providers."""
    global _manager
    if _manager is None:
        _manager = ProviderManager()
        _auto_register(_manager)
    return _manager


def _auto_register(manager: ProviderManager):
    """Auto-register providers based on available API keys and packages."""
    import os

    # Ollama (local, always try)
    try:
        from python.providers.ollama_adapter import OllamaProvider
        manager.register_provider(OllamaProvider(), priority=10)
    except Exception:
        pass

    # OpenAI
    if os.environ.get("OPENAI_API_KEY"):
        try:
            from python.providers.openai_adapter import OpenAIProvider
            manager.register_provider(OpenAIProvider(), priority=20)
        except Exception:
            pass

    # Anthropic
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            from python.providers.anthropic_adapter import AnthropicProvider
            manager.register_provider(AnthropicProvider(), priority=25)
        except Exception:
            pass

    # Google
    if os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        try:
            from python.providers.google_adapter import GoogleProvider
            manager.register_provider(GoogleProvider(), priority=30)
        except Exception:
            pass

    # Azure
    if os.environ.get("AZURE_OPENAI_API_KEY"):
        try:
            from python.providers.openrouter_adapter import AzureProvider
            manager.register_provider(AzureProvider(), priority=35)
        except Exception:
            pass

    # DeepSeek
    if os.environ.get("DEEPSEEK_API_KEY"):
        try:
            from python.providers.deepseek_adapter import DeepSeekProvider
            manager.register_provider(DeepSeekProvider(), priority=36)
        except Exception:
            pass

    # Mistral
    if os.environ.get("MISTRAL_API_KEY"):
        try:
            from python.providers.mistral_adapter import MistralProvider
            manager.register_provider(MistralProvider(), priority=37)
        except Exception:
            pass

    # Cerebras
    if os.environ.get("CEREBRAS_API_KEY"):
        try:
            from python.providers.cerebras_adapter import CerebrasProvider
            manager.register_provider(CerebrasProvider(), priority=38)
        except Exception:
            pass

    # Groq
    if os.environ.get("GROQ_API_KEY"):
        try:
            from python.providers.groq_adapter import GroqProvider
            manager.register_provider(GroqProvider(), priority=39)
        except Exception:
            pass

    # OpenRouter
    if os.environ.get("OPENROUTER_API_KEY"):
        try:
            from python.providers.openrouter_adapter import OpenRouterProvider
            manager.register_provider(OpenRouterProvider(), priority=40)
        except Exception:
            pass

    # Meta / Llama
    if os.environ.get("LLAMA_API_KEY") or os.environ.get("META_API_KEY"):
        try:
            from python.providers.meta_adapter import MetaProvider
            manager.register_provider(MetaProvider(), priority=41)
        except Exception:
            pass

    # Alibaba / Qwen
    if os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("QWEN_API_KEY"):
        try:
            from python.providers.qwen_adapter import QwenProvider
            manager.register_provider(QwenProvider(), priority=42)
        except Exception:
            pass

    # xAI / Grok
    if os.environ.get("XAI_API_KEY"):
        try:
            from python.providers.xai_adapter import XAIProvider
            manager.register_provider(XAIProvider(), priority=43)
        except Exception:
            pass

    # Cohere
    if os.environ.get("COHERE_API_KEY"):
        try:
            from python.providers.cohere_adapter import CohereProvider
            manager.register_provider(CohereProvider(), priority=44)
        except Exception:
            pass

    # Tencent / Hunyuan
    if os.environ.get("TENCENT_API_KEY"):
        try:
            from python.providers.tencent_adapter import TencentProvider
            manager.register_provider(TencentProvider(), priority=45)
        except Exception:
            pass

    # NVIDIA NIM
    if os.environ.get("NVIDIA_API_KEY"):
        try:
            from python.providers.nvidia_adapter import NVIDIAProvider
            manager.register_provider(NVIDIAProvider(), priority=46)
        except Exception:
            pass

    # Microsoft / Phi (GitHub Models)
    if os.environ.get("GITHUB_MODELS_TOKEN") or os.environ.get("GITHUB_TOKEN"):
        try:
            from python.providers.microsoft_adapter import MicrosoftProvider
            manager.register_provider(MicrosoftProvider(), priority=47)
        except Exception:
            pass

    # Together AI
    if os.environ.get("TOGETHER_API_KEY"):
        try:
            from python.providers.together_adapter import TogetherProvider
            manager.register_provider(TogetherProvider(), priority=48)
        except Exception:
            pass

    # SambaNova
    if os.environ.get("SAMBANOVA_API_KEY"):
        try:
            from python.providers.sambanova_adapter import SambaNovaProvider
            manager.register_provider(SambaNovaProvider(), priority=49)
        except Exception:
            pass

    # Perplexity
    if os.environ.get("PERPLEXITY_API_KEY"):
        try:
            from python.providers.perplexity_adapter import PerplexityProvider
            manager.register_provider(PerplexityProvider(), priority=50)
        except Exception:
            pass

    # HuggingFace
    if os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_API_KEY"):
        try:
            from python.providers.huggingface_adapter import HuggingFaceProvider
            manager.register_provider(HuggingFaceProvider(), priority=51)
        except Exception:
            pass

    # AWS Bedrock
    if os.environ.get("AWS_BEDROCK_API_KEY") or os.environ.get("AWS_ACCESS_KEY_ID"):
        try:
            from python.providers.aws_adapter import AWSBedrockProvider
            manager.register_provider(AWSBedrockProvider(), priority=52)
        except Exception:
            pass

    # Moonshot / Kimi
    if os.environ.get("MOONSHOT_API_KEY"):
        try:
            from python.providers.moonshot_adapter import MoonshotProvider
            manager.register_provider(MoonshotProvider(), priority=53)
        except Exception:
            pass

    # Zhipu / GLM
    if os.environ.get("ZHIPU_API_KEY"):
        try:
            from python.providers.zhipu_adapter import ZhipuProvider
            manager.register_provider(ZhipuProvider(), priority=54)
        except Exception:
            pass

    # 01.AI / Yi
    if os.environ.get("YI_API_KEY"):
        try:
            from python.providers.yi_adapter import YiProvider
            manager.register_provider(YiProvider(), priority=55)
        except Exception:
            pass

    # Databricks
    if os.environ.get("DATABRICKS_TOKEN"):
        try:
            from python.providers.databricks_adapter import DatabricksProvider
            manager.register_provider(DatabricksProvider(), priority=56)
        except Exception:
            pass

    # Venice.ai
    if os.environ.get("VENICE_API_KEY"):
        try:
            from python.providers.venice_adapter import VeniceProvider
            manager.register_provider(VeniceProvider(), priority=57)
        except Exception:
            pass

    # TII / Falcon
    if os.environ.get("TII_API_KEY"):
        try:
            from python.providers.tii_adapter import TIIProvider
            manager.register_provider(TIIProvider(), priority=58)
        except Exception:
            pass

    # G42 / Jais
    if os.environ.get("G42_API_KEY"):
        try:
            from python.providers.g42_adapter import G42Provider
            manager.register_provider(G42Provider(), priority=59)
        except Exception:
            pass

    # IBM / Granite
    if os.environ.get("WATSONX_API_KEY"):
        try:
            from python.providers.ibm_adapter import IBMProvider
            manager.register_provider(IBMProvider(), priority=60)
        except Exception:
            pass

    # Baidu / ERNIE
    if os.environ.get("QIANFAN_API_KEY") or os.environ.get("BAIDU_API_KEY"):
        try:
            from python.providers.baidu_adapter import BaiduProvider
            manager.register_provider(BaiduProvider(), priority=61)
        except Exception:
            pass

    # Naver / HyperCLOVA
    if os.environ.get("NAVER_API_KEY") or os.environ.get("CLOVA_API_KEY"):
        try:
            from python.providers.naver_adapter import NaverProvider
            manager.register_provider(NaverProvider(), priority=62)
        except Exception:
            pass

    # Voyage AI
    if os.environ.get("VOYAGE_API_KEY"):
        try:
            from python.providers.voyage_adapter import VoyageProvider
            manager.register_provider(VoyageProvider(), priority=63)
        except Exception:
            pass

    # Upstage / Solar
    if os.environ.get("UPSTAGE_API_KEY"):
        try:
            from python.providers.upstage_adapter import UpstageProvider
            manager.register_provider(UpstageProvider(), priority=64)
        except Exception:
            pass

    # AI Singapore / SEA-LION
    if os.environ.get("AISG_API_KEY"):
        try:
            from python.providers.aisg_adapter import AISGProvider
            manager.register_provider(AISGProvider(), priority=65)
        except Exception:
            pass
