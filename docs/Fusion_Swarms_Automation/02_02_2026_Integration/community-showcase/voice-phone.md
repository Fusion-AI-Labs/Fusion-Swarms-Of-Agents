# Voice & Phone

Voice interfaces, phone integrations, and telephony automation.

---

## Telegram Voice Notes (papla.media)

Wraps papla.media TTS and sends results as Telegram voice notes (no annoying autoplay).

**Use Case:** Hands-free responses, accessibility, discretion  
**Format:** OGG Opus voice messages  
**Integration:** papla.media TTS + Telegram Bot API

**Install:**
```bash
fusion skill install papla-voice-notes
```

---

## Fusion Bridge

Vapi voice assistant ↔ Fusion HTTP bridge. Near real-time phone calls with your agent.

**Architecture:**
- Vapi handles telephony
- WebSocket to Fusion Gateway
- Bi-directional audio streaming
- LLM processing in real-time

**Use Cases:**
- Customer service automation
- Personal AI assistant on phone
- Appointment scheduling

---

## OpenRouter Transcription

Multi-lingual audio transcription via OpenRouter (Gemini, etc).

**Features:**
- 100+ languages supported
- Speaker diarization
- Timestamp generation
- Real-time streaming option

**Install:** Available on FusionHub

---

## Related Documentation

- [Knowledge & Memory](./knowledge-memory.md)
- [Home & Hardware](./home-hardware.md)
- [Infrastructure & Deployment](./infrastructure-deployment.md)
