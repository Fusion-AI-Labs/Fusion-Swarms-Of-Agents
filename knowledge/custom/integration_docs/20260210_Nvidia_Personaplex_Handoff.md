# NVIDIA Personaplex Integration - Handoff Document

**Type:** Handoff  
**From:** Agent 0 (Fusion Swarms Supervisor)  
**To:** Next Agent (Implementation Specialist)  
**Date:** 2026-02-10  
**Status:** Ready for Implementation  

---

## Situation Overview

**MISSION:** Integrate NVIDIA Personaplex real-time speech-to-speech AI into Fusion Swarms as a speech provider.

**CURRENT STATE:**
- ✅ Repository analyzed (Nvidia_Personaplex)
- ✅ Master_Directive requirements understood
- ✅ Integration architecture designed
- ✅ TODO list created (91 tasks across 8 phases)
- ✅ Documentation structure established
- 🟡 Git push pending (large commit)
- 🔴 Implementation NOT started

**COMPLEXITY:** High (requires Rust conversion, WebSocket streaming, GPU integration)

---

## What Has Been Done

### 1. Repository Analysis
Cloned and analyzed https://github.com/SquareandCompass/Nvidia_Personaplex:

**Key Findings:**
- Moshi-based architecture (Kyutai) with 7B parameters
- Mimi neural audio codec (SEANet + Residual VQ)
- Python aiohttp WebSocket server
- 24kHz audio, 12.5Hz frame rate
- 10 pre-trained voice embeddings
- Full-duplex conversation support

**Technologies:**
- PyTorch 2.2-2.5, CUDA 12.4+
- React 18 frontend
- Opus audio codec
- WebSocket streaming

### 2. Master_Directive Compliance
Reviewed integration standards:

**MUST FOLLOW:**
- Provider adapter pattern (`python/providers/`)
- Auto-discovery via `@register_tts` / `@register_stt`
- Documentation header format (Type, Agent, Date, etc.)
- Never delete/modify existing Knowledgebase files
- Test coverage > 90%
- Rust for performance-critical paths

### 3. Architecture Design
Created integration plan with:
- System diagram showing Python ↔ Rust ↔ Moshi flow
- File structure for backend, Rust core, and frontend
- Phase breakdown (8 weeks total)
- Economic analysis (95% cost savings vs cloud)

### 4. TODO List Created
Comprehensive 91-item TODO across:
- Phase 1: Setup (5 tasks)
- Phase 2: Rust Core (20 tasks)
- Phase 3: Python Provider (15 tasks)
- Phase 4: Frontend (18 tasks)
- Phase 5: Configuration (8 tasks)
- Phase 6: Testing (20 tasks)
- Phase 7: Documentation (10 tasks)
- Phase 8: Integration (5 tasks)

---

## What Needs To Be Done

### Immediate Priorities (Next 3 Days)

1. **Start Rust Mimi Codec** (`rust_core/src/personaplex/mimi.rs`)
   - Audio encoder: PCM → Mimi tokens
   - Audio decoder: Mimi tokens → PCM
   - Unit tests for roundtrip
   - Target: < 50ms latency

2. **WebSocket Client** (`rust_core/src/personaplex/client.rs`)
   - Connect to Moshi server on port 8998
   - Handle Opus audio frames
   - Reconnection logic

3. **Python Provider Skeleton** (`python/voice/providers/nvidia_personaplex_provider.py`)
   - Class structure with decorators
   - Voice embeddings dictionary
   - Stub methods for all interfaces

### Critical Path

```
Rust Mimi Codec → WebSocket Client → Python Provider → UI Cards → Testing
     Day 1-2        Day 2-3          Day 4-5         Day 6-7    Day 8-14
```

---

## Key Files & Locations

