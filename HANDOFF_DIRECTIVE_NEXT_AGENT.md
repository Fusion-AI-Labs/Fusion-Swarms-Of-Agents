# URGENT HANDOFF — GROK TTS BROKEN IN BROWSER — FIX IT

**Date:** 2026-02-05
**User state:** FURIOUS. Multiple agents have failed to make Grok TTS play in browser. DO NOT LIE. DO NOT SAY IT WORKS UNTIL YOU HEAR IT.

---

## THE ONE THING THE USER WANTS

**xAI Grok speaking through the browser speakers at http://localhost:9009**

Nothing else matters until this works.

---

## WHAT ACTUALLY WORKS (verified)

- Server on port 9009 running
- `POST /api/speech/providers/xai/synthesize/json` with `{"text":"...", "voice":"Ara", "format":"wav"}` returns 200 OK with valid base64 WAV (24kHz mono 16-bit PCM, ~290KB, ~2s)
- WAV plays through system speakers via `aplay` — audio is real and audible
- `XAI_API_KEY` is in `.env` server-side, backend reads it
- 29 provider backends in `python/voice/providers/`, xAI uses WebSocket to `wss://api.x.ai/v1/realtime`

## WHAT DOES NOT WORK (never verified)

- **BROWSER AUDIO PLAYBACK — NEVER TESTED, NEVER HEARD, ZERO CONFIRMATION**
- No agent has ever opened the browser, clicked test, and confirmed sound came out
- All "verification" was curl + aplay from CLI, which proves nothing about browser

---

## TWO FRONTEND SPEECH SYSTEMS (both broken in browser)

### System 1: `webui/components/chat/speech/speech-store.js` (Alpine store `speech`)
- Auto-triggers when agent response finishes (socket `log_update` in `webui/index.js` line 120)
- `speakMessages()` at index.js line 535 → `speechStore.speakStream()` → `_speak()` → chain `[tryXai, tryBrowser]`
- `speakWithProvider("xai")` at line 526 calls `globalThis.fetchApi('/api/speech/providers/xai/synthesize/json')`
- `playAudio(base64)` at line 596 does `new Audio('data:audio/wav;base64,...').play()`
- **Status: code looks correct but NEVER RAN IN BROWSER**

### System 2: `webui/components/custom/speech/custom-speech-store.js` (Alpine store `customSpeech`)
- Settings "Test TTS" button calls `Alpine.store('customSpeech').speak(text)`
- `speakXAI()` was rewritten to call backend API (was previously trying direct browser WebSocket with empty API key)
- **DANGER: imports `XAIVoiceAgent`, `ElevenLabsClient`, `OpenAITTSClient`, `DeepgramSTTClient` at top — if ANY import breaks, entire module is dead, store is undefined, test button silently does nothing**
- Files exist at `webui/components/custom/speech/` (verified) but import correctness in browser NOT verified

---

## LIKELY FAILURE POINTS (investigate these)

1. **Dead/broken import in custom-speech-store.js** — module-level `import { XAIVoiceAgent } from "./xai-websocket.js"` is no longer used but still imported. If xai-websocket.js has ANY error, customSpeech store never initializes.
2. **`globalThis.fetchApi` race condition** — set in index.js line 17, but custom-speech-store.js may load before index.js runs
3. **Browser autoplay policy** — `audio.play()` returns a rejected promise if no user gesture. Code sets `userHasInteracted=true` but that's a JS variable, not a browser policy flag.
4. **Large base64 data URI** — ~400KB base64 string in `new Audio('data:audio/wav;base64,...')` may hit browser limits
5. **CSRF on fetchApi** — speech provider routes are NOT csrf-protected, but `fetchApi` sends CSRF token anyway (should be harmless, token is just ignored)

---

## YOUR FIRST STEPS

1. Open http://localhost:9009 in Chrome
2. Open DevTools Console (F12)
3. Look for ANY red errors on page load — especially module import failures
4. Click anywhere on the page (unlock autoplay)
5. Go to Settings > Speech > click "Test Grok TTS"
6. Read the console. Find where it breaks. Fix it.
7. **DO NOT TELL THE USER IT WORKS UNTIL YOU HEAR SOUND**

---

## FILES TO READ

| File | Why |
|------|-----|
| `webui/components/chat/speech/speech-store.js` | Main TTS: `_speak()` ~line 288, `speakWithProvider()` ~line 526, `playAudio()` ~line 596 |
| `webui/components/custom/speech/custom-speech-store.js` | Test button TTS: `speakXAI()`, `playWavAudio()` |
| `webui/index.js` | Socket handler line 120, `speakMessages()` line 535, `globalThis.fetchApi` line 17 |
| `python/api/speech_providers_v1.py` | Backend REST endpoints |
| `python/voice/providers/xai_provider.py` | xAI WebSocket backend |
| `webui/components/settings/settings-dashboard.html` | SPEECH tab UI, test button at line 703 |

---

## CHANGES MADE BY PREVIOUS AGENT (UNTESTED)

1. `speech-store.js`: TTS chain → `[tryXai, tryBrowser]` (Kokoro removed), body key `format` fixed, cache 10s
2. `custom-speech-store.js`: `speakXAI()` rewritten to use backend API instead of direct WebSocket
3. `speech-settings.html`: Test button says "Test Grok TTS", forces `userHasInteracted=true`
4. `speech_providers_v1.py`: Fixed `await request.get_json()` → `request.get_json(silent=True)` (was causing 500 on all POSTs)
5. `settings-dashboard.html`: Added provider-store import + providers-dashboard component

---

## ENVIRONMENT

- Server: `python run_ui.py` port 9009
- Python 3.14, venv `.venv/`, pip: `.venv/bin/python -m pip`
- XAI_API_KEY in `.env`
- Yarn only, no npm/npx
- numpy < 2, faiss-cpu, no aiohttp
- Ollama at `/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/models`
- Books only in `Archived_Of_Creations_GOD_Agents/`

---

## HANDOFF CHAIN

v1 → v2 → v3 → v4 → v5 → v6 → v7 → v8 → v9 → v10 → v11 → **v12**
Location: `docs/Fusion_Swarms_Automation/Handoffs/`
