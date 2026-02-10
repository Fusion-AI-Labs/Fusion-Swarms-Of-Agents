# Handoff v13 — Grok TTS + Performance + GPU (2026-02-06)

**Previous:** v12 (Grok TTS not playing in browser)
**Status: PARTIALLY WORKING. Manual speaker button works. Auto-TTS on response does NOT fire. Performance improvements made but lag persists.**

---

## WHAT WORKS (PROVEN BY USER)

1. **Backend TTS API** — `/api/speech/providers/xai/synthesize/json` returns valid WAV audio (verified via curl + aplay + browser test page)
2. **`globalThis.playGrokTTS(text)`** — User confirmed hearing Grok voice from both:
   - Standalone test page (`webui/audio-test.html`)
   - Browser console on main page: `playGrokTTS("Hello")`
3. **Speaker button on messages** — Click the speaker icon on any message → Grok speaks it (uses `playGrokTTS`)
4. **Speaker icon visibility** — Always visible at 50% opacity, full opacity on hover
5. **Speech toggle in sidebar** — Toggles `$store.preferences.speech` which controls auto-TTS
6. **faster-whisper installed** — CTranslate2 engine, CUDA + float16, tested at 121ms transcription time

## WHAT DOES NOT WORK (CRITICAL ISSUES)

### Issue 1: Auto-TTS Never Fires After Agent Response
**Symptom:** User speaks into mic, agent processes and text appears, but NO voice plays back.
**Root cause:** The socket `log_update` handler's trigger condition never matches.

**History of attempts:**
- **Attempt 1 (v12):** Checked `log.kvps?.finished === true` — NEVER fires. The backend `response.py:after_execution()` sets `finished=True` only if `log_item_response` exists in `loop_data.params_temporary`. The `_20_live_response.py` extension creates this. The condition should work in theory but console shows ZERO `[TTS] Response finished` log entries.
- **Attempt 2 (v13 current):** Changed to detect `progress_active` going from `true` → `false`. Code at `index.js:165-185` tracks `_lastResponseContent` and `_wasProgressActive`. When progress goes inactive after a response was received, it should trigger TTS. **This code may work but was never tested by the user due to browser caching old JS.**

**The browser caching problem:**
- All JS files were being served from browser cache without cache-bust versions
- Added `?v=7` to: `index.js`, `preferences-store.js`, `welcome-store.js`
- User reported "no change still the same" — possibly didn't hard-refresh (Ctrl+Shift+R), or server wasn't restarted

**NEXT STEPS TO DEBUG:**
1. Hard refresh browser (Ctrl+Shift+R) or open in incognito/private window
2. Restart the server: kill PID and `python run_ui.py --port=9009`
3. Open browser console (F12) and look for these log entries:
   - `[WS] log_update: response ...` — confirms socket receives response events
   - `[TTS] Agent finished — speechToggle=...` — confirms the progress transition detected
   - `[GrokTTS] Speaking: "..."` — confirms TTS was triggered
   - `[GrokTTS] >>> PLAYING <<<` — confirms audio played
4. If `[TTS] Agent finished` never appears, the `progress_active` transition isn't happening as expected. Fallback approach: add a simple timer-based check — if a response was received and no new log_update for 3 seconds, assume agent is done and play TTS.

### Issue 2: Speech Toggle Defaults to OFF
**Symptom:** Speaker toggle in sidebar starts OFF. User has to click it to hear voice.
**Root cause:** Browser caching old `preferences-store.js` without the forced-ON code.

**What was done:**
- `preferences-store.js` init() changed to: `this._speech = true; localStorage.setItem("speech", "true");` (line 65-67)
- Cache bust `?v=7` added to all 3 import locations (index.js, messages.js, preferences-panel.html)

**NEXT STEPS:**
1. Hard refresh or incognito window
2. Check console for `[Speech Store]` log entries
3. In console, verify: `Alpine.store('preferences').speech` should be `true`

### Issue 3: Response Lag (~1:20)
**Symptom:** User speaks into mic, text takes 1:20 to appear. Same model is fast on other projects.
**User confirmed:** "it dont have to do with the model" — kimi-k2.5 is fast on other projects on the same system.

**What was done (settings changes in `tmp/settings.json`):**
- `memory_recall_query_prep`: `true` → `false` (eliminates extra utility LLM call, saves ~8-15s)
- `chat_model_ctx_history`: `1.0` → `0.5` (sends 50% less history = smaller prompt = faster)
- `litellm_global_kwargs.timeout`: `60` → `30` (faster failure on retries)
- `litellm_global_kwargs.stream_timeout`: `120` → `60`
- Memory recall pipeline timeout: `15s` → `8s`
- FAISS search timeout: `10s` → `5s` each
- Recall wait timeout: `5s` → `2s`