### Documentation
| File | Path | Purpose |
|------|------|---------|
| Integration Plan | `knowledge/custom/integration_docs/20260210_Nvidia_Personaplex_Integration_Plan.md` | Architecture & strategy |
| Master TODO | `knowledge/custom/integration_docs/20260210_Nvidia_Personaplex_TODO.md` | 91-item task list |
| This Handoff | `knowledge/custom/integration_docs/20260210_Nvidia_Personaplex_Handoff.md` | Transition doc |

### Source Repository
| Location | Description |
|----------|-------------|
| `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/tmp/nvidia_personaplex/` | Cloned Personaplex repo |
| `moshi/models/` | Core model implementations |
| `moshi/server.py` | WebSocket server reference |
| `client/src/` | React frontend reference |

### Integration Points
| File | Line | Purpose |
|------|------|---------|
| `python/voice/providers/__init__.py` | Auto-discovery | Register new provider |
| `python/api/speech_providers_v1.py` | Routes | API endpoints |
| `custom-speech-store.js` | State | Global settings |

---

## Technical Notes

### Audio Pipeline
```
Microphone → PCM (48kHz) → Resample (24kHz) → Mimi Encode → Tokens
                                                            ↓
Speaker ← PCM (48kHz) ← Resample (24kHz) ← Mimi Decode ← Tokens
                                                            ↓
                                                    Moshi LM (7B)
```

### WebSocket Protocol
- Port: 8998 (configurable)
- Protocol: Opus-encoded audio frames
- Message types: 0x00 (handshake), 0x01 (audio), 0x02 (text)
- Full-duplex: Simultaneous TX/RX

### Voice Embeddings
Available voices (`.pt` files):
- NATF0-3: Natural Female (4 voices)
- NATM0-3: Natural Male (4 voices)
- VARF0-4: Variety Female (5 voices)
- VARM0-4: Variety Male (5 voices)

### GPU Requirements
- Minimum: RTX 3090 (24GB VRAM)
- Recommended: RTX 4090 (24GB VRAM)
- Alternative: CPU offloading (slower)

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| GPU OOM | High | Implement CPU offloading fallback |
| Rust complexity | Medium | Keep LM in Python, convert only audio pipeline |
| WebSocket drops | Medium | Auto-reconnect with backoff |
| Audio quality | Low | A/B test vs cloud providers |

---

## Testing Checklist

Before handoff to next phase:
- [ ] Mimi encode/decode roundtrip works
- [ ] WebSocket connects to Moshi server
- [ ] Provider class loads without errors
- [ ] Voice list populates in UI
- [ ] Health check returns OK

---

## Resources

### Documentation
- Personaplex README: `tmp/nvidia_personaplex/README.md`
- Moshi paper: https://kyutai.org/moshi
- Master_Directive: `knowledge/custom/main/architecture_and_infrastructure.md`

### Similar Implementations
- xAI Provider: `python/voice/providers/xai_provider.py` (dual TTS+STT)
- Deepgram: `python/voice/providers/deepgram_tts_provider.py` (streaming)

### Support
- Creator: SquareandCompass
- GPU issues: Check `nvidia-smi` output
- Rust issues: Check `cargo test` output

---

## Handoff Checklist

- [x] Repository cloned and analyzed
- [x] Architecture designed
- [x] TODO list created
- [x] Documentation written
- [ ] Implementation started
- [ ] Tests passing
- [ ] UI functional
- [ ] Ready for merge

**Status:** READY FOR IMPLEMENTATION

---

## Next Agent Instructions

1. **Read This Document** - Understand the scope
2. **Review TODO List** - Pick tasks from Phase 1 & 2
3. **Start with Rust Mimi** - `rust_core/src/personaplex/mimi.rs`
4. **Test Early** - Run tests after each component
5. **Document Progress** - Update TODO with [x] marks
6. **Ask Questions** - Use this doc for context

**Success Criteria:**
- Rust audio pipeline working
- WebSocket client connected
- Provider registered in UI
- Tests passing

**Estimated Time:** 2-3 weeks for full integration

---

*Document follows Master_Directive formatting standards.*  
*Ready for next agent to begin implementation.*
