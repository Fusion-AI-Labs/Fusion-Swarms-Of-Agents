# HANDOFF DIRECTIVE - NEXT AGENT

## USER'S STATE
**EXTREMELY FRUSTRATED** - Voice/TTS system not working after multiple attempts
**Last Request**: Create SPEECH tab in Settings Dashboard with working inline UI
**Current Status**: SPEECH tab button exists in code but not appearing in browser

---

## WHAT THE USER ORIGINALLY WANTED

1. **Auto-TTS after mic input** - When user clicks mic, speaks, gets response, audio should auto-play
2. **Custom isolated speech card** in right sidebar - separate from other systems
3. **xAI Grok as DEFAULT TTS/STT provider** - Primary provider, others as fallback
4. **xAI Grok Voice Agent API** integration (WebSocket realtime)
5. **Fallback providers**: Kokoro (local), ElevenLabs, OpenAI
6. **SPEECH tab in Settings Dashboard** with inline UI
7. **4x3 grid layout** with header logo (headphones + mic)

---

## WHAT WAS DONE

### Files Created:
1. `webui/components/custom/speech/custom-speech-store.js` - Main speech store
2. `webui/components/custom/speech/custom-speech-card.html` - Right sidebar card
3. `webui/components/custom/speech/xai-websocket.js` - xAI Voice Agent WebSocket client
4. `webui/components/custom/speech/elevenlabs-client.js` - ElevenLabs TTS
5. `webui/components/custom/speech/openai-tts-client.js` - OpenAI TTS
6. `webui/components/custom/speech/deepgram-stt-client.js` - Deepgram STT
7. `webui/components/settings/speech/speech-settings-tab.html` - Settings tab UI

### Modified Files:
1. `webui/index.js` - Added imports for custom speech store
2. `webui/components/sidebar/right-sidebar.html` - Added custom speech card include
3. `webui/components/settings/settings-dashboard.html` - Added SPEECH tab button

---

## WHAT IS BROKEN / NOT WORKING

### 1. SPEECH Tab Not Visible in Browser
- **Code exists** in `settings-dashboard.html` line 139-142
- Button IS in the HTML file
- **But not rendering in browser** - likely cache issue or Alpine.js error
- User did hard refresh multiple times, still not showing

### 2. Auto-TTS After Mic Not Working
- `markMicUsed()` is called when mic clicked
- `shouldAutoPlay()` checks preferences.speech
- `speakMessages()` has logic but may not be triggering
- Socket listener in custom-speech-card.html may not be connecting

### 3. xAI Grok Voice Agent Implementation
- Created WebSocket client but NOT FULLY TESTED
- May have connection/auth issues with xAI API
- PCM audio playback may not work correctly
- **xAI requires API key** - user needs to add theirs

### 4. Provider Isolation Issues
- TTS provider switching logic added but UNTESTED
- API keys not wired to backend storage properly
- Voice selection UIs created but may not save settings

### 5. Settings Integration Broken
- `settings-dash-store.js` may not have `speechConfig` object
- Save/load functions for speech settings not implemented
- API keys not persisting

---

## WHAT NEEDS TO BE FIXED

### Priority 1: Make SPEECH Tab Visible
```bash
# Check if file is being served
curl http://localhost:9009/components/settings/settings-dashboard.html | grep SPEECH

# If grep finds it, it's a browser cache issue
# If not, server may be caching or file not saved properly
```

**Potential fixes:**
- Add cache-busting query param: `settings-dashboard.html?v=999`
- Check if Alpine.js has errors in console (F12)
- Verify `activeCategory` initialization includes 'speech'

### Priority 2: Fix Auto-TTS
- Debug `shouldAutoPlay()` - check if `preferences.speech` is true
- Verify socket.io connection in custom speech card
- Add console.log to trace execution flow
- Test if `speak()` method is being called

