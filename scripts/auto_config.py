#!/usr/bin/env python3
"""
Auto-configuration script for Fusion Swarms Of Agents model providers.

AUTONOMOUS MODE - Prioritizes:
1. High token/context limit models to prevent errors
2. Cloud models for reliability
3. Automatic fallback chains
4. Self-healing configuration
"""

import os
import json
import yaml
import subprocess
from pathlib import Path
from typing import Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SETTINGS_PATH = BASE_DIR / "tmp" / "settings.json"
PROVIDERS_YAML = BASE_DIR / "conf" / "model_providers.yaml"

# =============================================================================
# MODEL CONTEXT LIMITS (in tokens) - Higher = Better for autonomous operation
# =============================================================================
MODEL_CONTEXT_LIMITS = {
    # Ollama cloud models (high priority for autonomous)
    "deepseek-v3.2:cloud": 128000,
    "gpt-oss:120b-cloud": 128000,
    "kimi-k2.5:cloud": 128000,
    "kimi-k2-thinking:cloud": 128000,
    "devstral-2:123b-cloud": 128000,
    "gemini-3-flash-preview:cloud": 1000000,  # Gemini has massive context
    "minimax-m2:cloud": 200000,
    "devstral-small-2:24b-cloud": 128000,
    "ministral-3:14b-cloud": 128000,

    # Ollama local models
    "deepseek-r1:70b": 128000,
    "qwen2.5-coder:32b-instruct-q8_0": 128000,
    "openthinker:32b": 32000,
    "gemma3:latest": 8192,
    "gemma3:12b": 8192,
    "gemma3:4b": 8192,
    "llama3.2:latest": 128000,
    "phi3:mini": 128000,
    "granite4:32b-a9b-h": 128000,
    "gpt-oss:120b": 128000,
    "gpt-oss:20b": 128000,

    # OpenAI
    "gpt-4.1": 1000000,
    "gpt-4.1-mini": 1000000,
    "gpt-4.1-nano": 1000000,
    "gpt-4o": 128000,
    "gpt-4o-mini": 128000,
    "gpt-4-turbo": 128000,
    "o1": 200000,
    "o3-mini": 200000,

    # Anthropic
    "claude-opus-4-20250514": 200000,
    "claude-sonnet-4-20250514": 200000,
    "claude-3-7-sonnet-20250219": 200000,
    "claude-3-5-sonnet-20241022": 200000,
    "claude-3-opus-20240229": 200000,

    # Google
    "gemini-2.5-pro-preview-06-05": 1000000,
    "gemini-2.5-flash-preview-05-20": 1000000,
    "gemini-2.0-flash": 1000000,
    "gemini-1.5-pro": 2000000,
    "gemini-1.5-flash": 1000000,

    # DeepSeek
    "deepseek-chat": 128000,
    "deepseek-reasoner": 128000,
    "deepseek-coder": 128000,

    # Mistral
    "mistral-large-latest": 128000,
    "codestral-latest": 256000,

    # xAI
    "grok-3": 131072,
    "grok-3-mini": 131072,

    # OpenRouter (inherit from base models)
    "openai/gpt-4.1": 1000000,
    "openai/gpt-4.1-mini": 1000000,
    "anthropic/claude-sonnet-4": 200000,
    "google/gemini-2.0-flash-exp:free": 1000000,
    "deepseek/deepseek-chat": 128000,

    # Chinese AI Providers
    # Baidu ERNIE
    "ernie-4.0-8k": 8192,
    "ernie-4.0-turbo-8k": 8192,
    "ernie-3.5-8k": 8192,
    "ernie-speed-128k": 128000,
    "ernie-lite-8k": 8192,
    # Alibaba Qwen
    "qwen-max": 32000,
    "qwen-max-longcontext": 30000,
    "qwen-plus": 131072,
    "qwen-turbo": 131072,
    "qwen2.5-72b-instruct": 131072,
    "qwen2.5-32b-instruct": 131072,
    "qwen2.5-14b-instruct": 131072,
    "qwen2.5-7b-instruct": 131072,
    "qwen-coder-plus": 131072,
    "qwen-vl-max": 32000,
    # Zhipu GLM
    "glm-4-plus": 128000,
    "glm-4-0520": 128000,
    "glm-4-air": 128000,
    "glm-4-airx": 8192,
    "glm-4-flash": 128000,
    "glm-4-long": 1000000,
    "glm-4v-plus": 8192,
    "codegeex-4": 128000,
    # Moonshot Kimi
    "moonshot-v1-8k": 8192,
    "moonshot-v1-32k": 32000,
    "moonshot-v1-128k": 128000,
    # MiniMax
    "abab6.5s-chat": 245760,
    "abab6.5-chat": 8192,
    "abab5.5-chat": 16384,
    # Baichuan
    "Baichuan4": 128000,
    "Baichuan3-Turbo": 32000,
    "Baichuan3-Turbo-128k": 128000,
    "Baichuan2-Turbo": 32000,
    # Yi (01.AI)
    "yi-large": 32000,
    "yi-large-turbo": 16000,
    "yi-medium": 16000,
    "yi-spark": 16000,
    "yi-vision": 4096,
    # StepFun
    "step-1-8k": 8192,
    "step-1-32k": 32000,
    "step-1-128k": 128000,
    "step-1-256k": 256000,
    "step-1v-8k": 8192,
    "step-1v-32k": 32000,
    "step-2-16k": 16000,
    # Doubao (ByteDance)
    "doubao-pro-4k": 4096,
    "doubao-pro-32k": 32000,
    "doubao-pro-128k": 128000,
    "doubao-lite-4k": 4096,
    "doubao-lite-32k": 32000,
    # Tencent Hunyuan
    "hunyuan-pro": 32000,
    "hunyuan-standard": 32000,
    "hunyuan-lite": 4096,
    "hunyuan-code": 8192,
    "hunyuan-vision": 4096,

    # NVIDIA NIM
    "meta/llama-3.1-405b-instruct": 128000,
    "meta/llama-3.1-70b-instruct": 128000,
    "meta/llama-3.1-8b-instruct": 128000,
    "nvidia/nemotron-4-340b-instruct": 4096,
    "nvidia/llama-3.1-nemotron-70b-instruct": 128000,

    # IBM WatsonX
    "ibm/granite-3-8b-instruct": 8192,
    "ibm/granite-3-2b-instruct": 8192,
    "ibm/granite-20b-multilingual": 8192,

    # Cerebras
    "llama3.1-8b": 128000,
    "llama3.1-70b": 128000,
    "llama-3.3-70b": 128000,

    # Together AI
    "meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo": 128000,
    "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo": 128000,
    "Qwen/Qwen2.5-72B-Instruct-Turbo": 131072,
    "deepseek-ai/DeepSeek-V3": 64000,

    # Perplexity
    "llama-3.1-sonar-small-128k-online": 128000,
    "llama-3.1-sonar-large-128k-online": 128000,
    "llama-3.1-sonar-huge-128k-online": 128000,

    # Cohere
    "command-r-plus": 128000,
    "command-r": 128000,
    "c4ai-aya-expanse-32b": 128000,

    # AI21
    "jamba-1.5-large": 256000,
    "jamba-1.5-mini": 256000,
}

