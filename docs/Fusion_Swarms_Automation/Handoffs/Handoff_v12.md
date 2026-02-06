# Handoff v12 — Grok TTS: NOT YET WORKING IN BROWSER (2026-02-05)

**Previous:** v11 (Speech Provider System — 29 providers, backend + API + frontend)
**Status: INCOMPLETE. Grok TTS does NOT play in the browser yet. Code changes were made but NEVER browser-tested.**

---

## HONEST STATUS

- Backend API (`/api/speech/providers/xai/synthesize/json`) returns valid WAV audio — verified via curl + `aplay`
- Audio played through system speakers via `aplay` command — confirmed audible
- **BROWSER PLAYBACK: NEVER TESTED. NEVER VERIFIED. MAY NOT WORK.**
- The user has NEVER heard Grok speak through the browser
- Code changes below are UNTESTED in actual browser context

---

## What Was Found (Root Cause Analysis)

TWO separate speech systems exist in the frontend — disconnected from each other:

1. **`speech-store.js`** (Alpine store `speech`) — triggered by socket events when agent responds — calls backend API `/api/speech/providers/xai/synthesize/json` — backend part works, browser playback UNTESTED
2. **`custom-speech-store.js`** (Alpine store `customSpeech`) — used by Settings "Test TTS" button — was trying **direct browser WebSocket** to `wss://api.x.ai/v1/realtime` with API key that is EMPTY in browser (stored server-side only) — guaranteed to fail silently, falls back to Kokoro which is not installed

---

## Code Changes Made (UNTESTED IN BROWSER)

### Change 1: `webui/components/chat/speech/speech-store.js`
- TTS chain changed from `[tryKokoro, tryXai, tryBrowser]` to `[tryXai, tryBrowser]`
- Kokoro removed. Grok is first.
- Body key fixed: `output_format: "wav"` → `format: "wav"` in `speakWithProvider()`
- xAI failure cache reduced from 60s to 10s

### Change 2: `webui/components/custom/speech/custom-speech-store.js`
- `speakXAI()` rewritten: no longer uses direct browser WebSocket
- Now calls `fetchApi('/api/speech/providers/xai/synthesize/json')` (goes through backend)
- Added `playWavAudio()` — creates `new Audio()` with `data:audio/wav;base64,` src
- Dead code: still imports `XAIVoiceAgent` at top — unused now, needs cleanup

### Change 3: `webui/components/settings/speech/speech-settings.html`
- Test button text changed to "Test Grok TTS"
- Forces `userHasInteracted = true` before calling speak

### Change 4: `python/api/speech_providers_v1.py`
- All POST routes had `await request.get_json()` — Flask's `get_json()` is sync, NOT a coroutine
- `await` on a dict caused TypeError → 500 Internal Server Error on every POST
- Fixed to `request.get_json(silent=True) or {}`

### Change 5: `webui/components/settings/settings-dashboard.html`
- Added `import { store as speechProviders } from "/components/settings/speech/providers/provider-store.js";`
- Added `<x-component path="settings/speech/providers/providers-dashboard.html">` in SPEECH tab

---

## What Backend Returns (VERIFIED via curl)

```
GET  /api/speech/providers                     → 17 TTS + 14 STT listed (200 OK)
GET  /api/speech/providers/xai/health          → {"ok": true, latency_ms: ~400-1400ms}
POST /api/speech/providers/xai/synthesize/json → {"success": true, "audio": "<base64>", "size_bytes": 292844, "latency_ms": 2266}
```

WAV file: 24kHz, mono, 16-bit PCM, RIFF header valid, plays via `aplay`

---

## WHAT NEXT AGENT MUST DO (THIS IS THE ACTUAL WORK)

