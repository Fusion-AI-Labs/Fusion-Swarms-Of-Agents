# Custom Voice System Development Plan

**Project:** Fusion Swarms - Custom Personaplex Implementation  
**Version:** 1.0  
**Date:** 2026-02-10  
**Phase:** Planning → Implementation

---

## Overview

This document outlines the complete plan for building a custom real-time voice conversation system based on the Moshi/Personaplex architecture, tailored specifically for Fusion Swarms requirements.

---

## Phase 1: Foundation (Week 1-2)

### 1.1 Moshi Server Deployment
**Goal:** Get the baseline Moshi server running locally

**Tasks:**
- [ ] Create directory structure at `/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/`
- [ ] Download Moshika (female) int8 model from HuggingFace
  - Source: `kyutai/moshika-pytorch-q8`
  - Size: ~7GB
  - Files: model.safetensors, config.json, tokenizer.json
- [ ] Install Moshi Python dependencies
  - `pip install moshi` (PyTorch backend)
  - `pip install rustymimi` (Mimi codec)
- [ ] Start server: `python -m moshi.server --port 8998`
- [ ] Verify WebSocket endpoint: `ws://localhost:8998/api/chat`
- [ ] Test with command-line client: `python -m moshi.client`

**Success Criteria:**
- Server starts without errors
- Can connect via WebSocket
- Basic voice conversation works

---

### 1.2 Audio Pipeline Verification
**Goal:** Ensure audio I/O works correctly

**Tasks:**
- [ ] Test microphone capture (24kHz, 16-bit)
- [ ] Test speaker output
- [ ] Verify Opus encoding/decoding
- [ ] Check echo cancellation
- [ ] Measure round-trip latency

**Tools:**
- `arecord` / `aplay` for testing
- Browser Web Audio API test page
- Python sounddevice library

---

## Phase 2: Integration (Week 3-4)

### 2.1 Rust WebSocket Client
**Goal:** Build native WebSocket client in Rust core

**Tasks:**
- [ ] Add `tokio-tungstenite` dependency
- [ ] Implement WebSocket connection manager
- [ ] Create audio frame protocol handler
- [ ] Build Mimi codec integration
- [ ] Implement reconnection logic

**Files to Modify:**
```
rust_core/src/personaplex/
├── client.rs          # WebSocket client
├── audio.rs           # Audio pipeline
├── stream.rs          # Streaming state machine
└── websocket.rs       # NEW: WebSocket implementation
```

**Key Features:**
- Async WebSocket with tokio
- Binary audio frame handling
- Automatic reconnection
- Heartbeat/ping management

---

### 2.2 Python Bridge Layer
**Goal:** Connect Rust client to Python provider system

**Tasks:**
- [ ] Implement PyO3 bindings for WebSocket client
- [ ] Create audio streaming interface
- [ ] Handle start/stop voice session
- [ ] Manage voice embeddings
- [ ] Expose health check endpoints

**Files to Modify:**
```
python/voice/providers/nvidia_personaplex_provider.py
```

**Interface:**
```python
class PersonaplexVoiceChannel:
    async def start_session(self, voice_id: str) -> str
    async def send_audio(self, audio_bytes: bytes)
    async def receive_audio(self) -> AsyncIterator[bytes]
    async def interrupt(self)
    async def end_session(self)
```

---

## Phase 3: UI Development (Week 5-6)

### 3.1 Voice Mode Interface
**Goal:** Create dedicated voice conversation UI

**Tasks:**
- [ ] Design "Voice Mode" toggle/button
- [ ] Create audio visualization (waveform)
- [ ] Implement mute/unmute
- [ ] Add interruption button
- [ ] Show connection status
- [ ] Display latency metrics

**Components:**
```
webui/components/voice/
├── voice-mode-button.html      # Toggle voice/chat
├── voice-conversation.html     # Main voice UI
├── audio-visualizer.html       # Waveform display
├── voice-status.html           # Connection info
└── voice-settings.html         # Voice configuration
```

---

### 3.2 Web Audio Integration
**Goal:** Browser-native audio streaming

**Tasks:**
- [ ] Initialize Web Audio API context
- [ ] Create microphone input stream
- [ ] Implement audio worklet for processing
- [ ] Connect to WebSocket
- [ ] Handle audio playback
- [ ] Manage audio buffer