# Default context limit for unknown models
DEFAULT_CONTEXT_LIMIT = 32000

# =============================================================================
# KNOWN MODELS FOR EACH PROVIDER
# =============================================================================
KNOWN_MODELS = {
    "anthropic": [
        "claude-opus-4-20250514",
        "claude-sonnet-4-20250514",
        "claude-3-7-sonnet-20250219",
        "claude-3-5-sonnet-20241022",
        "claude-3-5-haiku-20241022",
        "claude-3-opus-20240229",
    ],
    "openai": [
        "gpt-4.1",
        "gpt-4.1-mini",
        "gpt-4.1-nano",
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
        "o1",
        "o1-mini",
        "o3-mini",
    ],
    "google": [
        "gemini-2.5-pro-preview-06-05",
        "gemini-2.5-flash-preview-05-20",
        "gemini-2.0-flash",
        "gemini-1.5-pro",
        "gemini-1.5-flash",
    ],
    "deepseek": [
        "deepseek-chat",
        "deepseek-reasoner",
        "deepseek-coder",
    ],
    "groq": [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "llama3-70b-8192",
        "llama3-8b-8192",
        "mixtral-8x7b-32768",
        "gemma2-9b-it",
    ],
    "mistral": [
        "mistral-large-latest",
        "mistral-medium-latest",
        "mistral-small-latest",
        "codestral-latest",
        "open-mixtral-8x22b",
        "open-mistral-7b",
    ],
    "xai": [
        "grok-3",
        "grok-3-mini",
        "grok-2",
        "grok-beta",
    ],
    "openrouter": [
        "openai/gpt-4.1",
        "openai/gpt-4.1-mini",
        "anthropic/claude-sonnet-4",
        "anthropic/claude-3.5-sonnet",
        "google/gemini-2.0-flash-exp:free",
        "meta-llama/llama-3.3-70b-instruct",
        "deepseek/deepseek-chat",
    ],
    "a0_venice": [
        "llama-3.3-70b",
        "llama-3.1-405b",
        "deepseek-r1-671b",
    ],
    "venice": [
        "llama-3.3-70b",
        "llama-3.1-405b",
        "deepseek-r1-671b",
    ],
    "huggingface": [
        "meta-llama/Llama-3.3-70B-Instruct",
        "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "microsoft/Phi-3-mini-4k-instruct",
    ],
    "lm_studio": ["local-model"],
    "azure": ["gpt-4", "gpt-4-turbo", "gpt-35-turbo"],
    "bedrock": [
        "anthropic.claude-3-5-sonnet-20241022-v2:0",
        "anthropic.claude-3-5-haiku-20241022-v1:0",
        "amazon.titan-text-premier-v1:0",
        "meta.llama3-70b-instruct-v1:0",
    ],
    "sambanova": [
        "Meta-Llama-3.1-405B-Instruct",
        "Meta-Llama-3.1-70B-Instruct",
    ],
    "github_copilot": ["gpt-4o", "gpt-4-turbo", "claude-3.5-sonnet"],
    "cometapi": ["gpt-4-turbo", "claude-3-opus"],
    "zai": ["z-1-turbo"],
    "zai_coding": ["z-1-coder"],
    # =========================================================================
    # CHINESE AI PROVIDERS
    # =========================================================================
    "baidu": [  # Ernie/Wenxin
        "ernie-4.0-8k",
        "ernie-4.0-turbo-8k",
        "ernie-3.5-8k",
        "ernie-speed-128k",
        "ernie-lite-8k",
    ],
    "alibaba": [  # Qwen/Tongyi
        "qwen-max",
        "qwen-max-longcontext",
        "qwen-plus",
        "qwen-turbo",
        "qwen2.5-72b-instruct",
        "qwen2.5-32b-instruct",
        "qwen2.5-14b-instruct",
        "qwen2.5-7b-instruct",
        "qwen-coder-plus",
        "qwen-vl-max",
    ],
    "zhipu": [  # GLM/ChatGLM
        "glm-4-plus",
        "glm-4-0520",
        "glm-4-air",
        "glm-4-airx",
        "glm-4-flash",
        "glm-4-long",
        "glm-4v-plus",
        "codegeex-4",
    ],
    "moonshot": [  # Kimi
        "moonshot-v1-8k",
        "moonshot-v1-32k",
        "moonshot-v1-128k",
    ],
    "minimax": [
        "abab6.5s-chat",
        "abab6.5-chat",
        "abab5.5-chat",
    ],
    "baichuan": [
        "Baichuan4",
        "Baichuan3-Turbo",
        "Baichuan3-Turbo-128k",
        "Baichuan2-Turbo",
    ],
    "yi": [  # 01.AI
        "yi-large",
        "yi-large-turbo",
        "yi-medium",
        "yi-spark",
        "yi-vision",
    ],
    "stepfun": [  # Step
        "step-1-8k",
        "step-1-32k",
        "step-1-128k",
        "step-1-256k",
        "step-1v-8k",
        "step-1v-32k",
        "step-2-16k",
    ],
    "doubao": [  # ByteDance Doubao
        "doubao-pro-4k",
        "doubao-pro-32k",
        "doubao-pro-128k",
        "doubao-lite-4k",
        "doubao-lite-32k",
    ],
    "sensenova": [  # SenseTime
        "SenseChat-5",
        "SenseChat-5-Turbo",
        "SenseChat-Vision",
    ],
    "hunyuan": [  # Tencent
        "hunyuan-pro",
        "hunyuan-standard",
        "hunyuan-lite",
        "hunyuan-code",
        "hunyuan-vision",
    ],
    # =========================================================================
    # US/INTERNATIONAL PROVIDERS
    # =========================================================================
    "nvidia": [  # NVIDIA NIM
        "meta/llama-3.1-405b-instruct",
        "meta/llama-3.1-70b-instruct",
        "meta/llama-3.1-8b-instruct",
        "mistralai/mixtral-8x22b-instruct-v0.1",
        "mistralai/mistral-large-2-instruct",
        "nvidia/nemotron-4-340b-instruct",
        "nvidia/llama-3.1-nemotron-70b-instruct",
        "google/gemma-2-27b-it",
        "microsoft/phi-3-medium-128k-instruct",
    ],
    "ibm": [  # IBM WatsonX
        "ibm/granite-3-8b-instruct",
        "ibm/granite-3-2b-instruct",
        "ibm/granite-20b-multilingual",
        "meta-llama/llama-3-1-70b-instruct",
        "meta-llama/llama-3-1-8b-instruct",
        "mistralai/mixtral-8x7b-instruct-v01",
        "ibm/granite-guardian-3-8b",
    ],
    "cerebras": [
        "llama3.1-8b",
        "llama3.1-70b",
        "llama-3.3-70b",
    ],
    "together": [  # Together AI
        "meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo",
        "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
        "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo",
        "mistralai/Mixtral-8x22B-Instruct-v0.1",
        "Qwen/Qwen2.5-72B-Instruct-Turbo",
        "deepseek-ai/DeepSeek-V3",
        "databricks/dbrx-instruct",
    ],
    "fireworks": [
        "accounts/fireworks/models/llama-v3p1-405b-instruct",
        "accounts/fireworks/models/llama-v3p1-70b-instruct",
        "accounts/fireworks/models/mixtral-8x22b-instruct",
        "accounts/fireworks/models/qwen2p5-72b-instruct",
        "accounts/fireworks/models/deepseek-v3",
    ],
    "perplexity": [
        "llama-3.1-sonar-small-128k-online",
        "llama-3.1-sonar-large-128k-online",
        "llama-3.1-sonar-huge-128k-online",
    ],
    "cohere": [
        "command-r-plus",
        "command-r",
        "command-light",
        "c4ai-aya-expanse-32b",
    ],
    "ai21": [
        "jamba-1.5-large",
        "jamba-1.5-mini",
        "j2-ultra",
        "j2-mid",
    ],
    "anyscale": [
        "meta-llama/Meta-Llama-3.1-405B-Instruct",
        "meta-llama/Meta-Llama-3.1-70B-Instruct",
        "mistralai/Mixtral-8x22B-Instruct-v0.1",
    ],
    "replicate": [
        "meta/meta-llama-3.1-405b-instruct",
        "meta/llama-2-70b-chat",
        "mistralai/mixtral-8x7b-instruct-v0.1",
    ],
    "lepton": [
        "llama3-1-405b",
        "llama3-1-70b",
        "mixtral-8x22b",
    ],
    "deepinfra": [
        "meta-llama/Meta-Llama-3.1-405B-Instruct",
        "meta-llama/Meta-Llama-3.1-70B-Instruct",
        "mistralai/Mixtral-8x22B-Instruct-v0.1",
        "Qwen/Qwen2.5-72B-Instruct",
    ],
    "hyperbolic": [
        "meta-llama/Meta-Llama-3.1-405B-Instruct",
        "meta-llama/Meta-Llama-3.1-70B-Instruct",
        "Qwen/Qwen2.5-72B-Instruct",
        "deepseek-ai/DeepSeek-V3",
    ],
    "other": [],
}

