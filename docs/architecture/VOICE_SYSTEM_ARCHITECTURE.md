# Voice System Architecture - Fusion Swarms

**Document Version:** 1.0  
**Date:** 2026-02-10  
**Author:** Agent-0 (Kimi Code CLI)  
**Status:** Implementation Phase

---

## Executive Summary

This document describes the dual-channel architecture for voice integration in Fusion Swarms, separating the traditional text-based chat system from a real-time full-duplex voice conversation system using NVIDIA Personaplex (Moshi).

---

## 1. Current System (Legacy) - SLOW

### Architecture
```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Voice     │────▶│  faster-     │────▶│    Text     │────▶│  Kimi/      │────▶│    xAI      │
│   Input     │     │  whisper     │     │   (STT)     │     │  Ollama     │     │    TTS      │
│             │     │  (Local)     │     │             │     │  (Cloud)    │     │  (Cloud)    │
└─────────────┘     └──────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                                                                                          │
                                                                                          ▼
                                                                                   ┌─────────────┐
                                                                                   │   Audio     │
                                                                                   │   Output    │
                                                                                   └─────────────┘
```

### Latency Breakdown
| Step | Component | Time |
|------|-----------|------|
| 1 | Audio Capture | 0-100ms |
| 2 | STT (faster-whisper) | 500-1500ms |
| 3 | Network (text to LLM) | 100-300ms |
| 4 | LLM Processing (Kimi) | 1000-5000ms |
| 5 | Network (text to TTS) | 100-200ms |
| 6 | TTS (xAI/Kokoro) | 300-800ms |
| **TOTAL** | | **2-8 seconds** |

### Problems
- Sequential processing creates compounding delays
- Cloud LLM dependency adds network latency
- Text generation interrupts conversation flow
- No interruption support (half-duplex)
- Users speak faster than system can respond

---

## 2. Target System (Personaplex) - INSTANT

### Architecture
```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              VOICE CHANNEL (Independent)                                    │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                             │
│   ┌─────────────┐                         WebSocket                          ┌─────────────┐│
│   │             │◀══════════════════════════════════════════════════════════▶│             ││
│   │   Browser   │                           80ms                              │   Moshi     ││
│   │   (Audio    │    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐   │   Server    ││
│   │    I/O)     │◀──▶│    Mimi     │◀──▶│    Moshi    │◀──▶│    7B AI    │   │   (Port     ││
│   │             │    │   Codec     │    │   Model     │    │   (Local)   │   │   8998)     ││
│   └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘   └─────────────┘│
│         │                                                                          │          │
│         │                                                                          │          │
│         ▼                                                                          ▼          │
│   ┌─────────────┐                                                          ┌─────────────┐    │
│   │  Microphone │                                                          │   Speaker   │    │
│   │   (Input)   │                                                          │   (Output)  │    │
│   └─────────────┘                                                          └─────────────┘    │
│                                                                                             │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              CHAT CHANNEL (Independent)                                     │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                             │
│   Text ──▶ Kimi/ollama ──▶ Text/Code/Actions                                                │
│                                                                                             │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Latency Breakdown
| Step | Component | Time |
|------|-----------|------|
| 1 | Audio Capture | 0-100ms |
| 2 | Mimi Codec Encode | 80ms |
| 3 | Moshi Processing | 160ms |
| 4 | Mimi Codec Decode | 80ms |
| 5 | Audio Playback | 0-100ms |
| **TOTAL** | | **~200ms** |

### Advantages
- Full-duplex: Can interrupt and be interrupted
- Local processing: No cloud dependency
- Direct voice-to-voice: No text bottleneck
- Real-time: Natural conversation flow
- GPU-accelerated: RTX 4090 fully utilized

---

## 3. Technical Specifications

### Moshi Server
- **Model**: Kyutai Moshika (female) or Moshiko (male)
- **Size**: 7B parameters
- **Quantization**: int8 (q8) for 16GB VRAM
- **VRAM Required**: ~7-8GB
- **Port**: 8998 (WebSocket)
- **Protocol**: WebSocket with binary audio frames
- **Sample Rate**: 24kHz
- **Frame Rate**: 12.5Hz (Mimi codec)

### Mimi Codec
- **Type**: Neural audio codec
- **Input**: 24kHz raw audio
- **Output**: 12.5Hz latent representation
- **Bandwidth**: 1.1 kbps
- **Latency**: 80ms (frame size)

### Browser Integration
- **Audio API**: Web Audio API + MediaRecorder
- **Transport**: WebSocket (native, no Socket.IO)
- **Format**: Opus-encoded WebM
- **Echo Cancellation**: WebRTC AEC3

---

## 4. Implementation Plan

### Phase 1: Moshi Server Setup (Current)
- [ ] Create model directory at `/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/`
- [ ] Download Moshika int8 model (~7GB)
- [ ] Install Moshi Python server
- [ ] Start server on port 8998
- [ ] Verify health endpoint

### Phase 2: WebSocket Bridge (Next)
- [ ] Create WebSocket proxy in Rust core
- [ ] Implement Mimi codec bindings
- [ ] Build audio streaming pipeline
- [ ] Test end-to-end latency

### Phase 3: UI Voice Mode (Future)
- [ ] Create "Voice Conversation" UI mode
- [ ] Implement audio visualization
- [ ] Add interruption handling
- [ ] Integrate with chat history

### Phase 4: Custom Model (Long-term)
- [ ] Train custom voice embeddings
- [ ] Fine-tune on domain-specific data
- [ ] Optimize for specific use cases

---

## 5. File Locations

### Models
```
/mnt/extradrive1_2/0_1_LLM_Models_Database/
└── moshi/
    ├── moshika-pytorch-q8/          # Female voice, 7GB
    │   ├── config.json
    │   ├── model.safetensors
    │   └── tokenizer.json
    └── voices/                       # Custom voice embeddings
        └── custom_voice.npz
```

### Code
```
/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/
├── rust_core/src/personaplex/        # Rust WebSocket client
├── python/voice/providers/           # Python provider bridge
└── webui/components/voice/           # UI components
```

---

## 6. Performance Targets

| Metric | Target | Current (Legacy) |
|--------|--------|------------------|
| End-to-end latency | <300ms | 2-8 seconds |
| Interruption response | <100ms | Not supported |
| Concurrent users | 1 (local) | 1 |
| GPU utilization | 50-80% | 10-20% |
| Audio quality | 24kHz/16-bit | 16kHz/16-bit |

---

## 7. Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Model download fails | Use resume-capable download (wget -c) |
| VRAM insufficient | Use q4 quantization (4GB instead of 7GB) |
| WebSocket connection drops | Auto-reconnect with exponential backoff |
| Audio feedback loop | Echo cancellation + push-to-talk option |
| Browser compatibility | Require Chrome/Edge (Web Audio API support) |

---

## 8. Success Criteria

- [ ] Voice-to-voice response <500ms consistently
- [ ] Can interrupt AI mid-sentence
- [ ] AI can interrupt user (barge-in detection)
- [ ] No text generation in voice mode
- [ ] Seamless switch between chat and voice modes

---

**Next Action:** Proceed with Phase 1 - Moshi Server Setup
