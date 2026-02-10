# Fusion Swarms Of Agents — Provider & Model Knowledge

This document describes all LLM and voice/speech providers available to Fusion Swarms. Updated 2026-02-07.

## Provider Architecture
Fusion Swarms uses LiteLLM as the abstraction layer to connect to 35+ LLM providers. Providers are configured in `conf/model_providers.yaml` and managed via the Providers dashboard. Voice/speech providers are in `python/voice/providers/` with auto-discovery.

## LLM Providers (35+)

### Tier 1 — Primary Providers
| Provider | Models | Strengths |
|----------|--------|-----------|
| **Anthropic** | Claude 4.5 Sonnet, Claude 4.6 Opus, Claude 4.5 Haiku | Long context, reasoning, code |
| **OpenAI** | GPT-5, GPT-5.1-Codex, GPT-4.1, GPT-4o | General purpose, function calling |
| **Google** | Gemini 3 Pro, Gemini 2.5 Pro/Flash | Multimodal, large context |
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
| **Ollama** | Local models (Llama 3, Mistral, Phi-3, Qwen) | Local, private, free |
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
| **HuggingFace** | sentence-transformers/all-MiniLM-L6-v2 | Default embeddings (384-dim) |
| **OpenAI** | text-embedding-3-small | High quality embeddings |
| **Voyage** | voyage-3 | Retrieval-optimized |
| **Cohere** | embed-v3 | Multilingual embeddings |

## Voice/Speech Providers (30)

### TTS (Text-to-Speech) — 16 Providers
| Provider | File | Type | Strengths |
|----------|------|------|-----------|
| **Kokoro** | kokoro_provider.py | Local | Fast, 22+ voice profiles (American/British accents), no API key needed |
| **OpenAI TTS** | openai_tts_provider.py | Cloud | High quality, multiple voices |
| **ElevenLabs** | elevenlabs_provider.py | Cloud | Ultra-realistic, voice cloning |
| **Azure TTS** | azure_tts_provider.py | Cloud | 400+ voices, SSML support |
| **Google TTS** | google_tts_provider.py | Cloud | Wide language support |
| **AWS Polly** | aws_polly_provider.py | Cloud | Neural voices, streaming |
| **Piper** | piper_provider.py | Local | Fast offline TTS |
| **Coqui** | coqui_provider.py | Local | Open-source neural TTS |
| **MaryTTS** | marytts_provider.py | Local | Java-based multilingual TTS |
| **Festival** | festival_provider.py | Local | Lightweight classic TTS |
| **Deepgram TTS** | deepgram_tts_provider.py | Cloud | Real-time streaming TTS |
| **Play.ht** | playht_provider.py | Cloud | AI voice generation |
| **Resemble** | resemble_provider.py | Cloud | Voice cloning + generation |
| **WellSaid** | wellsaid_provider.py | Cloud | Studio-quality voices |
| **Murf** | murf_provider.py | Cloud | Professional voiceover AI |
| **xAI** | xai_provider.py | Cloud | Grok-powered speech |

### STT (Speech-to-Text) — 10 Providers
| Provider | File | Type | Strengths |
|----------|------|------|-----------|
| **Faster Whisper** | faster_whisper_provider.py | Local GPU | Ultra-fast GPU-accelerated transcription, CTranslate2 |
| **Whisper Local** | whisper_local.py | Local | OpenAI Whisper running locally |
| **OpenAI STT** | openai_stt_provider.py | Cloud | Whisper API |
| **Azure STT** | azure_stt_provider.py | Cloud | Real-time + batch transcription |
| **Google STT** | google_stt_provider.py | Cloud | Wide language support |
| **AWS Transcribe** | aws_transcribe_provider.py | Cloud | Streaming transcription |
| **Deepgram STT** | deepgram_stt_provider.py | Cloud | Fast real-time transcription |
| **AssemblyAI** | assemblyai_provider.py | Cloud | Speaker diarization, sentiment |
| **Rev.ai** | rev_ai_provider.py | Cloud | Human-quality transcription |
| **Speechmatics** | speechmatics_provider.py | Cloud | Enterprise-grade accuracy |

### Combined/Specialized — 3 Providers
| Provider | File | Type | Strengths |
|----------|------|------|-----------|
| **NVIDIA Riva** | nvidia_riva.py | Local GPU | Full pipeline (TTS + STT + NLU) |
| **Vosk** | vosk_provider.py | Local | Offline, lightweight, 20+ languages |
| **Kaldi** | kaldi_provider.py | Local | Research-grade ASR toolkit |

### Voice System Components
| Component | File | Purpose |
|-----------|------|---------|
| Wake Word | python/voice/wake_word.py | Keyword detection for hands-free activation |
| STT Manager | python/voice/stt.py | Speech-to-text orchestration |
| TTS Manager | python/voice/tts.py | Text-to-speech orchestration |
| WebRTC | python/voice/webrtc.py | Real-time communication protocol |
| Screen Capture | python/voice/screen.py | Screen capture for vision |
| Camera | python/voice/camera.py | Camera input for vision |
| Location | python/voice/location.py | Location services |
| Notifications | python/voice/notifications.py | Push notifications |
| Realtime | python/voice/realtime.py | Real-time audio streaming |

## How Providers Are Used
1. **Chat model** — Main conversational LLM (configured in settings)
2. **Utility model** — Background tasks (memory query prep, filtering, summarization)
3. **Embedding model** — Vector embeddings for memory and knowledge (default: all-MiniLM-L6-v2)
4. **Browser model** — Vision-capable model for browser automation
5. **Swarm workers** — Any provider can be used as a swarm worker via MCP bridge
6. **TTS provider** — Text-to-speech for voice output (default: Kokoro local)
7. **STT provider** — Speech-to-text for voice input (default: Faster Whisper GPU)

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
- CLI Monitor daemon ranks providers by performance and reliability