**Key Technologies:**
- Web Audio API
- MediaDevices.getUserMedia()
- AudioWorkletNode
- WebSocket (binary)

---

## Phase 4: Custom Training (Week 7-10)

### 4.1 Voice Embeddings
**Goal:** Create custom voice profiles

**Tasks:**
- [ ] Record 1-2 hours of clean speech
- [ ] Extract voice embeddings using Mimi
- [ ] Create voice conditioning vectors
- [ ] Test voice cloning quality
- [ ] Fine-tune for specific characteristics

**Location:**
```
/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/voices/
├── custom_voice_1.npz
├── custom_voice_2.npz
└── voice_manifest.json
```

---

### 4.2 Domain Adaptation
**Goal:** Fine-tune model for specific use cases

**Tasks:**
- [ ] Prepare domain-specific training data
- [ ] Set up fine-tuning pipeline
- [ ] Train LoRA adapters (low-rank)
- [ ] Evaluate on test scenarios
- [ ] Deploy fine-tuned model

**Training Data Format:**
```json
{
  "conversations": [
    {
      "input_audio": "path/to/input.wav",
      "output_audio": "path/to/output.wav",
      "context": "domain-specific-context"
    }
  ]
}
```

---

## Phase 5: Optimization (Week 11-12)

### 5.1 Performance Tuning
**Goal:** Achieve <200ms latency consistently

**Tasks:**
- [ ] Profile audio pipeline
- [ ] Optimize WebSocket frame size
- [ ] Reduce buffer sizes
- [ ] Implement zero-copy audio
- [ ] Tune GPU batch sizes
- [ ] Profile memory usage

**Target Metrics:**
- Latency: <200ms (p95)
- CPU usage: <20%
- GPU usage: 60-80%
- Memory: <12GB total

---

### 5.2 Edge Cases
**Goal:** Handle real-world scenarios

**Tasks:**
- [ ] Background noise suppression
- [ ] VAD (Voice Activity Detection) tuning
- [ ] Handle network interruptions
- [ ] Browser tab switching
- [ ] Multiple microphone support
- [ ] Bluetooth audio devices

---

## Technical Stack

### Backend
| Component | Technology | Purpose |
|-----------|------------|---------|
| Moshi Server | PyTorch | 7B voice model |
| Mimi Codec | Rust/Python | Audio codec |
| WebSocket | tokio-tungstenite | Real-time transport |
| Audio Processing | Web Audio API | Browser audio |

### Frontend
| Component | Technology | Purpose |
|-----------|------------|---------|
| Framework | Alpine.js | UI state |
| Audio | Web Audio API | Capture/playback |
| Transport | Native WebSocket | Binary streaming |
| Visualization | Canvas API | Waveform display |

### Infrastructure
| Component | Specification |
|-----------|---------------|
| GPU | RTX 4090 Laptop (16GB) |
| RAM | 32GB+ recommended |
| Storage | SSD for model (7GB) |
| Network | Localhost (no cloud) |

---

## Milestones

| Week | Milestone | Deliverable |
|------|-----------|-------------|
| 2 | Foundation | Moshi server running |
| 4 | Integration | Rust WebSocket client working |
| 6 | UI | Voice mode interface functional |
| 8 | Voice Cloning | Custom voice embeddings |
| 10 | Training | Fine-tuned domain model |
| 12 | Optimization | <200ms latency achieved |

---

## Risk Assessment

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Model download fails | High | Medium | Resume download, mirror sources |
| VRAM insufficient | High | Low | Use q4 quantization |
| WebSocket unstable | Medium | Medium | Reconnect logic, fallback |
| Audio quality poor | Medium | Low | Tune Mimi, noise suppression |
| Browser compatibility | Low | Low | Require modern Chrome/Edge |

---

## Budget

| Item | Cost | Notes |
|------|------|-------|
| Moshi Model | Free | Open source (CC-BY 4.0) |
| GPU Usage | $0 | Local RTX 4090 |
| Development Time | 12 weeks | 1 developer |
| Cloud Services | $0 | Fully local |

---

## Success Metrics

- ✅ End-to-end latency <300ms (p95)
- ✅ Can interrupt AI within 100ms
- ✅ AI responds to interruptions
- ✅ 24kHz audio quality
- ✅ No cloud dependency
- ✅ Works offline

---

**Ready to proceed with Phase 1?**
