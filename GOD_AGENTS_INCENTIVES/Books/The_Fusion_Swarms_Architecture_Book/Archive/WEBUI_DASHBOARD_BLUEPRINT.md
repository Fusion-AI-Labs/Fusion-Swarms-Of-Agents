# Fusion Swarms — WebUI Dashboard Blueprint

## Complete Feature-to-UI Mapping for All 230 Backend Features

**Generated:** 2026-01-31
**Stack:** Alpine.js + Bootstrap 5 + x-component HTML templates + Socket.IO
**Backend:** Python/Quart REST API + WebSocket

---

## Table of Contents

1. [Current WebUI Inventory](#1-current-webui-inventory)
2. [Dashboard Page 1: Command Center (Home)](#page-1-command-center-home)
3. [Dashboard Page 2: Chat & Conversations](#page-2-chat--conversations)
4. [Dashboard Page 3: Messaging Gateway](#page-3-messaging-gateway)
5. [Dashboard Page 4: Voice & Speech](#page-4-voice--speech)
6. [Dashboard Page 5: Providers & Models](#page-5-providers--models)
7. [Dashboard Page 6: Service Tiers & Budget](#page-6-service-tiers--budget)
8. [Dashboard Page 7: Tools & Browser](#page-7-tools--browser)
9. [Dashboard Page 8: Agents & Subagents](#page-8-agents--subagents)
10. [Dashboard Page 9: Security & Permissions](#page-9-security--permissions)
11. [Dashboard Page 10: Evaluation & Benchmarks](#page-10-evaluation--benchmarks)
12. [Dashboard Page 11: Prompt Templates](#page-11-prompt-templates)
13. [Dashboard Page 12: Image Generation](#page-12-image-generation)
14. [Dashboard Page 13: Batch Processing](#page-13-batch-processing)
15. [Dashboard Page 14: Training & Fine-Tuning](#page-14-training--fine-tuning)
16. [Dashboard Page 15: Workflows](#page-15-workflows)
17. [Dashboard Page 16: Deployment](#page-16-deployment)
18. [Dashboard Page 17: MCP & Integrations](#page-17-mcp--integrations)
19. [Dashboard Page 18: Settings & Rules](#page-18-settings--rules)
20. [Summary: What Exists vs What Needs Building](#summary)

---

## 1. Current WebUI Inventory

### What Already Exists

| Component | Location | Status |
| --- | --- | --- |
| Main layout | `webui/index.html` | EXISTS |
| Left sidebar (chats, tasks) | `webui/components/sidebar/` | EXISTS |
| Right sidebar | `webui/components/sidebar/right-sidebar.html` | EXISTS |
| Chat input bar | `webui/components/chat/input/` | EXISTS |
| Chat messages display | `webui/components/messages/` | EXISTS |
| Attachments (drag/drop) | `webui/components/chat/attachments/` | EXISTS |
| Speech input (browser STT) | `webui/components/chat/speech/` | EXISTS |
| Settings modal (5 tabs) | `webui/components/settings/` | EXISTS |
| — Agent settings tab | `settings/agent/agent-settings.html` | EXISTS |
| — External services tab | `settings/external/external-settings.html` | EXISTS |
| — MCP/A2A tab | `settings/mcp/` | EXISTS |
| — Developer tab | `settings/developer/` | EXISTS |
| — Backup & Restore tab | `settings/backup/` | EXISTS |
| — Speech/Microphone settings | `settings/speech/microphone.html` | EXISTS |
| — Tunnel settings | `settings/tunnel/` | EXISTS |
| API Key popup | `webui/components/modals/api-key-popup/` | EXISTS |
| File browser modal | `webui/components/modals/file-browser/` | EXISTS |
| History modal | `webui/components/modals/history/` | EXISTS |
| Image viewer modal | `webui/components/modals/image-viewer/` | EXISTS |
| Memory dashboard modal | `webui/components/modals/memory/` | EXISTS |
| Scheduler modal | `webui/components/modals/scheduler/` | EXISTS |
| Context viewer modal | `webui/components/modals/context/` | EXISTS |
| Full-screen input | `webui/components/modals/full-screen-input/` | EXISTS |
| Notification toasts | `webui/components/notifications/` | EXISTS |
| Project management | `webui/components/projects/` | EXISTS |
| Welcome screen | `webui/components/welcome/` | EXISTS |
| Login page | `webui/login.html` | EXISTS |

### Existing Settings Tabs

The current settings modal has **5 tabs**:

1. **Agent Settings** — chat model, browser model, embed model, util model, memory, speech
2. **External Services** — API keys, auth, LiteLLM, secrets, update checker
3. **MCP/A2A** — MCP server management
4. **Developer** — developer-mode settings
5. **Backup & Restore** — backup/restore management

### What Needs Building (New Pages/Panels)

The existing WebUI is primarily a **chat interface with settings**. The 230 backend features require **13 entirely new dashboard pages** and **significant expansion of 5 existing areas**.

---

## PAGE 1: Command Center (Home)

**Purpose:** At-a-glance system overview and quick actions
**Location:** New page — `webui/components/dashboard/command-center.html`
**Navigation:** Add to sidebar or top-nav as "Dashboard" icon

### Widgets Needed

| Widget | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| System Health Card | `GET /health` | CORE-001 to CORE-005 | **NEEDS UI** |
| Active Agents Count | `GET /api/subagents` | AGENT-001, AGENT-009 | **NEEDS UI** |
| Provider Status Grid | `GET /api/providers/status` (new) | PROV-007, PROV-008 | **NEEDS UI** |
| Message Channel Status | `GET /api/gateway/channels` | MSG-001 to MSG-012 | **NEEDS UI** |
| Voice Subsystem Status | `GET /api/voice/status` | VOICE-001 to VOICE-007 | **NEEDS UI** |
| Recent Activity Feed | `GET /api/notifications/history` | SEC-008 | **NEEDS UI** |
| Quick Actions Bar | Multiple endpoints | MODE-001 to MODE-010 | **NEEDS UI** |
| Budget Gauge | `GET /api/tiers/budget` (new) | TIER-003 | **NEEDS UI** |
| Active Workflows Count | `GET /api/workflows` | WF-001 to WF-010 | **NEEDS UI** |

### P1: Files to Create

```text
webui/components/dashboard/command-center.html          — Main layout
webui/components/dashboard/command-center-store.js      — Alpine store
webui/components/dashboard/widgets/health-card.html     — System health
webui/components/dashboard/widgets/provider-grid.html   — Provider status
webui/components/dashboard/widgets/channel-status.html  — Messaging channels
webui/components/dashboard/widgets/activity-feed.html   — Recent actions
webui/components/dashboard/widgets/budget-gauge.html    — Spend tracking
webui/css/dashboard.css                                 — Dashboard styles

```

---

## PAGE 2: Chat & Conversations

**Purpose:** Enhanced chat management beyond the existing basic chat
**Location:** Expand existing `webui/components/chat/` and `webui/components/messages/`

### Sections Needed

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| Chat list + search | `GET /api/chats`, `GET /api/history` | CONV-001 | **EXISTS** (sidebar) |
| Chat branching UI | `POST /api/conversations/branch` (new) | CONV-004 | **NEEDS UI** |
| Context window viewer | `GET /api/ctx_window` | CONV-003, MODE-009 | **EXISTS** (modal) |
| Conversation export | `POST /api/chat/export` | CONV-006 | **EXISTS** (partial) |
| Message attachments | File upload API | FILE-001 to FILE-003 | **EXISTS** |
| Response linking | Internal | CONV-005 | **NEEDS UI** |
| Conversation import | `POST /api/chat/import` (new) | CONV-006 | **NEEDS UI** |

### P2: Files to Create/Modify

```text
webui/components/chat/branching/branch-viewer.html      — NEW: Visual branch tree
webui/components/chat/branching/branch-store.js         — NEW: Branch state
webui/components/chat/import/import-dialog.html         — NEW: Import conversations
webui/components/modals/context/context.html            — MODIFY: Add compaction controls

```

---

## PAGE 3: Messaging Gateway

**Purpose:** Configure and manage all 12 messaging channels + gateway features
**Location:** New page — `webui/components/messaging/`
**Navigation:** Sidebar icon "Messaging" or settings tab

### Channel Configuration Panels

Each channel needs an identical config panel structure:

- Enable/disable toggle
- API credentials input (key, token, webhook URL)
- Channel-specific settings
- Test connection button
- Message routing rules
- Status indicator (connected/disconnected/error)

| Channel Panel | Backend API | Feature ID | Status |
| --- | --- | --- | --- |
| WebChat config | Built-in | MSG-001 | **EXISTS** (is the main chat) |
| WhatsApp config | `POST /api/gateway/channels/whatsapp/config` | MSG-002 | **NEEDS UI** |
| Telegram config | `POST /api/gateway/channels/telegram/config` | MSG-003 | **NEEDS UI** |
| Slack config | `POST /api/gateway/channels/slack/config` | MSG-004 | **NEEDS UI** |
| Discord config | `POST /api/gateway/channels/discord/config` | MSG-005 | **NEEDS UI** |
| Google Chat config | `POST /api/gateway/channels/google_chat/config` | MSG-006 | **NEEDS UI** |
| Signal config | `POST /api/gateway/channels/signal/config` | MSG-007 | **NEEDS UI** |
| iMessage config | `POST /api/gateway/channels/imessage/config` | MSG-008 | **NEEDS UI** |
| Microsoft Teams config | `POST /api/gateway/channels/teams/config` | MSG-009 | **NEEDS UI** |
| Matrix config | `POST /api/gateway/channels/matrix/config` | MSG-010 | **NEEDS UI** |
| SMS (Twilio) config | `POST /api/gateway/channels/sms/config` | MSG-011 | **NEEDS UI** |
| Email config | `POST /api/gateway/channels/email/config` | MSG-012 | **NEEDS UI** |

### Gateway Feature Panels

| Panel | Backend API | Feature ID | Status |
| --- | --- | --- | --- |
| Multi-agent routing rules | `GET/POST /api/gateway/routing` | GW-001 | **NEEDS UI** |
| DM allowlist manager | `GET/POST /api/gateway/allowlist` | GW-002 | **NEEDS UI** |
| Presence indicator settings | `GET/POST /api/gateway/presence` | GW-003 | **NEEDS UI** |
| Session manager | `GET /api/gateway/sessions` | GW-004, GW-005 | **NEEDS UI** |

### P3: Files to Create

```text
webui/components/messaging/messaging-dashboard.html     — Main messaging page
webui/components/messaging/messaging-store.js           — Alpine store
webui/components/messaging/channel-card.html            — Reusable channel config card
webui/components/messaging/channels/whatsapp.html       — WhatsApp-specific fields
webui/components/messaging/channels/telegram.html       — Telegram-specific fields
webui/components/messaging/channels/slack.html          — Slack-specific fields
webui/components/messaging/channels/discord.html        — Discord-specific fields
webui/components/messaging/channels/google-chat.html    — Google Chat fields
webui/components/messaging/channels/signal.html         — Signal-specific fields
webui/components/messaging/channels/imessage.html       — iMessage-specific fields
webui/components/messaging/channels/teams.html          — Teams-specific fields
webui/components/messaging/channels/matrix.html         — Matrix-specific fields
webui/components/messaging/channels/sms.html            — SMS/Twilio fields
webui/components/messaging/channels/email.html          — Email (SMTP/IMAP) fields
webui/components/messaging/routing/routing-rules.html   — Routing rule editor
webui/components/messaging/routing/allowlist.html       — DM allowlist
webui/components/messaging/routing/sessions.html        — Active session viewer
webui/css/messaging.css                                 — Messaging page styles

```

### Channel Config Card Template

Each channel card should contain:

```text
+--------------------------------------------------+
| [Icon] Channel Name            [Toggle ON/OFF]   |
|--------------------------------------------------|
| Status: Connected / Disconnected / Error          |
|                                                   |
| API Key / Token:    [••••••••••••]  [Show/Hide]  |
| Webhook URL:        [________________________]    |
| Bot Username:       [________________________]    |
|                                                   |
| Channel-specific settings:                        |
|   (varies per channel)                            |
|                                                   |
| [Test Connection]   [Save]   [View Logs]          |
+--------------------------------------------------+

```

---

## PAGE 4: Voice & Speech

**Purpose:** Voice profiles, wake word, STT, TTS, camera, screen, location, notifications
**Location:** New page — `webui/components/voice/`
**Navigation:** Sidebar icon "Voice & Companion"

### P4: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Voice Profile Switcher** | `GET /api/voice/profiles` | VOICE-003, RT-011 | **NEEDS UI** |
| — Profile grid (27 voices) | `GET /api/voice/profiles/by-accent` | 9 accent groups | **NEEDS UI** |
| — Current voice indicator | `GET /api/voice/profiles/current` | Active profile | **NEEDS UI** |
| — Switch voice button | `POST /api/voice/profiles/switch` | Set voice | **NEEDS UI** |
| — Preview/test voice | `POST /api/voice/speak` | Play sample | **NEEDS UI** |
| **Wake Word Settings** | `POST /api/voice/wake-word/start` | VOICE-001 | **NEEDS UI** |
| — Enable/disable toggle | `POST /api/voice/wake-word/stop` | Start/stop | **NEEDS UI** |
| — Wake word phrase config | Settings API | "Hey Fusion" | **NEEDS UI** |
| — Sensitivity slider | Settings API | Detection threshold | **NEEDS UI** |
| **STT (Speech-to-Text)** | `POST /api/voice/transcribe` | VOICE-002 | **EXISTS** (partial in speech settings) |
| — Backend selector | Settings API | whisper/vosk/browser | **NEEDS UI** |
| — Language selector | Settings API | Transcription language | **NEEDS UI** |
| — Test transcription | `POST /api/voice/transcribe` | Upload & test | **NEEDS UI** |
| **TTS (Text-to-Speech)** | `POST /api/voice/speak` | VOICE-003 | **NEEDS UI** |
| — Backend selector | Settings API | kokoro/espeak/piper | **NEEDS UI** |
| — Speed control slider | Settings API | RT-012 | **NEEDS UI** |
| — Volume control | Settings API | Output level | **NEEDS UI** |
| — Synthesize to file | `POST /api/voice/synthesize` | Save audio | **NEEDS UI** |
| **Realtime Voice** | WebSocket `/ws/voice` | RT-001 to RT-012 | **NEEDS UI** |
| — Session list | `GET /api/voice/realtime/sessions` | RT-001 | **NEEDS UI** |
| — Audio format config | `GET /api/voice/realtime/config` | RT-007 | **NEEDS UI** |
| — VAD settings | Settings API | RT-003 | **NEEDS UI** |
| — Push-to-talk toggle | Settings API | RT-004 | **NEEDS UI** |
| — Noise reduction toggle | Settings API | RT-010 | **NEEDS UI** |
| — Speaker diarization | Settings API | RT-008 | **NEEDS UI** |
| **Camera** | `POST /api/voice/camera/capture` | VOICE-004 | **NEEDS UI** |
| — Live preview | WebRTC stream | Camera feed | **NEEDS UI** |
| — Capture button | `POST /api/voice/camera/capture` | Take photo | **NEEDS UI** |
| — Analyze with vision | `POST /api/voice/camera/analyze` | AI analysis | **NEEDS UI** |
| **Screen Capture** | `POST /api/voice/screen/screenshot` | VOICE-005 | **NEEDS UI** |
| — Screenshot button | `POST /api/voice/screen/screenshot` | Capture | **NEEDS UI** |
| — Record button | `POST /api/voice/screen/record` | Record screen | **NEEDS UI** |
| — Duration slider | Settings API | Recording length | **NEEDS UI** |
| **Location** | `GET /api/voice/location` | VOICE-006 | **NEEDS UI** |
| — Current location display | `GET /api/voice/location` | Map/coords | **NEEDS UI** |
| — Auto-detect toggle | Settings API | GPS vs IP | **NEEDS UI** |
| **Push Notifications** | `POST /api/voice/notify` | VOICE-007 | **NEEDS UI** |
| — Test notification | `POST /api/voice/notify` | Send test | **NEEDS UI** |
| — Urgency selector | Settings API | low/normal/high | **NEEDS UI** |

### Voice Profile Grid Layout

```text
+-------------------------------------------------------------------+
| Voice Profiles                          Current: american-heart    |
|-------------------------------------------------------------------|
| American (11)  | British (4)  | French (1) | Indian (2)           |
|-------------------------------------------------------------------|
| [heart]  [bella]  [sarah]  [nova]  [sky]  [jessica]  [nicole]   |
| [river]  [alloy]  [aoede]  [kore]                                |
|-------------------------------------------------------------------|
| [emma]  [isabella]  [alice]  [lily]                               |
|-------------------------------------------------------------------|
| [siwis]                                                           |
|-------------------------------------------------------------------|
| [alpha]  [beta]                                                   |
|-------------------------------------------------------------------|
| Italian: [sara]  |  Spanish: [dalia]  |  Brazilian: [dora]       |
|-------------------------------------------------------------------|
| Japanese: [alpha] [gongitsune]                                    |
|-------------------------------------------------------------------|
| Chinese: [xiaobei] [xiaoni] [xiaoxuan] [yunxi]                   |
+-------------------------------------------------------------------+
| [Preview Voice]  "Hello, I am your AI assistant."                 |
+-------------------------------------------------------------------+

```

### P4: Files to Create

```text
webui/components/voice/voice-dashboard.html             — Main voice page
webui/components/voice/voice-store.js                   — Alpine store
webui/components/voice/profiles/profile-grid.html       — Voice profile cards
webui/components/voice/profiles/profile-card.html       — Single voice card
webui/components/voice/wake-word/wake-word-panel.html   — Wake word settings
webui/components/voice/stt/stt-panel.html               — STT configuration
webui/components/voice/tts/tts-panel.html               — TTS configuration
webui/components/voice/realtime/realtime-panel.html     — Realtime voice
webui/components/voice/camera/camera-panel.html         — Camera controls
webui/components/voice/screen/screen-panel.html         — Screen capture
webui/components/voice/location/location-panel.html     — Location display
webui/components/voice/notifications/notify-panel.html  — Push notifications
webui/css/voice.css                                     — Voice page styles

```

---

## PAGE 5: Providers & Models

**Purpose:** Manage 38 LLM providers, model selection, failover, health monitoring
**Location:** New page — `webui/components/providers/`
**Navigation:** Sidebar icon "Providers"

### P5: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Provider Registry** | `GET /api/providers/list` (new) | PROV-001 to PROV-006 | **NEEDS UI** |
| — Provider cards (38) | Per-provider status | All adapters | **NEEDS UI** |
| — Enable/disable toggle | `POST /api/providers/{name}/toggle` | Per provider | **NEEDS UI** |
| — API key input | `POST /api/providers/{name}/config` | Credentials | **NEEDS UI** |
| — Test connection | `POST /api/providers/{name}/test` | Verify access | **NEEDS UI** |
| **Model Browser** | `GET /api/providers/{name}/models` | PROV-010 | **NEEDS UI** |
| — Model list per provider | Provider model lists | Capabilities | **NEEDS UI** |
| — Model capabilities display | Caps from MODEL_CAPS | Context, vision, tools | **NEEDS UI** |
| — Set default model | Settings API | MODE-005 | **NEEDS UI** |
| **Health Monitor** | `GET /api/providers/health` (new) | PROV-007 | **NEEDS UI** |
| — Latency chart | Health check data | Response times | **NEEDS UI** |
| — Error rate display | Error tracking | Failure % | **NEEDS UI** |
| — Uptime indicator | Health check data | Availability | **NEEDS UI** |
| **Failover Config** | `GET/POST /api/providers/failover` (new) | PROV-008 | **NEEDS UI** |
| — Priority ordering | Drag-and-drop reorder | Provider priority | **NEEDS UI** |
| — Failover chains | Chain editor | Backup providers | **NEEDS UI** |
| — Auto-failover toggle | Settings API | Enable/disable | **NEEDS UI** |
| **Response Normalization** | Internal | PROV-009 | Built into backend |
| **Model Router** | `GET/POST /api/providers/router` (new) | MODE-006 | **NEEDS UI** |
| — Cloud vs Local toggle | Settings API | Routing preference | **NEEDS UI** |
| — Task→Model rules | Rule editor | Complexity routing | **NEEDS UI** |

### Provider Card Layout

```text
+------------------------------------------+
| [Logo] OpenAI                  [ON/OFF]  |
|------------------------------------------|
| Status: Active     Latency: 245ms        |
| Models: 14         Errors (24h): 0       |
|                                          |
| API Key: [sk-••••••••••]  [Show] [Test]  |
| Base URL: [https://api.openai.com/v1]    |
|                                          |
| Priority: [2] (drag to reorder)          |
| [Configure Models] [View Logs] [Save]    |
+------------------------------------------+

```

### Provider List (38 providers, grouped)

**Tier 1 — Major Cloud:**
OpenAI, Anthropic, Google, Azure, AWS Bedrock, Meta (Llama)

**Tier 2 — Challenger/Specialist:**
DeepSeek, Mistral, xAI (Grok), Cohere, Qwen (Alibaba), Baidu

**Tier 3 — Speed/Infra:**
Cerebras, Groq, SambaNova, NVIDIA NIM, Together, Databricks

**Tier 4 — Aggregator/Router:**
OpenRouter, Perplexity, HuggingFace, Moonshot, Venice

**Tier 5 — Regional/Specialist:**
Tencent, G42 (Jais), TII (Falcon), AISG (SEA-LION), Upstage (Solar),
Zhipu (GLM), Yi (01.AI), IBM (Granite), Naver (HyperCLOVA), Microsoft (Phi)

**Tier 6 — Local:**
Ollama, Voyage (embeddings)

### P5: Files to Create

```text
webui/components/providers/providers-dashboard.html     — Main providers page
webui/components/providers/providers-store.js           — Alpine store
webui/components/providers/provider-card.html           — Reusable provider card
webui/components/providers/model-browser.html           — Model listing/search
webui/components/providers/health-monitor.html          — Health charts
webui/components/providers/failover-config.html         — Failover chain editor
webui/components/providers/model-router.html            — Cloud/local routing
webui/css/providers.css                                 — Provider page styles

```

---

## PAGE 6: Service Tiers & Budget

**Purpose:** Configure economy/standard/priority tiers, track spending, set limits
**Location:** New page — `webui/components/tiers/`

### P6: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Tier Definitions** | `GET/POST /api/tiers/config` (new) | TIER-001 | **NEEDS UI** |
| — Economy tier (local models) | Tier config | Ollama, local | **NEEDS UI** |
| — Standard tier (fast cloud) | Tier config | GPT-4.1-mini, Haiku | **NEEDS UI** |
| — Priority tier (best models) | Tier config | GPT-5, Opus, o3 | **NEEDS UI** |
| — Model assignments per tier | Drag-and-drop | Map models to tiers | **NEEDS UI** |
| **Auto-Tier Selection** | `GET/POST /api/tiers/auto` (new) | TIER-002 | **NEEDS UI** |
| — Complexity thresholds | Slider/input | When to upgrade tier | **NEEDS UI** |
| — Urgency rules | Rule editor | Priority triggers | **NEEDS UI** |
| **Budget Tracking** | `GET /api/tiers/budget` (new) | TIER-003 | **NEEDS UI** |
| — Daily spend chart | Chart.js/SVG | Per-provider costs | **NEEDS UI** |
| — Monthly spend chart | Chart.js/SVG | Trend over time | **NEEDS UI** |
| — Per-provider breakdown | Table | Cost by provider | **NEEDS UI** |
| — Daily/monthly limits | Input fields | Spending caps | **NEEDS UI** |
| **Fallback on Exhaustion** | `GET/POST /api/tiers/fallback` (new) | TIER-004 | **NEEDS UI** |
| — What happens when budget hits | Selector | Downgrade/stop/warn | **NEEDS UI** |

### P6: Files to Create

```text
webui/components/tiers/tiers-dashboard.html             — Main tiers page
webui/components/tiers/tiers-store.js                   — Alpine store
webui/components/tiers/tier-config.html                 — Tier definition editor
webui/components/tiers/budget-chart.html                — Budget visualization
webui/components/tiers/auto-tier.html                   — Auto-selection rules
webui/css/tiers.css                                     — Tier page styles

```

---

## PAGE 7: Tools & Browser

**Purpose:** Manage file tools, browser automation, and tool configurations
**Location:** New page — `webui/components/tools/`

### P7: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **File Operations** | `GET /api/tools/list` | FILE-001 to FILE-012 | **NEEDS UI** |
| — File browser | `GET /api/files` | FILE-001, FILE-004, FILE-005 | **EXISTS** (modal) |
| — File editor (ACE) | `GET/POST /api/files/{path}` | FILE-002, FILE-003 | **EXISTS** (partial) |
| — File watcher config | `GET/POST /api/tools/watcher` (new) | FILE-012 | **NEEDS UI** |
| — Git checkpoint viewer | `GET /api/tools/git/status` | FILE-011 | **NEEDS UI** |
| **Browser Automation** | | BROWSER-001 to BROWSER-015 | |
| — Browser session list | `GET /api/browser/sessions` | BROWSER-014 | **NEEDS UI** |
| — Live browser view | WebSocket screenshot stream | BROWSER-005 | **NEEDS UI** |
| — Click/type/scroll controls | `POST /api/browser/{action}` | BROWSER-002 to BROWSER-004 | **NEEDS UI** |
| — Tab manager | `GET /api/browser/tabs` | BROWSER-009 | **NEEDS UI** |
| — Console output viewer | `GET /api/browser/console` | BROWSER-007 | **NEEDS UI** |
| — Video recording controls | `POST /api/browser/record` | BROWSER-008 | **NEEDS UI** |
| — URL allowlist editor | `GET/POST /api/browser/allowlist` | BROWSER-015, SEC-005 | **NEEDS UI** |
| — PDF export button | `POST /api/browser/pdf` | BROWSER-012 | **NEEDS UI** |
| **Tool Registry** | `GET /api/tools/list` | MCP-003, MCP-004 | **NEEDS UI** |
| — Tool list with schemas | Tool introspection | Available tools | **NEEDS UI** |
| — Tool test interface | `POST /api/tools/{name}/test` | MCP-005 | **NEEDS UI** |

### P7: Files to Create

```text
webui/components/tools/tools-dashboard.html             — Main tools page
webui/components/tools/tools-store.js                   — Alpine store
webui/components/tools/browser/browser-viewer.html      — Live browser view
webui/components/tools/browser/browser-controls.html    — Click/type/scroll
webui/components/tools/browser/tab-manager.html         — Tab management
webui/components/tools/browser/console-viewer.html      — Console output
webui/components/tools/browser/url-allowlist.html       — URL restrictions
webui/components/tools/file-watcher/watcher-config.html — File watcher
webui/components/tools/git/git-status.html              — Git checkpoint viewer
webui/components/tools/registry/tool-list.html          — Tool registry
webui/components/tools/registry/tool-tester.html        — Tool test interface
webui/css/tools.css                                     — Tools page styles

```

---

## PAGE 8: Agents & Subagents

**Purpose:** Manage specialist agents, routing, isolation, communication
**Location:** New page — `webui/components/agents/`

### P8: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Active Agents** | `GET /api/subagents` | AGENT-001, AGENT-009 | **NEEDS UI** |
| — Agent list (running) | `GET /api/subagents/active` | Status, task, model | **NEEDS UI** |
| — Agent detail view | `GET /api/subagents/{id}` | Context, history | **NEEDS UI** |
| — Kill/restart agent | `POST /api/subagents/{id}/kill` | Control | **NEEDS UI** |
| **Built-in Agents** | Static config | AGENT-002 to AGENT-005 | **NEEDS UI** |
| — @Verifier config | Settings API | AGENT-002 | **NEEDS UI** |
| — @Explorer config | Settings API | AGENT-003 | **NEEDS UI** |
| — @Code-reviewer config | Settings API | AGENT-004 | **NEEDS UI** |
| — @Browser config | Settings API | AGENT-005 | **NEEDS UI** |
| **Custom Subagents** | `GET/POST /api/subagents/custom` (new) | AGENT-006 | **NEEDS UI** |
| — YAML/Python editor | Code editor | Define custom agent | **NEEDS UI** |
| — Template library | Preset templates | Quick start | **NEEDS UI** |
| **Agent Routing** | `GET/POST /api/agents/routing` (new) | AGENT-007 | **NEEDS UI** |
| — Task→Agent rules | Rule editor | Auto-dispatch | **NEEDS UI** |
| — Routing strategy | Selector | Round-robin, priority | **NEEDS UI** |
| **Agent Isolation** | `GET/POST /api/agents/isolation` (new) | AGENT-008 | **NEEDS UI** |
| — Per-agent permissions | Checkbox matrix | Tool access | **NEEDS UI** |
| — Resource limits | Input fields | Memory, time limits | **NEEDS UI** |
| **Agent Communication** | `GET /api/agents/bus` (new) | AGENT-010 | **NEEDS UI** |
| — Message bus viewer | WebSocket stream | Inter-agent messages | **NEEDS UI** |
| — Pub/sub topics | Topic editor | Message channels | **NEEDS UI** |

### P8: Files to Create

```text
webui/components/agents/agents-dashboard.html           — Main agents page
webui/components/agents/agents-store.js                 — Alpine store
webui/components/agents/active-agents.html              — Running agent list
webui/components/agents/agent-detail.html               — Agent detail view
webui/components/agents/builtin-agents.html             — Built-in agent config
webui/components/agents/custom-agents.html              — Custom agent editor
webui/components/agents/routing/routing-rules.html      — Agent routing
webui/components/agents/isolation/isolation-config.html — Isolation settings
webui/components/agents/bus/message-bus.html            — Agent communication
webui/css/agents.css                                    — Agents page styles

```

---

## PAGE 9: Security & Permissions

**Purpose:** Permission modes, sandboxing, tool access, rate limiting, audit log
**Location:** New page — `webui/components/security/`

### P9: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Permission Mode Selector** | Settings API | SEC-001 | **NEEDS UI** |
| — Mode: default/plan/acceptEdits/dontAsk/bypass | Radio buttons | 5 modes | **NEEDS UI** |
| — Per-project override | Settings API | Project-specific | **NEEDS UI** |
| **Checkpointing** | `GET /api/tools/git/checkpoints` (new) | SEC-002 | **NEEDS UI** |
| — Checkpoint list | Git log | Undo points | **NEEDS UI** |
| — Restore to checkpoint | `POST /api/tools/git/restore` | Rollback | **NEEDS UI** |
| **Sandboxed Execution** | `GET/POST /api/security/sandbox` (new) | SEC-003 | **NEEDS UI** |
| — Sandbox toggle | Enable/disable | Docker/firejail | **NEEDS UI** |
| — Sandbox type selector | Dropdown | Docker, firejail, none | **NEEDS UI** |
| **Tool Allow/Deny Lists** | `GET/POST /api/security/tools` (new) | SEC-004 | **NEEDS UI** |
| — Tool checkbox matrix | Per-tool toggle | Allow/deny each tool | **NEEDS UI** |
| — Per-context overrides | Context selector | Different per project | **NEEDS UI** |
| **URL Allowlist** | `GET/POST /api/security/urls` (new) | SEC-005 | **NEEDS UI** |
| — URL pattern editor | List editor | Allowed URL patterns | **NEEDS UI** |
| **Command Deny List** | `GET/POST /api/security/commands` (new) | SEC-006 | **NEEDS UI** |
| — Blocked commands editor | List editor | rm -rf, etc. | **NEEDS UI** |
| **HITL Gates** | `GET/POST /api/security/hitl` (new) | SEC-007 | **NEEDS UI** |
| — Gate definitions | Rule editor | When to ask human | **NEEDS UI** |
| — Pending approvals | Approval queue | Waiting actions | **NEEDS UI** |
| **Audit Log** | `GET /api/security/audit` (new) | SEC-008 | **NEEDS UI** |
| — Full action log | Searchable table | All actions | **NEEDS UI** |
| — Filter by tool/user/time | Filters | Search audit | **NEEDS UI** |
| — Export audit log | Download | CSV/JSON export | **NEEDS UI** |
| **Secrets Protection** | `GET /api/security/secrets` (new) | SEC-009 | **NEEDS UI** |
| — Protected patterns | Pattern editor | .env, API keys | **NEEDS UI** |
| **Rate Limiting** | `GET/POST /api/security/ratelimit` (new) | SEC-010 | **NEEDS UI** |
| — Per-tool limits | Input fields | Requests/minute | **NEEDS UI** |
| — Per-user limits | Input fields | User quotas | **NEEDS UI** |
| — Current usage display | Live counter | Active rates | **NEEDS UI** |

### Content Moderation (Part of Security)

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Input Moderation** | `GET/POST /api/security/moderation` (new) | MOD-001 | **NEEDS UI** |
| **Output Moderation** | Same | MOD-002 | **NEEDS UI** |
| **Category Detection** | Toggle per category | MOD-003 | **NEEDS UI** |
| **PII Detection** | Toggle + patterns | MOD-004 | **NEEDS UI** |
| **Custom Rules** | Rule editor | MOD-005 | **NEEDS UI** |
| **Moderation API** | Provider selector | MOD-006 | **NEEDS UI** |
| **Moderation Audit Trail** | `GET /api/security/moderation/log` | MOD-007 | **NEEDS UI** |

### P9: Files to Create

```text
webui/components/security/security-dashboard.html       — Main security page
webui/components/security/security-store.js             — Alpine store
webui/components/security/permission-modes.html         — Mode selector
webui/components/security/checkpoints.html              — Checkpoint management
webui/components/security/sandbox-config.html           — Sandbox settings
webui/components/security/tool-access.html              — Tool allow/deny matrix
webui/components/security/url-allowlist.html            — URL patterns
webui/components/security/command-deny.html             — Blocked commands
webui/components/security/hitl-gates.html               — Human-in-the-loop
webui/components/security/audit-log.html                — Audit log viewer
webui/components/security/secrets.html                  — Secrets protection
webui/components/security/rate-limiter.html             — Rate limit config
webui/components/security/moderation/moderation.html    — Content moderation
webui/components/security/moderation/pii-config.html    — PII detection
webui/components/security/moderation/custom-rules.html  — Custom rules
webui/css/security.css                                  — Security page styles

```

---

## PAGE 10: Evaluation & Benchmarks

**Purpose:** Grading, benchmarks, A/B testing, eval datasets, regression alerts
**Location:** New page — `webui/components/evaluation/`

### P10: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Grader Config** | `GET/POST /api/eval/graders` | EVAL-001 to EVAL-005 | **NEEDS UI** |
| — String graders | Toggle + config | Exact match, regex | **NEEDS UI** |
| — Similarity graders | Config + thresholds | Cosine, fuzzy, Lev | **NEEDS UI** |
| — NLP metrics | Toggle per metric | BLEU, ROUGE, METEOR | **NEEDS UI** |
| — Code eval | Config | Syntax, exec, output | **NEEDS UI** |
| — LLM-as-Judge | Model selector | Judge model config | **NEEDS UI** |
| **A/B Testing** | `POST /api/eval/ab-test` | EVAL-006 | **NEEDS UI** |
| — Create experiment | Form | 2+ models/prompts | **NEEDS UI** |
| — Results comparison | Side-by-side | Scores, latency, cost | **NEEDS UI** |
| **Eval Datasets** | `GET/POST /api/eval/datasets` | EVAL-007 | **NEEDS UI** |
| — Dataset list | Table | Name, size, version | **NEEDS UI** |
| — Create/upload dataset | Form + file upload | JSONL, CSV | **NEEDS UI** |
| — Dataset editor | Table editor | Edit entries | **NEEDS UI** |
| **Benchmark Runner** | `POST /api/eval/benchmark` | EVAL-008 | **NEEDS UI** |
| — Run benchmark | Select dataset + models | Execute | **NEEDS UI** |
| — Results table | Sortable table | Scores per model | **NEEDS UI** |
| — Historical comparison | Chart | Trends over time | **NEEDS UI** |
| **Regression Detection** | `GET /api/eval/regressions` | EVAL-009 | **NEEDS UI** |
| — Alert list | Notification list | Quality drops | **NEEDS UI** |
| — Baseline config | Per-model baselines | Threshold settings | **NEEDS UI** |
| **Eval Dashboard** | `GET /api/eval/dashboard` | EVAL-010 | **NEEDS UI** |
| — Summary metrics | Cards | Pass rate, avg score | **NEEDS UI** |
| — Per-model comparison | Chart | Model rankings | **NEEDS UI** |
| — Trend charts | Line charts | Quality over time | **NEEDS UI** |

### P10: Files to Create

```text
webui/components/evaluation/eval-dashboard.html         — Main eval page
webui/components/evaluation/eval-store.js               — Alpine store
webui/components/evaluation/graders/grader-config.html  — Grader configuration
webui/components/evaluation/ab-testing/ab-test.html     — A/B test setup
webui/components/evaluation/datasets/dataset-list.html  — Dataset management
webui/components/evaluation/datasets/dataset-editor.html — Edit dataset entries
webui/components/evaluation/benchmark/benchmark.html    — Benchmark runner
webui/components/evaluation/regression/alerts.html      — Regression alerts
webui/components/evaluation/charts/eval-charts.html     — Visualization charts
webui/css/evaluation.css                                — Eval page styles

```

---

## PAGE 11: Prompt Templates

**Purpose:** Template registry, variable interpolation, version control, caching
**Location:** New page — `webui/components/prompts/`

### P11: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Template Registry** | `GET/POST /api/prompts/templates` | PROMPT-001 | **NEEDS UI** |
| — Template list | Searchable table | Name, vars, version | **NEEDS UI** |
| — Template editor | Code editor (ACE) | Edit with syntax hl | **NEEDS UI** |
| — Variable manager | Tag editor | {{var}} definitions | **NEEDS UI** |
| **Variable Interpolation** | Test panel | PROMPT-002 | **NEEDS UI** |
| — Test with sample values | Form + preview | Fill vars, see result | **NEEDS UI** |
| **Version Control** | `GET /api/prompts/{id}/versions` | PROMPT-003 | **NEEDS UI** |
| — Version history | Timeline | Version list | **NEEDS UI** |
| — Diff viewer | Side-by-side diff | Compare versions | **NEEDS UI** |
| — Rollback button | `POST /api/prompts/{id}/rollback` | Restore old version | **NEEDS UI** |
| **Prompt Caching** | `GET /api/prompts/cache/stats` | PROMPT-004 | **NEEDS UI** |
| — Cache stats | Cards | Hit/miss, savings | **NEEDS UI** |
| — Clear cache | Button | Flush cache | **NEEDS UI** |
| **Role Templates** | `GET/POST /api/prompts/roles` | PROMPT-005 | **NEEDS UI** |
| — developer/system/user templates | Tab editor | Priority ordering | **NEEDS UI** |
| **Template Library** | `GET /api/prompts/library` | PROMPT-006 | **NEEDS UI** |
| — Built-in templates | Card grid | Browse + import | **NEEDS UI** |

### P11: Files to Create

```text
webui/components/prompts/prompts-dashboard.html         — Main prompts page
webui/components/prompts/prompts-store.js               — Alpine store
webui/components/prompts/template-list.html             — Template registry
webui/components/prompts/template-editor.html           — ACE-based editor
webui/components/prompts/version-history.html           — Version management
webui/components/prompts/template-library.html          — Built-in library
webui/css/prompts.css                                   — Prompts page styles

```

---

## PAGE 12: Image Generation

**Purpose:** Text-to-image, editing, variations, style transfer, history
**Location:** New page — `webui/components/image-gen/`

### P12: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Text-to-Image** | `POST /api/images/generate` | IMG-001 | **NEEDS UI** |
| — Prompt input | Textarea | Describe image | **NEEDS UI** |
| — Provider selector | Dropdown | DALL-E, SD, etc. | **NEEDS UI** |
| — Style presets | Button group | IMG-004 | **NEEDS UI** |
| — Resolution/quality | Dropdowns | IMG-005 | **NEEDS UI** |
| — Generate button | Button | Submit | **NEEDS UI** |
| — Result gallery | Image grid | Generated images | **NEEDS UI** |
| **Image Editing** | `POST /api/images/edit` | IMG-002 | **NEEDS UI** |
| — Canvas with mask tool | Canvas + brush | Inpaint/outpaint | **NEEDS UI** |
| — Upload source image | File upload | Base image | **NEEDS UI** |
| **Image Variations** | `POST /api/images/variations` | IMG-003 | **NEEDS UI** |
| — Source image + count | Upload + slider | Number of variants | **NEEDS UI** |
| **Image-to-Image** | `POST /api/images/transform` | IMG-007 | **NEEDS UI** |
| — Source + prompt | Upload + text | Transform | **NEEDS UI** |
| **Batch Generation** | `POST /api/images/batch` | IMG-006 | **NEEDS UI** |
| — Multiple prompts | List editor | Queue images | **NEEDS UI** |
| — Progress tracker | Progress bars | Per-image status | **NEEDS UI** |
| **Generation History** | `GET /api/images/history` | IMG-008 | **NEEDS UI** |
| — Image gallery | Grid + filters | All generations | **NEEDS UI** |
| — Metadata viewer | Side panel | Prompt, cost, provider | **NEEDS UI** |

### Multi-Modal Fusion (Embedded in Image Gen)

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Input Builder** | Internal | MM-001 to MM-003 | Backend only |
| **Video Frame Extraction** | `POST /api/multimodal/frames` | MM-004 | **NEEDS UI** |
| **Cost Estimation** | `GET /api/multimodal/estimate` | MM-006 | **NEEDS UI** |

### P12: Files to Create

```text
webui/components/image-gen/image-gen-dashboard.html     — Main image gen page
webui/components/image-gen/image-gen-store.js           — Alpine store
webui/components/image-gen/text-to-image.html           — Generation form
webui/components/image-gen/image-editor.html            — Inpaint/outpaint canvas
webui/components/image-gen/variations.html              — Variation generator
webui/components/image-gen/batch-gen.html               — Batch generation
webui/components/image-gen/history/gen-history.html     — Generation history
webui/components/image-gen/gallery/image-gallery.html   — Image gallery grid
webui/css/image-gen.css                                 — Image gen styles

```

---

## PAGE 13: Batch Processing

**Purpose:** Submit large batch jobs, track progress, collect results
**Location:** New page — `webui/components/batch/`

### P13: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Submit Batch** | `POST /api/batch/submit` | BATCH-001, BATCH-002 | **NEEDS UI** |
| — Upload JSONL | File upload | Up to 50k requests | **NEEDS UI** |
| — Endpoint selector | Dropdown | Text, embed, mod, img | **NEEDS UI** |
| — Provider selector | Dropdown | Cheapest auto-select | **NEEDS UI** |
| — Schedule time | DateTime picker | BATCH-007 | **NEEDS UI** |
| **Batch Status** | `GET /api/batch/list` | BATCH-003 | **NEEDS UI** |
| — Active batches | Table | ID, progress, ETA | **NEEDS UI** |
| — Per-request progress | Expandable row | Individual status | **NEEDS UI** |
| — Cancel batch | Button | `POST /api/batch/{id}/cancel` | **NEEDS UI** |
| **Results** | `GET /api/batch/{id}/results` | BATCH-004 | **NEEDS UI** |
| — Download JSONL | Button | Result file | **NEEDS UI** |
| — Preview results | Table | First N results | **NEEDS UI** |
| **Cost Optimization** | `GET /api/batch/cost-estimate` | BATCH-005 | **NEEDS UI** |
| — Provider comparison | Table | Cost per provider | **NEEDS UI** |
| **Error Handling** | `GET /api/batch/{id}/errors` | BATCH-006 | **NEEDS UI** |
| — Failed items | Table | Error details | **NEEDS UI** |
| — Retry failed | Button | Resubmit failures | **NEEDS UI** |

### P13: Files to Create

```text
webui/components/batch/batch-dashboard.html             — Main batch page
webui/components/batch/batch-store.js                   — Alpine store
webui/components/batch/submit-batch.html                — Batch submission form
webui/components/batch/batch-list.html                  — Active batches
webui/components/batch/batch-results.html               — Result viewer
webui/components/batch/batch-errors.html                — Error handling
webui/css/batch.css                                     — Batch page styles

```

---

## PAGE 14: Training & Fine-Tuning

**Purpose:** Fine-tune models, manage training data, distillation, Ollama Modelfiles
**Location:** New page — `webui/components/training/`

### P14: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Training Data** | | FT-001, FT-008 | |
| — Data validator | `POST /api/training/validate` | Validate JSONL | **NEEDS UI** |
| — Data generator | `POST /api/training/generate` | From conversations | **NEEDS UI** |
| — Upload training file | File upload | JSONL files | **NEEDS UI** |
| **Fine-Tune Jobs** | `GET/POST /api/training/jobs` | FT-002 | **NEEDS UI** |
| — Create job | Form | Model, data, params | **NEEDS UI** |
| — Job list | Table | Status, progress | **NEEDS UI** |
| — Job detail | Detail view | Metrics, charts | **NEEDS UI** |
| — Cancel job | Button | Stop training | **NEEDS UI** |
| **Hyperparameters** | Job creation form | FT-003 | **NEEDS UI** |
| — Learning rate | Input | Default + custom | **NEEDS UI** |
| — Epochs | Input | Training cycles | **NEEDS UI** |
| — Batch size | Input | Per-step samples | **NEEDS UI** |
| — Warmup steps | Input | Warmup config | **NEEDS UI** |
| **Checkpoints** | `GET /api/training/jobs/{id}/checkpoints` | FT-004 | **NEEDS UI** |
| — Checkpoint list | Table | Step, metrics | **NEEDS UI** |
| — Compare checkpoints | Chart | Loss curves | **NEEDS UI** |
| — Resume from checkpoint | Button | Continue training | **NEEDS UI** |
| **Validation Metrics** | Job detail | FT-005 | **NEEDS UI** |
| — Training loss chart | Line chart | Loss over steps | **NEEDS UI** |
| — Token accuracy chart | Line chart | Accuracy curve | **NEEDS UI** |
| **Model Registry** | `GET/POST /api/training/models` | FT-006 | **NEEDS UI** |
| — Fine-tuned model list | Table | Name, base, version | **NEEDS UI** |
| — Set active model | Button | Use in production | **NEEDS UI** |
| — Version management | Version selector | Compare versions | **NEEDS UI** |
| **Ollama Modelfile** | `POST /api/training/modelfile` | FT-007 | **NEEDS UI** |
| — Modelfile builder | Form | Base + prompt + params | **NEEDS UI** |
| — Preview Modelfile | Code viewer | Generated content | **NEEDS UI** |
| — Push to Ollama | Button | Create model | **NEEDS UI** |

### Model Distillation (Part of Training)

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Response Collection** | `GET /api/training/distill/responses` | DISTILL-001 | **NEEDS UI** |
| **Dataset Builder** | `POST /api/training/distill/build` | DISTILL-002 | **NEEDS UI** |
| **Quality Filter** | Filter config | DISTILL-003 | **NEEDS UI** |
| **Local Model Trainer** | `POST /api/training/distill/train` | DISTILL-004 | **NEEDS UI** |

### P14: Files to Create

```text
webui/components/training/training-dashboard.html       — Main training page
webui/components/training/training-store.js             — Alpine store
webui/components/training/data/data-validator.html      — Training data tools
webui/components/training/data/data-generator.html      — Generate from chats
webui/components/training/jobs/job-list.html            — Fine-tune jobs
webui/components/training/jobs/job-create.html          — Create new job
webui/components/training/jobs/job-detail.html          — Job detail + metrics
webui/components/training/models/model-registry.html    — Fine-tuned models
webui/components/training/modelfile/modelfile-builder.html — Ollama Modelfile
webui/components/training/distill/distill-panel.html    — Distillation pipeline
webui/css/training.css                                  — Training page styles

```

---

## PAGE 15: Workflows

**Purpose:** Visual workflow editor, triggers, nodes, queue, templates
**Location:** New page — `webui/components/workflows/`

### P15: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Visual Editor** | `GET/POST /api/workflows` | WF-001 | **NEEDS UI** |
| — Canvas (drag-and-drop) | JS canvas library | Node placement | **NEEDS UI** |
| — Node palette | Sidebar | Available node types | **NEEDS UI** |
| — Connection lines | SVG/Canvas | Node→Node links | **NEEDS UI** |
| — Save/load workflow | REST API | Persistence | **NEEDS UI** |
| **Triggers** | | WF-002, WF-003, WF-004 | |
| — Webhook trigger config | URL + secret | WF-002 | **NEEDS UI** |
| — Schedule trigger (cron) | Cron editor | WF-003 | **NEEDS UI** |
| — App event triggers | Event selector | WF-004 | **NEEDS UI** |
| **Node Types** | | WF-005, WF-006, WF-010 | |
| — Code node (Python/JS) | Code editor | WF-005 | **NEEDS UI** |
| — HTTP request node | Form | WF-006 | **NEEDS UI** |
| — AI agent node | Agent config | WF-010 | **NEEDS UI** |
| **Error Handling** | `GET/POST /api/workflows/{id}/errors` | WF-007 | **NEEDS UI** |
| — Error workflow chains | Visual editor | On-error paths | **NEEDS UI** |
| — Error log | Table | Recent errors | **NEEDS UI** |
| **Queue Mode** | `GET /api/workflows/queue` | WF-008 | **NEEDS UI** |
| — Queue status | Table | Pending, active, done | **NEEDS UI** |
| — Concurrency settings | Input | Max parallel | **NEEDS UI** |
| **Templates** | `GET /api/workflows/templates` | WF-009 | **NEEDS UI** |
| — Template gallery | Card grid | Browse presets | **NEEDS UI** |
| — Import template | Button | Load into editor | **NEEDS UI** |

### P15: Files to Create

```text
webui/components/workflows/workflows-dashboard.html     — Main workflows page
webui/components/workflows/workflows-store.js           — Alpine store
webui/components/workflows/editor/canvas.html           — Visual node editor
webui/components/workflows/editor/node-palette.html     — Available nodes
webui/components/workflows/editor/node-config.html      — Node configuration
webui/components/workflows/triggers/trigger-config.html — Trigger setup
webui/components/workflows/queue/queue-status.html      — Queue management
webui/components/workflows/templates/template-gallery.html — Workflow templates
webui/components/workflows/errors/error-log.html        — Error handling
webui/css/workflows.css                                 — Workflow page styles

```

---

## PAGE 16: Deployment

**Purpose:** One-click deploy, preview deploys, serverless, cron, domains, monitoring
**Location:** New page — `webui/components/deployment/`

### P16: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **One-Click Deploy** | `POST /api/deploy/run` | DEPLOY-001 | **NEEDS UI** |
| — Deploy button | Big action button | Trigger deploy | **NEEDS UI** |
| — Environment selector | Dropdown | Dev/staging/prod | **NEEDS UI** |
| — Deploy log stream | WebSocket | Real-time output | **NEEDS UI** |
| **Preview Deploys** | `GET /api/deploy/previews` | DEPLOY-002 | **NEEDS UI** |
| — Preview list | Table | Branch, URL, status | **NEEDS UI** |
| — Create preview | Button | New preview | **NEEDS UI** |
| — Delete preview | Button | Clean up | **NEEDS UI** |
| **Environment Management** | `GET/POST /api/deploy/envs` | DEPLOY-003 | **NEEDS UI** |
| — Environment list | Table | Name, vars, status | **NEEDS UI** |
| — Env var editor | Key-value editor | Set variables | **NEEDS UI** |
| **Serverless Functions** | `GET/POST /api/deploy/functions` | DEPLOY-004 | **NEEDS UI** |
| — Function list | Table | Name, runtime, URL | **NEEDS UI** |
| — Create function | Code editor | Write function | **NEEDS UI** |
| — Test function | Button | Invoke + see result | **NEEDS UI** |
| **Cron Jobs** | `GET/POST /api/deploy/crons` | DEPLOY-005 | **NEEDS UI** |
| — Cron list | Table | Schedule, last run | **NEEDS UI** |
| — Create cron | Form + cron expression | Schedule job | **NEEDS UI** |
| **Build Output** | `GET /api/deploy/builds` | DEPLOY-006 | **NEEDS UI** |
| — Build history | Table | Status, size, time | **NEEDS UI** |
| — Build artifacts | Download links | Get outputs | **NEEDS UI** |
| **Domain Management** | `GET/POST /api/deploy/domains` | DEPLOY-007 | **NEEDS UI** |
| — Domain list | Table | Domain, SSL, status | **NEEDS UI** |
| — Add domain | Form | Domain + DNS config | **NEEDS UI** |
| — SSL status | Indicator | Cert valid/expired | **NEEDS UI** |
| **Logs & Monitoring** | `GET /api/deploy/logs` | DEPLOY-008 | **NEEDS UI** |
| — Log stream | WebSocket | Real-time logs | **NEEDS UI** |
| — Log search | Search bar | Filter logs | **NEEDS UI** |
| — Metrics dashboard | Charts | CPU, memory, requests | **NEEDS UI** |

### P16: Files to Create

```text
webui/components/deployment/deploy-dashboard.html       — Main deploy page
webui/components/deployment/deploy-store.js             — Alpine store
webui/components/deployment/one-click-deploy.html       — Deploy button + log
webui/components/deployment/previews.html               — Preview deploys
webui/components/deployment/environments.html           — Env management
webui/components/deployment/serverless.html             — Functions
webui/components/deployment/cron-jobs.html              — Scheduled jobs
webui/components/deployment/builds.html                 — Build history
webui/components/deployment/domains.html                — Domain management
webui/components/deployment/logs-monitor.html           — Logs + metrics
webui/css/deployment.css                                — Deploy page styles

```

---

## PAGE 17: MCP & Integrations

**Purpose:** MCP server/client management, tool discovery, external bridges
**Location:** Expand existing `webui/components/settings/mcp/`

### P17: Sections

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **MCP Server** | `GET /api/mcp/status` | MCP-001 | **EXISTS** (settings tab) |
| — Server status | Status card | Running/stopped | **EXISTS** |
| — Exposed tools list | Table | What tools we serve | **NEEDS EXPANSION** |
| **MCP Client** | `GET/POST /api/mcp/clients` (new) | MCP-002 | **NEEDS UI** |
| — Connected servers | Table | External MCP servers | **NEEDS UI** |
| — Add server | Form | URL + auth | **NEEDS UI** |
| — Test connection | Button | Verify access | **NEEDS UI** |
| **Tool Discovery** | `GET /api/mcp/tools` | MCP-003 | **NEEDS UI** |
| — Auto-discovered tools | Table | Schema, params | **NEEDS UI** |
| — Tool schema viewer | JSON viewer | Full schema | **NEEDS UI** |
| **Programmatic Calling** | `POST /api/mcp/call` | MCP-004 | **NEEDS UI** |
| — Tool test panel | Form | Call any tool | **NEEDS UI** |
| — Result viewer | JSON viewer | Response | **NEEDS UI** |
| **Tool-use Examples** | `GET /api/mcp/examples` | MCP-005 | **NEEDS UI** |
| — Example gallery | Card list | Per-tool examples | **NEEDS UI** |
| **External Bridges** | `GET/POST /api/mcp/bridges` (new) | MCP-006 | **NEEDS UI** |
| — REST→MCP bridge | Config form | API adapter | **NEEDS UI** |
| — GraphQL→MCP bridge | Config form | GraphQL adapter | **NEEDS UI** |
| — Database bridge | Config form | SQL/NoSQL bridge | **NEEDS UI** |

### P17: Files to Create/Modify

```text
webui/components/settings/mcp/mcp-client.html           — NEW: MCP client manager
webui/components/settings/mcp/tool-discovery.html        — NEW: Tool browser
webui/components/settings/mcp/tool-tester.html           — NEW: Call any tool
webui/components/settings/mcp/tool-examples.html         — NEW: Example gallery
webui/components/settings/mcp/bridges.html               — NEW: External bridges

```

---

## PAGE 18: Settings & Rules

**Purpose:** Agent rules, memory, execution modes, verification, predicted outputs, vector store
**Location:** Expand existing `webui/components/settings/`

### New Settings Tabs / Sections Needed

| Section | Backend API | Features Covered | Status |
| --- | --- | --- | --- |
| **Rules System** | | RULES-001 to RULES-012 | |
| — AGENTS.md editor | File editor | RULES-001 | **NEEDS UI** |
| — FUSION.md editor | File editor | RULES-002 | **NEEDS UI** |
| — SOUL.md editor | File editor | RULES-003 | **NEEDS UI** |
| — TOOLS.md editor | File editor | RULES-004 | **NEEDS UI** |
| — BOOTSTRAP.md editor | File editor | RULES-005 | **NEEDS UI** |
| — IDENTITY.md editor | File editor | RULES-006 | **NEEDS UI** |
| — USER.md editor | File editor | RULES-007 | **NEEDS UI** |
| — Skills editor | File editor | RULES-008 | **NEEDS UI** |
| — Hooks config | JSON editor | RULES-009 | **NEEDS UI** |
| — Rule precedence | Visual order | RULES-010 | **NEEDS UI** |
| **Memory System** | | RULES-011, RULES-012 | |
| — Memory dashboard | `GET /api/memory/dashboard` | RULES-011 | **EXISTS** (modal) |
| — Memory search | `POST /api/memory/search` | RULES-012 | **EXISTS** (partial) |
| — Consolidation settings | Config | Auto-cleanup | **NEEDS UI** |
| **Execution Modes** | | MODE-001 to MODE-010 | |
| — Mode selector | Radio/dropdown | MODE-001, MODE-002 | **NEEDS UI** |
| — Planning vs Fast toggle | Toggle | MODE-003 | **NEEDS UI** |
| — Reasoning effort slider | Slider (low/med/high) | MODE-004 | **NEEDS UI** |
| — Model selector | Dropdown | MODE-005 | **EXISTS** (agent settings) |
| — Artifacts viewer | Output panel | MODE-007 | **NEEDS UI** |
| — Review policy | Radio buttons | MODE-008 | **NEEDS UI** |
| — Timeout controls | Input fields | MODE-010 | **NEEDS UI** |
| **Verification System** | | VERIFY-001 to VERIFY-009 | |
| — Verify loop toggle | Toggle | VERIFY-001 | **NEEDS UI** |
| — Linter config | Checkboxes | VERIFY-002 | **NEEDS UI** |
| — Type checker config | Checkboxes | VERIFY-003 | **NEEDS UI** |
| — Formatter config | Checkboxes | VERIFY-004 | **NEEDS UI** |
| — Security scanner | Checkboxes | VERIFY-005 | **NEEDS UI** |
| — Test runner config | Config form | VERIFY-006 | **NEEDS UI** |
| — Browser verify | Config form | VERIFY-007 | **NEEDS UI** |
| — Auto-fix toggle | Toggle | VERIFY-008 | **NEEDS UI** |
| — Build verify toggle | Toggle | VERIFY-009 | **NEEDS UI** |
| **Predicted Outputs & Cache** | | CACHE-001 to CACHE-005 | |
| — Prompt cache toggle | Toggle | CACHE-001 | **NEEDS UI** |
| — Predicted output config | Config form | CACHE-002 | **NEEDS UI** |
| — Semantic cache toggle | Toggle | CACHE-003 | **NEEDS UI** |
| — Cache invalidation | Config form | CACHE-004 | **NEEDS UI** |
| — Cache analytics | Dashboard cards | CACHE-005 | **NEEDS UI** |
| **Vector Store** | | VS-001 to VS-006 | |
| — Backend selector | Dropdown | VS-001 | **NEEDS UI** |
| — Chunking config | Config form | VS-002 | **NEEDS UI** |
| — File import | File upload | VS-003 | **NEEDS UI** |
| — Search settings | Config form | VS-004, VS-005 | **NEEDS UI** |
| — Expiration policies | Config form | VS-006 | **NEEDS UI** |

### P18: Files to Create/Modify

```text
webui/components/settings/rules/rules-editor.html       — NEW: Rules file editor
webui/components/settings/rules/rules-store.js          — NEW: Rules state
webui/components/settings/rules/hooks-editor.html       — NEW: Hooks config
webui/components/settings/rules/skills-editor.html      — NEW: Skills config
webui/components/settings/modes/modes-config.html       — NEW: Execution modes
webui/components/settings/modes/modes-store.js          — NEW: Modes state
webui/components/settings/verify/verify-config.html     — NEW: Verification settings
webui/components/settings/cache/cache-config.html       — NEW: Caching settings
webui/components/settings/cache/cache-analytics.html    — NEW: Cache stats
webui/components/settings/vector/vector-config.html     — NEW: Vector store config
webui/components/settings/vector/vector-store.js        — NEW: Vector state

```

---

## SUMMARY

### Totals: What Exists vs What Needs Building

| Category | Existing Components | New Components Needed | New Files |
| --- | --- | --- | --- |
| Command Center | 0 | 9 widgets | ~8 files |
| Chat & Conversations | 5 (chat, history, context, export, attachments) | 3 new panels | ~4 files |
| Messaging Gateway | 1 (webchat only) | 16 channel + gateway panels | ~19 files |
| Voice & Speech | 1 (browser speech) | 14 panels | ~14 files |
| Providers & Models | 1 (API key popup) | 8 sections | ~8 files |
| Service Tiers & Budget | 0 | 7 sections | ~6 files |
| Tools & Browser | 1 (file browser) | 11 sections | ~12 files |
| Agents & Subagents | 0 | 9 sections | ~10 files |
| Security & Permissions | 0 | 17 sections (incl. moderation) | ~15 files |
| Evaluation & Benchmarks | 0 | 10 sections | ~9 files |
| Prompt Templates | 0 | 6 sections | ~7 files |
| Image Generation | 1 (image viewer) | 8 sections | ~9 files |
| Batch Processing | 0 | 6 sections | ~7 files |
| Training & Fine-Tuning | 0 | 12 sections | ~11 files |
| Workflows | 1 (scheduler) | 10 sections | ~10 files |
| Deployment | 0 | 10 sections | ~10 files |
| MCP & Integrations | 1 (MCP settings) | 6 sections | ~5 files |
| Settings & Rules | 5 tabs (agent, external, MCP, dev, backup) | 20+ new sections | ~11 files |
| **TOTALS** | **~17 existing** | **~172 new sections** | **~175 new files** |

### Navigation Structure

The WebUI needs a new navigation system to accommodate 18 pages. Recommended approach:

```text
+-- Sidebar (left) ---------+
| [Logo] Fusion Swarms      |
|                            |
| * Dashboard (Home)         |  <-- PAGE 1: Command Center
| * Chat                     |  <-- PAGE 2: Chat (existing)
| * Messaging                |  <-- PAGE 3: Gateway channels
| * Voice                    |  <-- PAGE 4: Voice & Speech
|                            |
| -- AI & Models --          |
| * Providers                |  <-- PAGE 5: Provider management
| * Tiers & Budget           |  <-- PAGE 6: Service tiers
| * Prompts                  |  <-- PAGE 11: Templates
| * Evaluation               |  <-- PAGE 10: Benchmarks
|                            |
| -- Generation --           |
| * Image Gen                |  <-- PAGE 12: Image generation
| * Batch                    |  <-- PAGE 13: Batch processing
| * Training                 |  <-- PAGE 14: Fine-tuning
|                            |
| -- Automation --           |
| * Workflows                |  <-- PAGE 15: Visual workflows
| * Agents                   |  <-- PAGE 8: Subagents
| * Tools & Browser          |  <-- PAGE 7: Tool management
|                            |
| -- Infrastructure --       |
| * Deployment               |  <-- PAGE 16: Deploy/hosting
| * Security                 |  <-- PAGE 9: Permissions/audit
| * MCP                      |  <-- PAGE 17: Integrations
| * Settings                 |  <-- PAGE 18: Rules/modes/verify
|                            |
| [Chats List]               |  <-- Existing chat history
| [User] [Settings] [Logout] |
+----------------------------+

```

### API Endpoints Summary

| Category | Existing Endpoints | New Endpoints Needed |
| --- | --- | --- |
| Core/Chat/Files | ~40 endpoints | ~5 new |
| Messaging Gateway | ~5 endpoints (gateway_v1.py) | ~15 new (per-channel config) |
| Voice | ~15 endpoints (voice_v1.py) | ~5 new (realtime config) |
| Providers | 0 dedicated | ~10 new (provider management) |
| Tiers/Budget | 0 | ~6 new |
| Security | 0 dedicated | ~12 new |
| Evaluation | ~5 (eval_v1.py) | ~8 new |
| Prompts | 0 | ~8 new |
| Image Gen | ~3 (image_gen_v1.py) | ~5 new |
| Batch | ~3 (batch_v1.py) | ~4 new |
| Training | 0 | ~12 new |
| Workflows | ~5 (workflows_v1.py) | ~5 new |
| Deployment | 0 | ~10 new |
| MCP | ~4 (existing) | ~6 new |
| Settings/Rules | ~2 (settings get/set) | ~8 new |
| **TOTALS** | **~82 existing** | **~119 new** |

### Priority Build Order (Recommended)

**Phase A — Core Dashboard + Navigation**

1. Navigation restructure (sidebar with 18 pages)
2. Command Center (home dashboard)
3. Provider management (critical for all AI features)

**Phase B — Communication**

4. Messaging Gateway (12 channels)
5. Voice & Speech (profiles, wake word, realtime)

**Phase C — AI Features**

6. Prompt Templates
7. Image Generation
8. Evaluation & Benchmarks
9. Batch Processing

**Phase D — Automation**

10. Workflows (visual editor)
11. Agents & Subagents
12. Tools & Browser

**Phase E — Infrastructure**

13. Security & Permissions
14. Training & Fine-Tuning
15. Deployment
16. MCP & Integrations

**Phase F — Polish**

17. Settings & Rules expansion
18. Chat enhancements (branching, import)
19. Service Tiers & Budget

---

## End of WebUI Dashboard Blueprint