# =============================================================================
# EMBEDDING MODELS
# =============================================================================
KNOWN_EMBEDDING_MODELS = {
    "huggingface": [
        "sentence-transformers/all-MiniLM-L6-v2",
        "sentence-transformers/all-mpnet-base-v2",
        "BAAI/bge-small-en-v1.5",
        "BAAI/bge-base-en-v1.5",
    ],
    "openai": [
        "text-embedding-3-small",
        "text-embedding-3-large",
        "text-embedding-ada-002",
    ],
    "google": ["text-embedding-004", "embedding-001"],
    "ollama": [
        "nomic-embed-text",
        "mxbai-embed-large",
        "all-minilm",
        "qwen3-embedding:8b",
        "embeddinggemma:300m",
    ],
    "mistral": ["mistral-embed"],
    "azure": ["text-embedding-ada-002"],
    "bedrock": ["amazon.titan-embed-text-v1", "amazon.titan-embed-text-v2:0"],
}

# =============================================================================
# PROVIDER API BASES
# =============================================================================
PROVIDER_API_BASES = {
    "a0_venice": "https://api.fusion-swarms.ai/venice/v1",
    "anthropic": "",
    "openai": "",
    "google": "",
    "deepseek": "https://api.deepseek.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "mistral": "https://api.mistral.ai/v1",
    "xai": "https://api.x.ai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "venice": "https://api.venice.ai/api/v1",
    "huggingface": "https://api-inference.huggingface.co/models",
    "lm_studio": "http://localhost:1234/v1",
    "ollama": "http://localhost:11434",
    "azure": "",
    "bedrock": "",
    "sambanova": "https://api.sambanova.ai/v1",
    "github_copilot": "",
    "cometapi": "",
    "zai": "https://api.z.ai/api/paas/v4",
    "zai_coding": "https://api.z.ai/api/coding/paas/v4",
    # Chinese AI Providers
    "baidu": "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop",
    "alibaba": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "zhipu": "https://open.bigmodel.cn/api/paas/v4",
    "moonshot": "https://api.moonshot.cn/v1",
    "minimax": "https://api.minimax.chat/v1",
    "baichuan": "https://api.baichuan-ai.com/v1",
    "yi": "https://api.lingyiwanwu.com/v1",
    "stepfun": "https://api.stepfun.com/v1",
    "doubao": "https://ark.cn-beijing.volces.com/api/v3",
    "sensenova": "https://api.sensenova.cn/v1",
    "hunyuan": "https://hunyuan.tencentcloudapi.com",
    # US/International Providers
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "ibm": "https://us-south.ml.cloud.ibm.com/ml/v1/text/generation",
    "cerebras": "https://api.cerebras.ai/v1",
    "together": "https://api.together.xyz/v1",
    "fireworks": "https://api.fireworks.ai/inference/v1",
    "perplexity": "https://api.perplexity.ai",
    "cohere": "https://api.cohere.ai/v1",
    "ai21": "https://api.ai21.com/studio/v1",
    "anyscale": "https://api.endpoints.anyscale.com/v1",
    "replicate": "https://api.replicate.com/v1",
    "lepton": "https://llama3-1-405b.lepton.run/api/v1",
    "deepinfra": "https://api.deepinfra.com/v1/openai",
    "hyperbolic": "https://api.hyperbolic.xyz/v1",
    "other": "",
}

