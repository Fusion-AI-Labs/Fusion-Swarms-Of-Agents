# Fusion Swarms Of Agents — Provider & Model Knowledge

This document describes all LLM providers available to Fusion Swarms and how to use them.

## Provider Architecture
Fusion Swarms uses LiteLLM as the abstraction layer to connect to 40+ LLM providers. Providers are configured in `conf/model_providers.yaml` and managed via the Providers dashboard.

## Available Providers (40+)

### Tier 1 — Primary Providers
| Provider | Models | Strengths |
|----------|--------|-----------|
| **Anthropic** | Claude 3 Opus, Sonnet, Haiku | Long context, reasoning, code |
| **OpenAI** | GPT-4, GPT-4 Turbo, GPT-3.5 Turbo | General purpose, function calling |
| **Google** | Gemini Pro, Flash, Ultra | Multimodal, large context |
| **Moonshot/Kimi** | Kimi K2.5, K2-Turbo | 256K context, Chinese/English |

### Tier 2 — High Performance
| Provider | Models | Strengths |
|----------|--------|-----------|
| **Groq** | Llama, Mixtral (LPU) | Ultra-fast inference |
| **Mistral** | Large, Medium, Small | European AI, multilingual |
| **DeepSeek** | V3, Coder | Strong coding, reasoning |
| **Cohere** | Command R, Embed | RAG, embeddings |
| **xAI** | Grok | Real-time knowledge |

### Tier 3 — Aggregators & Platforms
| Provider | Models | Strengths |
|----------|--------|-----------|
| **OpenRouter** | 100+ models | Unified API to all providers |
| **Together AI** | Llama, Mixtral, SDXL | Fast open-source inference |
| **Azure** | OpenAI models on Azure | Enterprise SLA |
| **AWS Bedrock** | Multi-provider | Managed foundation models |
| **NVIDIA NIM** | GPU-optimized | High throughput |

### Tier 4 — Specialized
| Provider | Models | Strengths |
|----------|--------|-----------|
| **Ollama** | Local models (Llama 3, Mistral, Phi-3) | Local, private, free |
| **LM Studio** | Local models | Desktop UI, local server |
| **Perplexity** | Sonar | Search-augmented generation |
| **HuggingFace** | Thousands of open models | Research, specialized |
| **Cerebras** | Wafer-scale models | Ultra-fast throughput |
| **Venice.ai** | Uncensored open models | Privacy-first |

### Tier 5 — Regional & Niche
| Provider | Models | Strengths |
|----------|--------|-----------|
| **Qwen/Alibaba** | Qwen models | Chinese, coding |
| **Tencent Hunyuan** | Hunyuan models | Chinese, multimodal |
| **Yi/01.AI** | Yi models | Bilingual Chinese-English |
| **Upstage** | Solar models | Korean, document AI |
| **Meta** | Llama 3, Code Llama | Direct Meta API |
| **Sambanova** | RDU-powered | High throughput |
| **Databricks** | DBRX | Analytics + AI |

### Embedding Providers
| Provider | Model | Use |
|----------|-------|-----|
| **HuggingFace** | sentence-transformers/all-MiniLM-L6-v2 | Default embeddings |
| **OpenAI** | text-embedding-3-small | High quality embeddings |
| **Voyage** | voyage-3 | Retrieval-optimized |
| **Cohere** | embed-v3 | Multilingual embeddings |

## How Providers Are Used
1. **Chat model** — Main conversational LLM (configured in settings)
2. **Utility model** — Background tasks (memory query prep, filtering, summarization)
3. **Embedding model** — Vector embeddings for memory and knowledge
4. **Browser model** — Vision-capable model for browser automation
5. **Swarm workers** — Any provider can be used as a swarm worker via MCP bridge

## MCP Provider Bridge
The MCP Hub exposes all configured providers as MCP tools, allowing:
- Dynamic model discovery
- Cross-provider routing
- Failover chains
- Cost tracking per provider
- Rate limiting per provider

## Provider Health Monitoring
- Health checks run periodically on all configured providers
- Circuit breaker pattern prevents cascading failures
- Automatic failover to backup providers
- Cost tracking and budget enforcement via tier system
