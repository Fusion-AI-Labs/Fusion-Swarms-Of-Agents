"""
Universal Provider Adapters — Abstraction layer for all LLM providers.

Supports 36+ providers: OpenAI, Anthropic, Google, Meta, DeepSeek,
Qwen, Qwen3-VL, Mistral, Cerebras, Groq, Tencent, Microsoft, Cohere, xAI,
NVIDIA, G42, TII/Falcon, SambaNova, AWS, Moonshot, MiniMax, Zhipu,
Perplexity, 01.AI, HuggingFace, Together, Databricks, Venice.ai,
Voyage, AISG, Upstage, IBM, Baidu, Naver, Ollama, Azure, OpenRouter.

All providers normalized to a common interface with health checking,
failover, capability discovery, and model registry.
"""