### Priority 3: Fix Settings Save/Load
- Add `speechConfig` to settings-dash-store.js if missing
- Implement `saveSpeechSettings()` function
- **SET xAI AS DEFAULT TTS PROVIDER (not Kokoro)**
- **SET xAI AS DEFAULT STT PROVIDER (not whisper)**
- Ensure API keys persist to backend
- Load speech settings on init

### Priority 4: Test Each TTS Provider
- **xAI Grok (DEFAULT)** - needs valid API key, WebSocket connection test
- Kokoro (local) - fallback if xAI fails
- ElevenLabs - fallback option
- OpenAI - fallback option

---

## CURRENT FILE STATE

### Auto-model selector:
- **DISABLED** at: `python/extensions/message_loop_prompts_after/_74_auto_model_selector.py.disabled`
- This was causing rate limit errors

### Models (all set to kimi-k2.5):
- Chat: moonshot/kimi-k2.5
- Util: moonshot/kimi-k2.5
- Browser: moonshot/kimi-k2.5

### Speech Settings:
- TTS Provider selector: **xAI (should be default, not kokoro)**
- STT Provider: **xAI (should be default, not whisper)**
- API Keys: empty (need user to fill in xAI API key)
- xAI Voice: Ara (default)

---

## USER'S REQUIREMENTS (NOT FULLY MET)

1. ✅ Auto-TTS toggle wired to left sidebar - DONE but not working
2. ✅ Custom speech card created - DONE but not fully functional
3. ❌ **xAI as DEFAULT provider** - NOT DONE (currently Kokoro is default)
4. ⚠️ xAI Grok integration - PARTIAL (WebSocket created but untested)
5. ❌ SPEECH tab visible - NOT WORKING (code exists but not rendering)
6. ⚠️ 4x3 grid layout - DONE but SPEECH tab not visible to see it

---

## TECHNICAL DEBT / MESS CREATED

1. **Cache version chaos** - Multiple ?v=1, ?v=2, ?v=3, ?v=4 added inconsistently
2. **Half-implemented features** - UI exists but backend integration incomplete
3. **Untested code** - xAI WebSocket, provider switching, settings save/load
4. **Console errors likely** - From Alpine.js x-show conditions on missing data

---

## RECOMMENDED APPROACH FOR NEXT AGENT

1. **Debug visibility** - Fix why SPEECH tab not showing FIRST
2. **SET xAI AS DEFAULT** - Change default TTS/STT provider to xAI (not Kokoro)
3. **Test xAI integration** - Get xAI Voice Agent WebSocket working
4. **Fall back testing** - Test Kokoro, ElevenLabs, OpenAI as fallbacks
5. **Use browser console** - Check for Alpine.js errors
6. **Clean up** - Standardize cache busting versions

---

## USER'S API KEYS NEEDED

User needs to provide:
- xAI API key (for Grok Voice Agent)
- ElevenLabs API key
- OpenAI API key

These are NOT stored in the system yet.

---

## FILES TO CHECK FIRST

1. `webui/components/settings/settings-dashboard.html` - Line 139-142 (SPEECH tab button)
2. Browser console (F12) - Check for JavaScript errors
3. `webui/js/dashboard-nav-store.js` - May need speech category added
4. `webui/components/settings/settings-dash-store.js` - Check for speechConfig

---

## HONEST ASSESSMENT

The code structure exists but:
- Integration between frontend and backend is incomplete
- Settings persistence not implemented
- Browser caching issues preventing UI updates
- Complex multi-provider architecture created before basics worked
- xAI WebSocket implementation theoretical/untested

**User is rightfully frustrated** - lots of files created but core functionality not working.

---

## NEXT AGENT: START HERE

1. Check browser console for errors
2. Verify SPEECH tab HTML is being served
3. Fix visibility issue FIRST
4. Then test basic TTS with Kokoro
5. Then add other providers one by one
6. Implement settings save/load properly

**DO NOT** create more files until existing ones work.

---

END OF HANDOFF