**Performance journal shows model latencies vary wildly:**
```
openai/kimi-k2.5  — 27s, 59s, 10s, 24s (via moonshot/litellm)
ollama/kimi-k2.5:cloud — 6.7s (via Ollama cloud proxy)
```
The `openai/kimi-k2.5` (moonshot direct) is inconsistent. The Ollama cloud variant is faster.

**Current model settings (tmp/settings.json):**
```
chat_model_provider: "ollama"
chat_model_name: "kimi-k2.5:cloud"
util_model_provider: "moonshot"
util_model_name: "kimi-k2.5"
```

**NEXT STEPS:**
1. Check if the settings changes took effect (requires server restart)
2. Consider switching util_model to Ollama cloud too (moonshot direct is slower)
3. Consider switching to `kimi-k2-turbo-preview` for utility model (faster for query tasks)
4. Profile where the time goes: STT → extensions → LLM → streaming

### Issue 4: Splash Screen Hammering Server
**Symptom:** Flask process at 85% CPU, 2GB RAM, server.log grew to 763MB
**Root cause:** Welcome screen animation loads 145 PNG frames at 24fps = 24 HTTP requests/second nonstop through Flask dev server.

**What was done:**
- `welcome-store.js`: Reduced to 12fps, animation now stops when welcome screen hides (clearInterval)
- `updateVisibility()`: Clears animation interval when transitioning to hidden
- `server.log`: Truncated from 763MB to 0
- Cache bust `?v=7` added

**NEXT STEPS:**
1. Verify CPU drops after server restart + page reload
2. Long-term: Convert PNG sequence to a single video/gif or CSS sprite sheet

---

## FILES MODIFIED IN THIS SESSION (v13)

### Frontend (webui/)
| File | Change |
|------|--------|
| `index.html` | `index.js` → `index.js?v=7` cache bust |
| `index.js` | Added `_lastResponseContent` + `_wasProgressActive` tracking; progress-based TTS trigger; `preferences-store.js?v=7` cache bust |
| `js/messages.js` | `preferences-store.js?v=7` cache bust |
| `components/sidebar/bottom/preferences/preferences-store.js` | Force `_speech = true` on every init, ignore localStorage |
| `components/sidebar/bottom/preferences/preferences-panel.html` | `preferences-store.js?v=7` cache bust |
| `components/welcome/welcome-store.js` | 12fps animation, clearInterval on hide |
| `components/welcome/welcome-screen.html` | `welcome-store.js?v=7` cache bust |
| `components/messages/action-buttons/simple-action-buttons.css` | Always show buttons at 50% opacity |
| `components/messages/action-buttons/simple-action-buttons.js` | Speaker button uses `playGrokTTS` |

### Backend (python/)
| File | Change |
|------|--------|
| `python/helpers/whisper.py` | Rewritten: faster-whisper as primary (CUDA + float16), standard whisper fallback. Forced `language="en"` |
| `python/extensions/message_loop_prompts_after/_50_recall_memories.py` | Pipeline timeout 15s→8s, FAISS timeout 10s→5s |
| `python/extensions/message_loop_prompts_after/_91_recall_wait.py` | Wait timeout 5s→2s |

### Config
| File | Change |
|------|--------|
| `tmp/settings.json` | `memory_recall_query_prep: false`, `chat_model_ctx_history: 0.5`, `litellm timeout: 30/60` |
| `logs/server.log` | Truncated from 763MB to 0 |

### Installed
| Package | Purpose |
|---------|---------|
| `faster-whisper 1.2.1` | 4x faster STT via CTranslate2 engine |
| `ctranslate2 4.7.1` | Backend for faster-whisper |
| `av 16.1.0` | Audio/video processing for faster-whisper |

---

## GPU STATUS

**Hardware:** NVIDIA GeForce RTX 4090 Laptop GPU, 16GB VRAM
**CUDA:** Available in PyTorch (torch.cuda.is_available() = True)

| Component | GPU Status |
|-----------|-----------|
| Embedding (sentence-transformers) | Auto-detects CUDA (`models.py:780-787`) |
| faster-whisper STT | CUDA + float16 (tested: 121ms transcription) |
| Standard whisper STT | CUDA + fp16 (fallback only) |
| FAISS | CPU-only (faiss-cpu installed, not faiss-gpu) |
| Model inference (kimi-k2.5) | Remote cloud GPU (not local) |

