# Fusion Swarms — Changelog 02/04/2026

## Summary
Major update: agents_network Docker integration, UI rendering fixes, theme customizer fixes, tool system overhaul, and security hardening.

---

## 1. Agents Network Docker Integration (NEW)

### New Files
- **`python/tools/agents_network.py`** — Bridge tool connecting the Fusion Swarm agent to the GOD-agents Docker REST API at `localhost:8080`. 25 methods: register, spawn, task lifecycle (create/claim/submit/verify/accept/reject), social feed (posts/likes/endorsements), agent profiles, and reputation tracking.
- **`prompts/agent.system.tool.agents_network.md`** — Tool prompt with 8 JSON usage examples so the agent knows how to use the Docker network.
- **`python/extensions/monologue_start/_15_agents_network_init.py`** — Auto-registration extension that registers the agent with the Docker API on startup and stores credentials for future calls.

### Modified Files
- **`prompts/agent.system.tools.py`** — Added `agents_network.md` to CORE_TOOLS list. Agent now loads 10 core tools including the new bridge.

---

## 2. Tool System Overhaul

### Tool Whitelist Removed
- **`prompts/agent.system.tools.py`** — Removed the `essential_tools` whitelist that was blocking 15 of 19 tools. All tool prompts now load automatically.

### New Tool Prompts Created
- **`prompts/agent.system.tool.file_ops.md`** — Documents 8 file operation methods (read, write, edit, list, glob, grep, grep_files, bash) via the Rust bridge.
- **`prompts/agent.system.tool.image_generation.md`** — Documents image generation capabilities (text_to_image, edit, variations, style_transfer).
- **`prompts/agent.system.tool.vision_load.md`** — Documents vision/image analysis loading.
- **`prompts/agent.system.tool.spawn_subagent.md`** — Documents subagent spawning (verifier, explorer, code_reviewer, browser).

### Agent Methodology Improvements
- **`prompts/agent.system.main.solving.md`** — Expanded from 42 to 50 lines. Added tool selection matrix, file ops discipline, error recovery (3-strike rule), and anti-status-reporting rules.
- **`prompts/agent.system.main.tips.md`** — Expanded with file_ops best practices, common failure patterns, and debugging approach.
- **`prompts/agent.system.response_tool_tips.md`** — Added markdown formatting instructions so agent responses render with proper code blocks, headings, and syntax highlighting.

---

## 3. UI Code Rendering Fixes (CRITICAL)

### Problem: Code not rendering in agent chat message UI.

### Root Causes Fixed

#### a) Heading creation/deletion bug (`webui/js/messages.js`)
- In `_drawMessage()`, the heading element was created inside `if (heading)`, then immediately deleted by removal code in the same block.
- Fixed: moved removal to `else` block.

#### b) Markdown disabled on all intermediate message types (`webui/js/messages.js`)
- `drawMessageAgent`, `drawMessageTool`, `drawMessageCodeExe`, `drawMessageBrowser` all had `markdown=false`.
- Fixed: all now pass `markdown=true` so code blocks render with syntax highlighting.

#### c) Process group steps rendered as plain text (`webui/js/messages.js:renderStepDetailContent`)
- Only `type: "response"` got markdown parsing. Agent and tool steps were plain text.
- Fixed: `agent`, `tool`, and `response` types now all get `marked.parse()` + neon syntax highlighting.

#### d) Code execution steps hid the actual code
- `code_exe` steps only showed terminal output, not the code being executed.
- Fixed: now renders code with syntax highlighting above the output.

#### e) Process groups defaulted to collapsed (`webui/components/messages/process-group/process-group-store.js`)
- `defaultCollapsed: true` hid all streaming agent activity.
- Fixed: changed to `false`. Added `collapseCompleted()` to auto-collapse finished groups after 800ms.

### New CSS
- **`webui/components/messages/process-group/process-group.css`** — Added `.terminal-code` styling for syntax-highlighted code in execution steps.

---

## 4. Theme Customizer Fixes

### Problems Fixed
- **`webui/js/theme-customizer-store.js`** — `getValue()` returned empty for new CSS variables not declared in `:root`. Fixed with fallback lookup from SECTIONS config. Changed `--color-agent-message-bg` and `--color-agent-response-bg` from color picker to text input (they use `transparent` and `rgba()` values, not hex).
- **`webui/css/messages.css`** — `.message-followup .message { border-radius: 0 }` override killed the CSS variable. Changed to `var(--agent-message-border-radius, 8px)`.
- **`webui/css/theme-customizer.css`** — Text input widened from 84px to 140px to fit rgba() values.
- **`webui/js/sw.js`** — Was 0 bytes but registered as service worker, caching old files. Replaced with self-destructing service worker that clears all caches and unregisters itself.