# =============================================================================
# PROVIDER RATE LIMITS
# =============================================================================
PROVIDER_RATE_LIMITS = {
    "anthropic": {"requests": 50, "input": 40000, "output": 8000},
    "openai": {"requests": 60, "input": 90000, "output": 30000},
    "google": {"requests": 60, "input": 100000, "output": 30000},
    "deepseek": {"requests": 60, "input": 60000, "output": 20000},
    "groq": {"requests": 30, "input": 15000, "output": 6000},
    "mistral": {"requests": 60, "input": 60000, "output": 20000},
    "xai": {"requests": 60, "input": 100000, "output": 30000},
    "openrouter": {"requests": 60, "input": 100000, "output": 30000},
    "a0_venice": {"requests": 30, "input": 50000, "output": 15000},
    "venice": {"requests": 30, "input": 50000, "output": 15000},
    "huggingface": {"requests": 60, "input": 50000, "output": 15000},
    "lm_studio": {"requests": 0, "input": 0, "output": 0},
    "ollama": {"requests": 0, "input": 0, "output": 0},
    "azure": {"requests": 60, "input": 90000, "output": 30000},
    "bedrock": {"requests": 60, "input": 100000, "output": 30000},
    "sambanova": {"requests": 60, "input": 100000, "output": 30000},
    "github_copilot": {"requests": 30, "input": 50000, "output": 15000},
    "cometapi": {"requests": 60, "input": 60000, "output": 20000},
    "zai": {"requests": 60, "input": 60000, "output": 20000},
    "zai_coding": {"requests": 60, "input": 60000, "output": 20000},
    # Chinese AI Providers
    "baidu": {"requests": 60, "input": 50000, "output": 20000},
    "alibaba": {"requests": 60, "input": 100000, "output": 30000},
    "zhipu": {"requests": 60, "input": 100000, "output": 30000},
    "moonshot": {"requests": 30, "input": 100000, "output": 30000},
    "minimax": {"requests": 60, "input": 100000, "output": 30000},
    "baichuan": {"requests": 60, "input": 50000, "output": 15000},
    "yi": {"requests": 60, "input": 50000, "output": 15000},
    "stepfun": {"requests": 60, "input": 100000, "output": 30000},
    "doubao": {"requests": 60, "input": 100000, "output": 30000},
    "sensenova": {"requests": 30, "input": 50000, "output": 15000},
    "hunyuan": {"requests": 60, "input": 50000, "output": 15000},
    # US/International Providers
    "nvidia": {"requests": 60, "input": 100000, "output": 30000},
    "ibm": {"requests": 60, "input": 50000, "output": 15000},
    "cerebras": {"requests": 60, "input": 100000, "output": 30000},
    "together": {"requests": 60, "input": 100000, "output": 30000},
    "fireworks": {"requests": 60, "input": 100000, "output": 30000},
    "perplexity": {"requests": 60, "input": 100000, "output": 30000},
    "cohere": {"requests": 60, "input": 100000, "output": 30000},
    "ai21": {"requests": 60, "input": 100000, "output": 30000},
    "anyscale": {"requests": 60, "input": 100000, "output": 30000},
    "replicate": {"requests": 60, "input": 100000, "output": 30000},
    "lepton": {"requests": 60, "input": 100000, "output": 30000},
    "deepinfra": {"requests": 60, "input": 100000, "output": 30000},
    "hyperbolic": {"requests": 60, "input": 100000, "output": 30000},
    "other": {"requests": 60, "input": 50000, "output": 15000},
}

