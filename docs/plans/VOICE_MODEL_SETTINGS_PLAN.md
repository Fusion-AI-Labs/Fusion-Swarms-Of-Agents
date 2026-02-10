# Voice Chat Model Settings Implementation Plan

**Objective:** Add independent voice model configuration for Personaplex/Moshi

---

## Current Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  AGENT SETTINGS                                              │
├─────────────────────────────────────────────────────────────┤
│  • Agent Config                                              │
│  • Chat Model ←── Current text chat model (Kimi/Ollama)     │
│  • Utility Model                                             │
│  • Browser Model                                             │
│  • Embedding Model                                           │
│  • Memory                                                    │
│  • Speech                                                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  ACTIVE MODELS WIDGET (Right Sidebar)                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │ Chat    │  │ Utility │  │ Browser │  │ Embed   │        │
│  │ Model   │  │ Model   │  │ Model   │  │ Model   │        │
│  │ Kimi    │  │ GPT-4   │  │ Claude  │  │ BGE     │        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
└─────────────────────────────────────────────────────────────┘
```

---

## Target Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  AGENT SETTINGS                                              │
├─────────────────────────────────────────────────────────────┤
│  • Agent Config                                              │
│  • Chat Model ←── Text chat model (Kimi/Ollama)             │
│  • VOICE CHAT MODEL ←── NEW: Moshi/Personaplex voice        │
│  • Utility Model                                             │
│  • Browser Model                                             │
│  • Embedding Model                                           │
│  • Memory                                                    │
│  • Speech                                                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  ACTIVE MODELS WIDGET (Right Sidebar)                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │ Chat    │  │ VOICE   │  │ Utility │  │ Browser │        │
│  │ Model   │  │ MODEL   │  │ Model   │  │ Model   │        │
│  │ Kimi    │  │ Moshika │  │ GPT-4   │  │ Claude  │        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
│                                                             │
│  ┌─────────┐                                                │
│  │ Embed   │                                                │
│  │ Model   │                                                │
│  │ BGE     │                                                │
│  └─────────┘                                                │
└─────────────────────────────────────────────────────────────┘
```

---

## Files to Create/Modify

### 1. New Settings UI Component
**File:** `webui/components/settings/agent/voice_chat_model.html`

**Fields:**
- Voice Model Provider (moshi, personaplex)
- Voice Model Name (moshika, moshiko, custom)
- Voice Model Path (for local models)
- Voice ID (NATF0-NATF3, VARM0-VARM4)
- Persona (default, professional, friendly, teacher, creative)
- WebSocket Port (default 8998)
- Sample Rate (24000)
- Enable Voice Mode (toggle)

### 2. Modify Agent Settings Navigation
**File:** `webui/components/settings/agent/agent-settings.html`

**Change:** Add new nav item between "Chat Model" and "Utility Model"
```html
<li>
  <a href="#section-voice-chat-model">
    <img src="/public/voice_chat_model.svg" alt="Voice Chat Model" />
    <span>Voice Chat Model</span>
  </a>
</li>
```

### 3. Modify Active Models Widget
**File:** `webui/components/sidebar/right-sidebar.html`

**Change:** Add new card showing voice model status
- Display: Provider, Model Name, Voice, Connection Status
- Click: Open Voice Chat Model settings
- Status indicator: Connected/Disconnected/Standby

### 4. Backend Settings Schema
**File:** `python/helpers/settings.py`

**New Fields:**
```python
voice_chat_model_provider: str  # "moshi", "personaplex"
voice_chat_model_name: str      # "moshika", "moshiko"
voice_chat_model_path: str      # path to model files
voice_chat_voice_id: str        # "NATF2", "VARF0", etc.
voice_chat_persona: str         # "default", "professional"
voice_chat_websocket_port: int  # 8998
voice_chat_enabled: bool        # toggle
```

### 5. Sidebar Store Update
**File:** `webui/components/sidebar/right-sidebar.html`

**Add to data model:**
```javascript
voiceModel: {
  provider: '',
  name: '',
  voice: '',
  connected: false,
  latency: 0
}
```

---

## Settings Flow

```
User opens Settings
    ↓
Clicks "Agent" tab
    ↓
Sees "Voice Chat Model" in left nav
    ↓
Configures:
  - Provider: Moshi
  - Model: Moshika (Female)
  - Voice: NATF2 (Warm, conversational)
  - Persona: Friendly
  - Port: 8998
    ↓
Saves settings
    ↓
Right sidebar updates:
  - New "Voice Model" card appears
  - Shows: Moshika / NATF2 / Connected
    ↓
Click card → Opens Voice Chat Model settings
```

---

## Active Models Widget Layout

### Current (4 cards):
```
┌─────────┬─────────┬─────────┬─────────┐
│ Chat    │ Utility │ Browser │ Embed   │
│ Kimi    │ GPT-4   │ Claude  │ BGE     │
└─────────┴─────────┴─────────┴─────────┘
```

### New (5 cards):
```
┌─────────┬─────────┬─────────┬─────────┐
│ Chat    │ VOICE   │ Utility │ Browser │
│ Kimi    │ Moshika │ GPT-4   │ Claude  │
├─────────┼─────────┴─────────┴─────────┤
│ Embed   │                                 │
│ BGE     │                                 │
└─────────┘                                 │
```

Or 2 rows:
```
┌─────────┬─────────┬─────────┐
│ Chat    │ VOICE   │ Utility │
│ Kimi    │ Moshika │ GPT-4   │
├─────────┼─────────┼─────────┤
│ Browser │ Embed   │         │
│ Claude  │ BGE     │         │
└─────────┴─────────┴─────────┘
```

---

## Backend Integration

### Settings API
- `settings_get` → Returns voice_chat_model_* fields
- `settings_set` → Accepts voice_chat_model_* fields

### Provider Connection
- Voice settings page shows connection status
- Test button: "Test Voice Connection"
- Initialize button: "Start Voice Server"

---

## Implementation Phases

### Phase 1: Backend (30 min)
1. Add voice_chat_model_* fields to settings.py
2. Update settings schema
3. Add default values

### Phase 2: Settings UI (45 min)
1. Create voice_chat_model.html component
2. Add to agent-settings.html navigation
3. Wire up to settings store

### Phase 3: Active Models Widget (30 min)
1. Add voice model card to right-sidebar.html
2. Add status polling
3. Add click handler

### Phase 4: Integration (15 min)
1. Test settings save/load
2. Verify widget updates
3. End-to-end test

**Total Time:** ~2 hours

---

## Success Criteria

- [ ] Voice Chat Model appears in Agent Settings
- [ ] Can configure Moshi/Moshika settings
- [ ] Settings persist correctly
- [ ] Active Models widget shows Voice Model card
- [ ] Card displays correct provider/model/voice
- [ ] Clicking card opens Voice Chat Model settings
- [ ] Status indicator shows connection state

---

**Proceed with implementation?**
