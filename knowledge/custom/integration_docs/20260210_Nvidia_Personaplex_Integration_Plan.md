# NVIDIA Personaplex Integration Plan

**Type:** Integration Plan  
**Agent:** Agent 0 (Fusion Swarms Supervisor)  
**Date Created:** 2026-02-10  
**Version:** 1.0  
**Status:** In Progress  

---

## Executive Summary

**Objective:** Integrate NVIDIA Personaplex (real-time speech-to-speech AI) into Fusion Swarms as a speech provider, enabling:
- Full-duplex voice conversations with AI agents
- Voice-controlled persona/prompt switching
- Real-time TTS + STT via WebSocket streaming
- Rust-based high-performance implementation

**Source Repository:** https://github.com/SquareandCompass/Nvidia_Personaplex

**Architecture:** Moshi-based (Kyutai), 7B parameters, 24kHz audio, 12.5Hz frame rate

---

## Phase 1: Repository Analysis ✅ COMPLETE

### Personaplex Architecture

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Core Model** | Moshi LM (32-layer transformer) | Text + audio token generation |
| **Audio Codec** | Mimi (SEANet + RVQ) | Neural audio encoding/decoding |
| **Server** | Python aiohttp WebSocket | Real-time inference endpoint |
| **Frontend** | React + TypeScript | Voice conversation UI |
| **Deployment** | Docker + CUDA | Containerized GPU inference |

---

## Phase 2: Integration Architecture

### System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    FUSION SWARMS + PERSONAPLEX                    │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐      WebSocket      ┌──────────────────────┐  │
│  │   WebUI      │ ◄──────────────────► │  Personaplex Rust   │  │
│  │  Speech Tab  │    (Audio Stream)   │     Service         │  │
│  └──────────────┘                      │  (Port 8998)        │  │
│         │                              └──────────────────────┘  │
│         ▼                                        │               │
│  ┌──────────────┐                      ┌──────────────────────┐  │
│  │  customSpeech│                      │   Moshi LM (7B)      │  │
│  │    Store     │                      │   + Mimi Codec       │  │
│  └──────────────┘                      │   + CUDA Runtime     │  │
│                                         └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Files to Create

### Backend (Python)
- `python/voice/providers/nvidia_personaplex_provider.py`
- `python/api/personaplex_v1.py`

### Rust Core
- `rust_core/src/personaplex/mod.rs`
- `rust_core/src/personaplex/websocket.rs`
- `rust_core/src/personaplex/audio.rs`
- `rust_core/src/personaplex/mimi.rs`

### Frontend
- `webui/components/settings/speech/providers/nvidia-personaplex-tts.html`
- `webui/components/settings/speech/providers/nvidia-personaplex-stt.html`

---

## Implementation Phases

| Phase | Duration | Deliverables |
|-------|----------|--------------|
| **Week 1** | Days 1-7 | Rust Mimi codec, WebSocket client |
| **Week 2** | Days 8-14 | Full-duplex streaming, UI cards |
| **Week 3** | Days 15-21 | Persona control, integration tests |
| **Week 4** | Days 22-28 | Performance tuning, handoff |

---

## Economic Analysis

| Provider | Type | Cost per 1M chars |
|----------|------|-------------------|
| OpenAI TTS | Cloud | $15.00 |
| ElevenLabs | Cloud | $20.00 |
| **Personaplex** | **Local GPU** | **~$0.50** |

**Savings:** ~95% vs cloud providers

---

## Next Steps

1. Create detailed TODO list
2. Implement Rust Mimi codec wrapper
3. WebSocket client for Moshi server
4. Python provider class
5. UI components
6. Integration testing
7. Documentation
8. Handoff