### 1. VERIFY BROWSER PLAYBACK — THIS WAS NEVER DONE
- Open http://localhost:9009 in Chrome
- Open DevTools Console (F12)
- Click anywhere on the page first (unlocks autoplay)
- Go to Settings → Speech tab → click "Test Grok TTS" button
- Watch console for these logs:
  - `[CustomSpeech] >>> GROK TTS via backend API <<<` — means it hit the backend
  - `[CustomSpeech] Grok response: true XXXXX bytes XXXX ms` — means backend returned audio
  - `[CustomSpeech] >>> AUDIO PLAYING <<<` — means browser is playing
- If NO logs appear: the store isn't initialized or the button isn't wired correctly
- If logs appear but no sound: browser autoplay policy or audio element issue

### 2. IF BROWSER TEST WORKS — verify agent response TTS
- Send a message to an agent
- Watch console for:
  - `[TTS] Socket received finished message, calling speakMessages`
  - `[TTS] >>> SPEAKING response #X: "..."`
  - `[TTS] >>> GROK TTS SPEAKING <<<`
  - `[TTS] >>> GROK SUCCESS <<<`
  - `[TTS] >>> AUDIO PLAYING >>>` (from playAudio)

### 3. IF BROWSER TEST FAILS — possible issues to check:
- `globalThis.fetchApi` not defined yet when customSpeech loads (race condition)
- CSRF token not available for `/api/speech/providers/*` routes (these routes are NOT csrf-protected, but fetchApi sends token anyway — should be harmless)
- `new Audio('data:audio/wav;base64,...')` may fail on very large base64 strings (~400KB+)
- Browser may block `audio.play()` if no user gesture detected
- `XAIVoiceAgent` import at top of custom-speech-store.js may throw if xai-websocket.js has errors, blocking the entire module

### 4. Clean up dead imports
- `custom-speech-store.js` line 8: `import { XAIVoiceAgent } from "./xai-websocket.js"` — no longer used
- Also imports `ElevenLabsClient`, `OpenAITTSClient`, `DeepgramSTTClient` — check if these files exist

---

## Pipeline Architecture (for reference)

### Agent response → audio (speech-store.js path):
```
Socket log_update (finished=true) → index.js speakMessages()
  → speechStore.speakStream(id, content, true)
  → _speak(chunk) → chain: [tryXai, tryBrowser]
  → tryXai() → speakWithProvider("xai", text, "Ara")
    → globalThis.fetchApi('/api/speech/providers/xai/synthesize/json', POST {text, voice, format})
    → Backend xai_provider.py: WebSocket to wss://api.x.ai/v1/realtime → PCM → WAV
    → Returns {success, audio (base64), size_bytes, latency_ms}
  → playAudio(base64) → new Audio('data:audio/wav;base64,...').play()
```

### Settings test button (custom-speech-store.js path):
```
Alpine.store('customSpeech').speak(text)
  → speakXAI(text) [REWRITTEN to use backend API]
  → globalThis.fetchApi('/api/speech/providers/xai/synthesize/json', POST)
  → playWavAudio(base64) → new Audio('data:audio/wav;base64,...').play()
```

---

## Files Modified

| File | What Changed |
|------|-------------|
| `webui/components/chat/speech/speech-store.js` | Chain → [xAI, Browser], format key fix, cache 10s |
| `webui/components/custom/speech/custom-speech-store.js` | speakXAI rewritten to use backend API |
| `webui/components/settings/speech/speech-settings.html` | Test button → "Test Grok TTS" |
| `python/api/speech_providers_v1.py` | Fixed `await request.get_json()` crash |
| `webui/components/settings/settings-dashboard.html` | Added provider store import + dashboard component |

---

## Environment
- Server: `python run_ui.py` on port 9009
- XAI_API_KEY in `.env` (server-side only)
- Python 3.14, venv `.venv/`, pip via `.venv/bin/python -m pip`
- Ollama at `/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/models`
- numpy < 2, faiss-cpu, no aiohttp, Yarn only, books only in `Archived_Of_Creations_GOD_Agents/`

---

**Handoff chain:** v1 → v2 → v3 → v4 → v5 → v6 → v7 → v8 → v9 → v10 → v11 → **v12**