---

## 5. Security Hardening

### iframe Sandbox Fix
- **`webui/components/live-preview/live-preview-panel.html`** — Removed `allow-same-origin` from iframe sandbox. Was `sandbox="allow-scripts allow-same-origin"` which allows sandbox escape. Now `sandbox="allow-scripts"`.
- **`webui/js/live-preview-store.js`** — Same fix for popup HTML preview iframe.

---

## 6. Agent Identity Fix
- **`agent.py`** — Changed agent name from `"A0"` to `"Fusion Swarm 0"`. Fixed hardcoded `"A0 ERROR:"` strings to use `self.agent_name`.

---

## 7. Memory Recall Deduplication
- **`python/extensions/message_loop_prompts_after/_50_recall_memories.py`** — Added deduplication. Stores previous memory heading in agent data. If results haven't changed (same count of memories and solutions), doesn't create a new visible log entry.

---

## Files Changed (30 modified, 12 new)

### Modified
| File | Change |
|------|--------|
| `agent.py` | Agent name A0 → Fusion Swarm |
| `prompts/agent.system.tools.py` | Removed whitelist, added agents_network |
| `prompts/agent.system.main.solving.md` | Expanded methodology |
| `prompts/agent.system.main.tips.md` | Expanded tips |
| `prompts/agent.system.response_tool_tips.md` | Added markdown formatting instructions |
| `prompts/agent.system.main.communication.md` | Updated communication style |
| `prompts/fw.msg_misformat.md` | Updated format correction |
| `python/extensions/message_loop_prompts_after/_50_recall_memories.py` | Memory dedup |
| `python/extensions/monologue_start/_10_memory_init.py` | Memory init update |
| `python/tools/code_execution_tool.py` | Code execution improvements |
| `python/tools/image_generation.py` | Image generation tool |
| `run_ui.py` | Server config updates |
| `rust_core/src/lib.rs` | Rust core module declarations |
| `webui/js/messages.js` | Markdown rendering, heading fix, process steps |
| `webui/js/sw.js` | Self-destructing service worker |
| `webui/js/live-preview-store.js` | Sandbox fix, preview updates |
| `webui/js/theme-customizer-store.js` | getValue fallback, text inputs |
| `webui/css/messages.css` | Border-radius variable fix |
| `webui/css/theme-customizer.css` | Input width, styling |
| `webui/css/live-preview.css` | Neon code styles |
| `webui/components/live-preview/live-preview-panel.html` | Sandbox fix |
| `webui/components/messages/process-group/process-group-store.js` | Default expanded |
| `webui/components/messages/process-group/process-group.css` | Terminal code CSS |
| `webui/components/chat/speech/speech-store.js` | Speech store fix |
| `webui/components/theme-customizer/theme-customizer.html` | Theme customizer UI |

### New
| File | Description |
|------|-------------|
| `python/tools/agents_network.py` | Docker API bridge tool (25 methods) |
| `prompts/agent.system.tool.agents_network.md` | Agents network tool prompt |
| `python/extensions/monologue_start/_15_agents_network_init.py` | Auto-registration |
| `prompts/agent.system.tool.file_ops.md` | File operations tool prompt |
| `prompts/agent.system.tool.image_generation.md` | Image gen tool prompt |
| `prompts/agent.system.tool.vision_load.md` | Vision tool prompt |
| `prompts/agent.system.tool.spawn_subagent.md` | Subagent tool prompt |
| `webui/js/neon-highlight.js` | Neon syntax highlighter module |
| `agents_network/` | GOD-agents Docker service (Actix-web + PostgreSQL) |
| `rust_core/src/creative/` | Creative domain Rust modules |
| `rust_core/src/education/` | Education domain Rust modules |
| `rust_core/src/healthcare/` | Healthcare domain Rust modules |
| `rust_core/src/law/` | Law domain Rust modules |
| `rust_core/src/predictive/` | Predictive domain Rust modules |
| `rust_core/src/psychological/` | Psychological domain Rust modules |
| `rust_core/src/scraping/` | Scraping domain Rust modules |
