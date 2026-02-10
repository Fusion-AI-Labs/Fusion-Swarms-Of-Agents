# Voice & Speech System — Complete Knowledge

This document describes the Fusion Swarms voice/speech subsystem. Updated 2026-02-07.

## Overview

The voice system provides full bidirectional speech capabilities: text-to-speech (TTS) for agent voice output and speech-to-text (STT) for voice input. It supports 30 providers spanning local (GPU-accelerated) and cloud services, with automatic provider discovery and health monitoring.

## Architecture

### Directory Structure
```
python/voice/
├── __init__.py        # Module initialization
├── tts.py             # TTS orchestration and provider routing
├── stt.py             # STT orchestration and provider routing
├── wake_word.py       # Wake word detection for hands-free activation
├── webrtc.py          # WebRTC real-time audio communication
├── realtime.py        # Real-time audio streaming
├── screen.py          # Screen capture for vision integration
├── camera.py          # Camera input for vision
├── location.py        # Location services
├── notifications.py   # Push notification system
└── providers/         # 30 speech provider adapters
    ├── __init__.py    # Auto-discovery registry
    ├── kokoro_provider.py
    ├── openai_tts_provider.py
    ├── openai_stt_provider.py
    ├── elevenlabs_provider.py
    ├── azure_tts_provider.py
    ├── azure_stt_provider.py
    ├── google_tts_provider.py
    ├── google_stt_provider.py
    ├── aws_polly_provider.py
    ├── aws_transcribe_provider.py
    ├── piper_provider.py
    ├── coqui_provider.py
    ├── marytts_provider.py
    ├── festival_provider.py
    ├── deepgram_tts_provider.py
    ├── deepgram_stt_provider.py
    ├── playht_provider.py
    ├── resemble_provider.py
    ├── wellsaid_provider.py
    ├── murf_provider.py
    ├── xai_provider.py
    ├── faster_whisper_provider.py
    ├── whisper_local.py
    ├── assemblyai_provider.py
    ├── rev_ai_provider.py
    ├── speechmatics_provider.py
    ├── nvidia_riva.py
    ├── vosk_provider.py
    └── kaldi_provider.py
```

### Provider Auto-Discovery
The `python/voice/providers/__init__.py` module auto-discovers all provider files in the directory. Each provider registers itself as either TTS, STT, or both. Functions:
- `ensure_discovered()` — Scan and register all providers
- `list_tts_providers()` — Return all registered TTS providers
- `list_stt_providers()` — Return all registered STT providers
- `get_tts_provider(id)` — Get specific TTS provider
- `get_stt_provider(id)` — Get specific STT provider
- `reset_provider(id)` — Reset provider state

## TTS Providers (16)

### Local Providers (No API key needed)
| Provider | File | GPU | Features |
|----------|------|-----|----------|
| **Kokoro** | kokoro_provider.py | Optional | 22+ voice profiles, American/British accents, fast inference |
| **Piper** | piper_provider.py | No | ONNX-based, very fast, offline |
| **Coqui** | coqui_provider.py | Optional | Open-source neural TTS, voice cloning |
| **MaryTTS** | marytts_provider.py | No | Java-based, multilingual, SSML support |
| **Festival** | festival_provider.py | No | Lightweight classic TTS, Unix standard |

### Cloud Providers
| Provider | File | Features |
|----------|------|----------|
| **OpenAI TTS** | openai_tts_provider.py | High quality, alloy/echo/fable/onyx/nova/shimmer voices |
| **ElevenLabs** | elevenlabs_provider.py | Ultra-realistic, voice cloning, multilingual |
| **Azure TTS** | azure_tts_provider.py | 400+ voices, SSML, neural voices |
| **Google TTS** | google_tts_provider.py | Wide language coverage, WaveNet voices |
| **AWS Polly** | aws_polly_provider.py | Neural voices, streaming, SSML |
| **Deepgram TTS** | deepgram_tts_provider.py | Real-time streaming TTS |
| **Play.ht** | playht_provider.py | AI voice generation platform |
| **Resemble** | resemble_provider.py | Voice cloning + generation |
| **WellSaid** | wellsaid_provider.py | Studio-quality professional voices |
| **Murf** | murf_provider.py | Professional voiceover AI |
| **xAI** | xai_provider.py | Grok-powered speech synthesis |

## STT Providers (10)

### Local Providers
| Provider | File | GPU | Features |
|----------|------|-----|----------|
| **Faster Whisper** | faster_whisper_provider.py | Yes (CUDA) | CTranslate2 engine, ultra-fast GPU-accelerated |
| **Whisper Local** | whisper_local.py | Optional | OpenAI Whisper model running locally |

### Cloud Providers
| Provider | File | Features |
|----------|------|----------|
| **OpenAI STT** | openai_stt_provider.py | Whisper API, reliable |
| **Azure STT** | azure_stt_provider.py | Real-time + batch, speaker diarization |
| **Google STT** | google_stt_provider.py | Wide language support, streaming |
| **AWS Transcribe** | aws_transcribe_provider.py | Streaming transcription, custom vocabulary |
| **Deepgram STT** | deepgram_stt_provider.py | Fast real-time, speaker diarization |
| **AssemblyAI** | assemblyai_provider.py | Speaker diarization, sentiment analysis, summarization |
| **Rev.ai** | rev_ai_provider.py | Human-quality transcription accuracy |
| **Speechmatics** | speechmatics_provider.py | Enterprise-grade, 50+ languages |

## Combined/Specialized (3)

| Provider | File | Features |
|----------|------|----------|
| **NVIDIA Riva** | nvidia_riva.py | Full pipeline (TTS + STT + NLU), GPU-accelerated |
| **Vosk** | vosk_provider.py | Offline, lightweight, 20+ languages, works on Raspberry Pi |
| **Kaldi** | kaldi_provider.py | Research-grade ASR toolkit, customizable |

## Default Configuration
- **Default TTS**: Kokoro (local, no API key, fast)
- **Default STT**: Faster Whisper (local GPU, CTranslate2)
- **Fallback TTS**: Festival (always available on Linux)
- **Kokoro voice profiles**: 22+ profiles including af_heart, af_sky, am_adam, bf_emma, bm_george, etc.

## API Endpoints
- `GET /api/voice/status` — All voice subsystem status
- `POST /api/voice/wake-word/start|stop` — Wake word control
- `POST /api/voice/transcribe` — STT
- `POST /api/voice/synthesize` — TTS
- `GET /api/speech/providers` — List all providers
- `GET /api/speech/providers/tts|stt` — List by type
- `GET /api/speech/providers/<id>/health` — Health check
- `POST /api/speech/providers/<id>/synthesize|transcribe` — Use specific provider

## Legacy Integration
- `python/helpers/kokoro_tts.py` — Direct Kokoro TTS helper (22+ voice profiles with accent metadata)
- `python/api/synthesize.py` — Legacy synthesis endpoint
- `python/api/transcribe.py` — Legacy transcription endpoint