---

## ARCHITECTURE REFERENCE

### TTS Flow (How voice SHOULD work)
```
User speaks → Mic records → Browser sends audio to /transcribe
→ faster-whisper (GPU, 121ms) → Returns text
→ Text sent as message to /message API
→ Agent processes (extensions + LLM call)
→ Socket emits log_update events with type="response" + content
→ index.js tracks _lastResponseContent
→ When progress_active goes true→false: playGrokTTS(content)
→ playGrokTTS calls /api/speech/providers/xai/synthesize/json
→ Backend calls xAI WebSocket (wss://api.x.ai/v1/realtime)
→ Returns base64 WAV → Browser plays via Blob URL + new Audio()
```

### Key Files
- **`webui/index.html:41-75`** — Standalone `playGrokTTS` function (loads before index.js)
- **`webui/index.js:21-59`** — Module-level `playGrokTTS` (overwrites the standalone one)
- **`webui/index.js:118-189`** — Socket `log_update` handler with auto-TTS trigger
- **`webui/index.js:580-631`** — `speakMessages()` poll-based TTS (DISABLED when socket active, line 573)
- **`webui/components/sidebar/bottom/preferences/preferences-store.js`** — Speech toggle (ON by default)
- **`python/helpers/whisper.py`** — STT engine (faster-whisper primary, standard whisper fallback)
- **`python/tools/response.py:17-19`** — Sets `finished=True` on response log item
- **`python/extensions/response_stream/_20_live_response.py:29-35`** — Creates `log_item_response` in loop_data
- **`python/helpers/log.py:249-332`** — `_update_item()` emits socket `log_update` events
- **`python/api/speech_providers_v1.py`** — Backend TTS API (xAI synthesize endpoint)

### API Keys (in .env)
- `XAI_API_KEY` — Line 26 (for Grok TTS)
- `OLLAMA_API_KEY` — Line 18 (for cloud models)
- `KIMI_API_KEY` — Line 23 (for Moonshot direct)
- `OPENAI_API_KEY` — Line 12

---

## RESTART CHECKLIST

After picking this up again:

1. **Kill the old server:** `kill 471503` (or whatever PID)
2. **Start fresh:** `cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents && python run_ui.py --port=9009`
3. **Hard refresh browser:** Ctrl+Shift+R on http://localhost:9009
4. **Open console (F12)** and check for:
   - `faster-whisper available` in server terminal (confirms new STT engine)
   - `[GrokTTS]` entries in browser console (confirms TTS attempts)
   - `[TTS] Agent finished` in browser console (confirms auto-TTS trigger)
5. **Test manual TTS:** In browser console: `playGrokTTS("Testing one two three")`
6. **Test auto-TTS:** Speak into mic, wait for response, check if voice plays

---

## IF AUTO-TTS STILL DOESN'T FIRE

The progress_active approach may not work if:
- The backend doesn't send `progress_active: false` in the last log_update
- Or the transition happens before the response content arrives

**Fallback approach (implement if needed):**
Replace the progress-based detection with a debounce timer:
```javascript
// In the socket log_update handler, after tracking response content:
if (log.type === "response" && log.content) {
  _lastResponseContent = log.content;
  // Debounce: play TTS 3 seconds after the last response update
  clearTimeout(globalThis._ttsDebounceTimer);
  globalThis._ttsDebounceTimer = setTimeout(() => {
    if (_lastResponseContent && globalThis.playGrokTTS) {
      const speechOn = window.Alpine?.store("preferences")?.speech !== false;
      if (speechOn) {
        const text = _lastResponseContent;
        _lastResponseContent = "";
        globalThis.playGrokTTS(text);
      }
    }
  }, 3000);
}
```
This fires TTS 3 seconds after the last response chunk arrives (response streaming stops = agent done).

---

## PRIORITY ORDER FOR NEXT SESSION

1. **CRITICAL:** Get auto-TTS working (voice plays after agent responds)
2. **CRITICAL:** Speech toggle defaults to ON (verify cache bust works)
3. **HIGH:** Reduce response lag (currently ~1:20, target <30s)
4. **MEDIUM:** Verify faster-whisper is being used (check server logs)
5. **LOW:** Optimize splash screen (convert to video/gif)
6. **LOW:** Install faiss-gpu for faster memory search