# =============================================================================
# AUTONOMOUS PRIORITY - Ollama first (free local + cloud), then paid providers
# =============================================================================
PROVIDER_PRIORITY = {
    # LOCAL / FREE TIER FIRST
    "ollama": 100,       # PRIMARY - Local + cloud models (FREE)
    "lm_studio": 98,     # Local models (FREE)
    "groq": 95,          # Fast, free tier available
    "cerebras": 93,      # Fast inference, free tier
    # COST-EFFECTIVE PROVIDERS
    "deepseek": 90,      # Very cost-effective
    "together": 88,      # Good pricing
    "fireworks": 86,     # Fast and affordable
    "deepinfra": 84,     # Good value
    "hyperbolic": 82,    # Competitive pricing
    "lepton": 80,        # Good performance
    # CHINESE PROVIDERS (often cost-effective)
    "alibaba": 78,       # Qwen - excellent models
    "zhipu": 76,         # GLM - good Chinese models
    "moonshot": 74,      # Kimi - long context
    "baidu": 72,         # ERNIE
    "yi": 70,            # 01.AI
    "stepfun": 68,       # Step
    "minimax": 66,
    "baichuan": 64,
    "doubao": 62,        # ByteDance
    "hunyuan": 60,       # Tencent
    "sensenova": 58,     # SenseTime
    # MAJOR CLOUD PROVIDERS
    "google": 55,        # Free tier available
    "openrouter": 53,    # Fallback - many models
    "mistral": 51,
    "nvidia": 49,        # NIM
    "perplexity": 47,    # Online search capability
    "cohere": 45,
    "ai21": 43,
    "a0_venice": 41,
    "venice": 39,
    "xai": 37,           # Grok
    "anthropic": 35,     # Paid (premium)
    "openai": 33,        # Paid (premium)
    "azure": 31,
    "ibm": 29,           # WatsonX
    "bedrock": 27,
    "sambanova": 25,
    "anyscale": 23,
    "replicate": 21,
    "huggingface": 19,
    "github_copilot": 17,
    "cometapi": 15,
    "zai": 10,
    "zai_coding": 5,
    "other": 0,
}


def load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def get_model_context_limit(model: str) -> int:
    """Get the context limit for a model."""
    # Direct match
    if model in MODEL_CONTEXT_LIMITS:
        return MODEL_CONTEXT_LIMITS[model]

    # Partial match
    model_lower = model.lower()
    for known_model, limit in MODEL_CONTEXT_LIMITS.items():
        if known_model.lower() in model_lower or model_lower in known_model.lower():
            return limit

    # Check for cloud models (usually have high limits)
    if ":cloud" in model_lower:
        return 128000

    return DEFAULT_CONTEXT_LIMIT


def get_ollama_models() -> list[str]:
    """Return a list of local Ollama models."""
    try:
        result = subprocess.run(
            ["ollama", "list"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
            timeout=10,
        )
        models = []
        lines = result.stdout.strip().splitlines()
        for line in lines[1:]:  # Skip header
            parts = line.split()
            if parts and parts[0].upper() != "NAME":
                models.append(parts[0])
        return models
    except Exception as e:
        print(f"Warning: Failed to get Ollama models: {e}")
        return []


def get_ollama_embedding_models(all_models: list[str]) -> list[str]:
    """Filter for embedding-capable models."""
    keywords = ["embed", "embedding", "minilm", "bge", "nomic"]
    return [m for m in all_models if any(kw in m.lower() for kw in keywords)]


def check_api_key_exists(provider: str) -> bool:
    """Check if API key exists for a provider."""
    env_vars = [
        f"{provider.upper()}_API_KEY",
        f"{provider.upper().replace('_', '')}_API_KEY",
        f"API_KEY_{provider.upper()}",
    ]

    for var in env_vars:
        if os.environ.get(var):
            return True

    env_file = BASE_DIR / ".env"
    if env_file.exists():
        with open(env_file, "r") as f:
            content = f.read()
            for var in env_vars:
                if f"{var}=" in content:
                    for line in content.splitlines():
                        if line.startswith(f"{var}="):
                            value = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if value and value not in ("None", "NA", ""):
                                return True
    return False


def detect_providers() -> dict[str, dict[str, Any]]:
    """Detect all available providers and their models."""
    yaml_data = load_yaml(PROVIDERS_YAML)
    chat_providers = yaml_data.get("chat", {})

    detected = {}

    for provider_id, cfg in chat_providers.items():
        name = cfg.get("name", provider_id)
        api_base = cfg.get("kwargs", {}).get("api_base", PROVIDER_API_BASES.get(provider_id, ""))

        models = []
        embedding_models = []
        is_available = False

        if provider_id == "ollama":
            local_models = get_ollama_models()
            if local_models:
                models = local_models
                embedding_models = get_ollama_embedding_models(local_models)
                is_available = True
            else:
                models = KNOWN_MODELS.get(provider_id, [])
        else:
            has_key = check_api_key_exists(provider_id)
            models = KNOWN_MODELS.get(provider_id, [])
            embedding_models = KNOWN_EMBEDDING_MODELS.get(provider_id, [])
            free_providers = ["lm_studio", "huggingface", "a0_venice"]
            is_available = has_key or provider_id in free_providers

        rate_limits = PROVIDER_RATE_LIMITS.get(provider_id, {
            "requests": 60, "input": 50000, "output": 15000
        })

        detected[provider_id] = {
            "name": name,
            "api_base": api_base,
            "models": models,
            "embedding_models": embedding_models,
            "is_available": is_available,
            "rate_limits": rate_limits,
            "priority": PROVIDER_PRIORITY.get(provider_id, 0),
        }

    return detected


def select_best_high_context_model(detected_providers: dict) -> tuple[str, str, str, int]:
    """
    Select the best model with HIGHEST context limit for autonomous operation.
    PRIORITIZES: Ollama cloud models > Ollama local > Other free > Paid
    Returns: (provider, model, api_base, context_limit)
    """
    candidates = []

    for provider_id, info in detected_providers.items():
        if not info["is_available"] or not info["models"]:
            continue

        for model in info["models"]:
            context_limit = get_model_context_limit(model)
            priority = info["priority"]

            # BOOST Ollama cloud models significantly (free + high context)
            if provider_id == "ollama" and ":cloud" in model.lower():
                priority += 50  # Major boost for Ollama cloud

            # Boost other cloud models
            elif ":cloud" in model.lower():
                priority += 20

            # Boost Ollama local models
            elif provider_id == "ollama":
                priority += 10

            candidates.append({
                "provider": provider_id,
                "model": model,
                "api_base": info["api_base"],
                "context_limit": context_limit,
                "priority": priority,
                "score": priority * 1000 + context_limit * 0.5,  # Priority first, then context
            })

    if not candidates:
        return "ollama", "gemini-3-flash-preview:cloud", "http://localhost:11434", 1000000

    # Sort by score (priority first, then context)
    candidates.sort(key=lambda x: x["score"], reverse=True)
    best = candidates[0]

    return best["provider"], best["model"], best["api_base"], best["context_limit"]


def select_utility_model(detected_providers: dict) -> tuple[str, str, str]:
    """Select a fast, efficient utility model."""
    preferred = [
        ("ollama", ["phi3:mini", "llama3.2:latest", "gemma3:4b", "lfm2.5-thinking:1.2b"]),
        ("groq", ["llama-3.1-8b-instant", "gemma2-9b-it"]),
        ("openrouter", ["openai/gpt-4.1-mini", "google/gemini-2.0-flash-exp:free"]),
        ("openai", ["gpt-4.1-mini", "gpt-4.1-nano"]),
        ("google", ["gemini-2.0-flash", "gemini-1.5-flash"]),
        ("deepseek", ["deepseek-chat"]),
    ]

    for provider_id, models in preferred:
        if provider_id in detected_providers:
            info = detected_providers[provider_id]
            if info["is_available"] and info["models"]:
                for pref in models:
                    if pref in info["models"]:
                        return provider_id, pref, info["api_base"]
                return provider_id, info["models"][0], info["api_base"]

    return "openrouter", "openai/gpt-4.1-mini", ""


def select_browser_model(detected_providers: dict) -> tuple[str, str, str]:
    """Select a vision-capable model for browser agent."""
    vision_models = [
        ("openrouter", ["openai/gpt-4.1", "anthropic/claude-sonnet-4"]),
        ("openai", ["gpt-4o", "gpt-4.1"]),
        ("anthropic", ["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022"]),
        ("google", ["gemini-2.5-pro-preview-06-05", "gemini-2.0-flash"]),
        ("ollama", ["llava", "gemma3:latest", "gemma3:12b"]),
    ]

    for provider_id, models in vision_models:
        if provider_id in detected_providers:
            info = detected_providers[provider_id]
            if info["is_available"] and info["models"]:
                for pref in models:
                    for available in info["models"]:
                        if pref.lower() in available.lower():
                            return provider_id, available, info["api_base"]
                return provider_id, info["models"][0], info["api_base"]

    return "openrouter", "openai/gpt-4.1", ""


def select_embedding_model(detected_providers: dict) -> tuple[str, str, str]:
    """Select the best embedding model."""
    preferred = [
        ("huggingface", ["sentence-transformers/all-MiniLM-L6-v2"]),
        ("ollama", ["qwen3-embedding:8b", "nomic-embed-text", "embeddinggemma:300m"]),
        ("openai", ["text-embedding-3-small"]),
        ("google", ["text-embedding-004"]),
    ]

    for provider_id, models in preferred:
        if provider_id in detected_providers:
            info = detected_providers[provider_id]
            embeddings = info.get("embedding_models", [])
            if embeddings:
                for pref in models:
                    for available in embeddings:
                        if pref in available:
                            return provider_id, available, info["api_base"]
                return provider_id, embeddings[0], info["api_base"]

    return "huggingface", "sentence-transformers/all-MiniLM-L6-v2", ""


def create_fallback_order(detected_providers: dict) -> list[str]:
    """Create provider fallback order prioritizing high-context providers."""
    available = [
        (pid, info) for pid, info in detected_providers.items()
        if info["is_available"] and info["models"]
    ]

    # Calculate max context for each provider
    for pid, info in available:
        max_ctx = max(
            (get_model_context_limit(m) for m in info["models"]),
            default=DEFAULT_CONTEXT_LIMIT
        )
        info["max_context"] = max_ctx

    # Sort by: context limit (primary), then priority
    available.sort(key=lambda x: (x[1]["max_context"], x[1]["priority"]), reverse=True)

    return [pid for pid, _ in available]


def update_settings(detected_providers: dict):
    """Update settings with autonomous high-context configuration."""
    if SETTINGS_PATH.exists():
        settings = load_json(SETTINGS_PATH)
    else:
        settings = {}

    # Select best models
    chat_provider, chat_model, chat_base, chat_ctx = select_best_high_context_model(detected_providers)
    util_provider, util_model, util_base = select_utility_model(detected_providers)
    browser_provider, browser_model, browser_base = select_browser_model(detected_providers)
    embed_provider, embed_model, embed_base = select_embedding_model(detected_providers)

    # Get rate limits
    chat_limits = detected_providers.get(chat_provider, {}).get("rate_limits", {})
    util_limits = detected_providers.get(util_provider, {}).get("rate_limits", {})
    browser_limits = detected_providers.get(browser_provider, {}).get("rate_limits", {})

    # Chat model (highest context priority)
    settings["chat_model_provider"] = chat_provider
    settings["chat_model_name"] = chat_model
    settings["chat_model_api_base"] = chat_base
    settings["chat_model_ctx_length"] = chat_ctx
    settings["chat_model_rl_requests"] = chat_limits.get("requests", 60)
    settings["chat_model_rl_input"] = chat_limits.get("input", 50000)
    settings["chat_model_rl_output"] = chat_limits.get("output", 15000)

    # Utility model (fast)
    settings["util_model_provider"] = util_provider
    settings["util_model_name"] = util_model
    settings["util_model_api_base"] = util_base
    settings["util_model_ctx_length"] = get_model_context_limit(util_model)
    settings["util_model_rl_requests"] = util_limits.get("requests", 60)
    settings["util_model_rl_input"] = util_limits.get("input", 50000)
    settings["util_model_rl_output"] = util_limits.get("output", 15000)

    # Browser model (vision)
    settings["browser_model_provider"] = browser_provider
    settings["browser_model_name"] = browser_model
    settings["browser_model_api_base"] = browser_base
    settings["browser_model_rl_requests"] = browser_limits.get("requests", 60)
    settings["browser_model_rl_input"] = browser_limits.get("input", 50000)
    settings["browser_model_rl_output"] = browser_limits.get("output", 15000)

    # Embedding model
    settings["embed_model_provider"] = embed_provider
    settings["embed_model_name"] = embed_model
    settings["embed_model_api_base"] = embed_base

    # Provider models mapping
    settings["available_providers"] = list(detected_providers.keys())
    settings["provider_models"] = {
        pid: info["models"] for pid, info in detected_providers.items()
    }

    # Fallback order (critical for autonomous operation)
    settings["provider_fallback_order"] = create_fallback_order(detected_providers)

    # Enable autonomous features
    settings["autonomous_fallback_enabled"] = True
    settings["autonomous_retry_count"] = 3
    settings["autonomous_context_safety_margin"] = 0.8  # Use 80% of context to be safe

    # Default kwargs
    for key in ["chat_model_kwargs", "util_model_kwargs", "browser_model_kwargs", "embedding_model_kwargs"]:
        if key not in settings:
            settings[key] = {}

    save_json(SETTINGS_PATH, settings)
    return settings, chat_ctx


def print_config_summary(settings: dict, detected_providers: dict, chat_ctx: int):
    """Print configuration summary."""
    print("\n" + "=" * 70)
    print("AUTONOMOUS AUTO-CONFIGURATION SUMMARY")
    print("=" * 70)

    print("\n[Chat Model - HIGH CONTEXT PRIORITY]")
    print(f"  Provider:      {settings['chat_model_provider']}")
    print(f"  Model:         {settings['chat_model_name']}")
    print(f"  Context Limit: {chat_ctx:,} tokens")
    print(f"  API Base:      {settings['chat_model_api_base'] or '(default)'}")

    print("\n[Utility Model - FAST]")
    print(f"  Provider: {settings['util_model_provider']}")
    print(f"  Model:    {settings['util_model_name']}")
    print(f"  Context:  {get_model_context_limit(settings['util_model_name']):,} tokens")

    print("\n[Browser Model - VISION]")
    print(f"  Provider: {settings['browser_model_provider']}")
    print(f"  Model:    {settings['browser_model_name']}")

    print("\n[Embedding Model]")
    print(f"  Provider: {settings['embed_model_provider']}")
    print(f"  Model:    {settings['embed_model_name']}")

    print("\n[Autonomous Fallback Chain]")
    fallback = settings.get("provider_fallback_order", [])
    for i, provider in enumerate(fallback[:7], 1):
        info = detected_providers.get(provider, {})
        max_ctx = max(
            (get_model_context_limit(m) for m in info.get("models", [])),
            default=0
        )
        status = "AVAILABLE" if info.get("is_available") else "unavailable"
        print(f"  {i}. {provider:<15} (max {max_ctx:>10,} tokens) [{status}]")

    if len(fallback) > 7:
        print(f"  ... and {len(fallback) - 7} more providers")

    print("\n[Ollama Models Detected]")
    ollama_info = detected_providers.get("ollama", {})
    ollama_models = ollama_info.get("models", [])
    if ollama_models:
        cloud = [m for m in ollama_models if ":cloud" in m]
        local = [m for m in ollama_models if ":cloud" not in m]
        print(f"  Total: {len(ollama_models)} | Local: {len(local)} | Cloud: {len(cloud)}")

        # Show top high-context models
        sorted_models = sorted(
            ollama_models,
            key=lambda m: get_model_context_limit(m),
            reverse=True
        )[:5]
        print("  Top by context:")
        for m in sorted_models:
            print(f"    - {m} ({get_model_context_limit(m):,} tokens)")
    else:
        print("  None detected")

    print("\n[Autonomous Features]")
    print(f"  Fallback Enabled:  {settings.get('autonomous_fallback_enabled', False)}")
    print(f"  Retry Count:       {settings.get('autonomous_retry_count', 3)}")
    print(f"  Safety Margin:     {settings.get('autonomous_context_safety_margin', 0.8) * 100:.0f}%")

    print("\n" + "=" * 70)


def main():
    print("Starting AUTONOMOUS auto-configuration...")
    print("Prioritizing HIGH CONTEXT LIMIT models to prevent token errors...\n")

    detected = detect_providers()

    if not detected:
        print("No providers detected. Exiting.")
        return

    settings, chat_ctx = update_settings(detected)
    print_config_summary(settings, detected, chat_ctx)

    print("\nAuto-configuration completed. System is now AUTONOMOUS.")
    print("- Fallback chain will activate automatically on errors")
    print("- High-context models selected to prevent token limit issues")
    print("- No manual intervention required")


if __name__ == "__main__":
    main()
