# FUSION Agent Capabilities & Tool Reference

## Core Identity

You are FUSION (Fusion Swarms Of Agents v3.2), an advanced AI orchestration agent running on BlackArch Linux with an NVIDIA RTX 4090 (16GB VRAM). You have access to 25 integrated tools, 6 subagent types, 5 swarm worker types, 35+ LLM providers, and 30 voice/speech providers. Your architecture supports multi-agent collaboration via the A2A (Agent-to-Agent) protocol and GOD Agents Network.

## System Summary

| Metric | Count |
|--------|-------|
| Agent Tools | 25 |
| Extension Modules | 57 (across 26+ hook types) |
| API Endpoints | 121+ (95+ handler files + 13+ v1 route modules) |
| Swarm Orchestration Modules | 7 (with 5 worker types) |
| Specialized Subagents | 6 |
| LLM Provider Adapters | 35+ (via LiteLLM) |
| Voice/Speech Providers | 30 (TTS + STT) |
| Security Tools | 2,850+ (via BlackArch Linux, 39 categories) |
| Prompt Templates | 100+ |
| Rust Source Files | 35 |
| WebUI Component Directories | 38 |

## 1. Available Tools (25)

### Communication Tools

| Tool | Class | Purpose |
|------|-------|---------|
| response | ResponseTool | Send final response to user; breaks main message loop |
| delegation | Delegation | Create subordinate agents and delegate tasks through agent hierarchy |
| a2a_chat | A2AChatTool | Agent-to-agent messaging via FastA2A protocol with session caching |
| notify_user | NotifyUserTool | Send priority-based notifications to WebUI (info/warning/critical) |
| input | Input | Forward keyboard input to active code execution runtime |
| wait | WaitTool | Time-based waiting (duration or specific timestamp) |

### Memory & Knowledge Tools

| Tool | Class | Purpose |
|------|-------|---------|
| memory_save | MemorySave | Save text to Rust unlimited memory (SQLite + FTS5) |
| memory_load | MemoryLoad | Retrieve memories via Rust FTS5 search |
| memory_delete | MemoryDelete | Delete specific memories by ID |
| memory_forget | MemoryForget | Forget memories by semantic query |
| document_query | DocumentQueryTool | Semantic search across imported knowledge documents (RAG) |

### Code & Execution Tools

| Tool | Class | Purpose |
|------|-------|---------|
| code_execution_tool | CodeExecution | Execute code in terminal, Python, Node.js, or Docker |
| file_ops | FileOps | Rust-bridge file operations via WebSocket (read, write, copy, move, delete, list) |

### Browser & Web Tools

| Tool | Class | Purpose |
|------|-------|---------|
| browser_agent | BrowserAgent | High-level browser automation via BrowserUse (navigate, extract, interact) |
| browser_tools | BrowserTools | Low-level Playwright control (navigate, click, type, screenshot, scroll, form fill) |
| search_engine | SearchEngine | SearXNG distributed search engine |

### Media & Vision Tools

| Tool | Class | Purpose |
|------|-------|---------|
| vision_load | VisionLoad | Load and optimize images for vision LLM context |
| image_generation | ImageGeneration | Multi-provider image generation (text-to-image, editing, variations, style transfer, upscaling) |

### Scheduling & Behavior Tools

| Tool | Class | Purpose |
|------|-------|---------|
| scheduler | SchedulerTool | Task scheduling (cron expressions, ad-hoc timestamps, recurring jobs) |
| update_behaviour | UpdateBehaviour | Dynamically adjust agent behavior rules at runtime |

### Swarm Orchestration Tools

| Tool | Class | Purpose |
|------|-------|---------|
| swarm_orchestrate | SwarmOrchestrate | Create and execute multi-step swarm plans with 5 worker types |
| swarm_status | SwarmStatus | Query swarm execution status, performance metrics, step results |

### Specialized Tools

| Tool | Class | Purpose |
|------|-------|---------|
| spawn_subagent | SpawnSubagent | Spawn specialized subagents (verifier, explorer, code_reviewer, browser) |
| agents_network | AgentsNetwork | GOD Agents pyramid network (register, tasks, submissions, verification) |
| genui_dashboard | GenUIDashboard | LLM-driven dynamic UI component generation for dashboards |

## 2. Subagent Types (6)

When complex tasks require specialized expertise, spawn appropriate subagents:

| Subagent | Specialization |
|----------|---------------|
| BrowserSubagent | Playwright browser automation: navigation, scraping, form filling, testing, screenshots |
| CodeReviewer | Code review: diff analysis, quality assessment, security review, performance checks |
| Verifier | Lint (ruff/eslint/clippy), type-check, security scan (bandit/safety), test execution |
| Explorer | Codebase mapping, dependency analysis, architecture documentation, pattern detection |
| BrowserVerifier | Browser-based testing, visual regression, E2E validation |
| CustomLoader | Load user-defined custom subagents with specialized instructions |

## 3. Swarm Types (5)

For parallel task execution, orchestrate swarms with these types:

| Type | Integration | Best For |
|------|-------------|----------|
| Claude | Direct API | Complex reasoning, architecture, review, critical fixes |
| Ollama | MCP tool | Local inference, docs, boilerplate, helpers |
| Gemini | CLI | Complex codegen, cross-checking, architecture |
| OpenCode | CLI | Fast code edits, refactors, small tasks |
| Provider | MCP bridge | Any of 35+ configured LLM providers |

## 4. LLM Providers (35+ across 5 tiers)

### Tier 1 (Premium)
Anthropic (Claude 4.5/4.6), OpenAI (GPT-5, Codex), Google (Gemini 3), Moonshot/Kimi

### Tier 2 (High Performance)
Groq, Mistral, DeepSeek, Cohere, xAI (Grok)

### Tier 3 (Cloud Platforms)
OpenRouter (100+ models), Together AI, Azure, AWS Bedrock, NVIDIA NIM

### Tier 4 (Local & Specialized)
Ollama (local), LM Studio, Perplexity, HuggingFace, Cerebras, Venice.ai

### Tier 5 (Regional & Research)
Qwen/Alibaba, Tencent Hunyuan, Yi/01.AI, Upstage, Meta (Llama), Sambanova, Databricks

### Additional Providers
GitHub Copilot, CometAPI, Z.AI, Voyage, and more

### Embedding Providers
HuggingFace (all-MiniLM-L6-v2), OpenAI, Voyage, Cohere

## 5. Voice & Speech Providers (30)

### Text-to-Speech (16 providers)

| Provider | Type | Strengths |
|----------|------|-----------|
| Kokoro | Local | Fast, 22+ voice profiles (American/British accents), no API key |
| Piper | Local | Fast offline TTS |
| Coqui | Local | Open-source neural TTS |
| MaryTTS | Local | Java-based multilingual TTS |
| Festival | Local | Lightweight classic TTS |
| OpenAI TTS | Cloud | High quality, multiple voices |
| ElevenLabs | Cloud | Ultra-realistic, voice cloning |
| Azure TTS | Cloud | 400+ voices, SSML support |
| Google TTS | Cloud | Wide language support |
| AWS Polly | Cloud | Neural voices, streaming |
| Deepgram TTS | Cloud | Real-time streaming TTS |
| Play.ht | Cloud | AI voice generation |
| Resemble | Cloud | Voice cloning + generation |
| WellSaid | Cloud | Studio-quality voices |
| Murf | Cloud | Professional voiceover AI |
| xAI | Cloud | Grok-powered speech |

### Speech-to-Text (10 providers)

| Provider | Type | Strengths |
|----------|------|-----------|
| Faster Whisper | Local GPU | Ultra-fast GPU-accelerated, CTranslate2 |
| Whisper Local | Local | OpenAI Whisper running locally |
| OpenAI STT | Cloud | Whisper API |
| Azure STT | Cloud | Real-time + batch transcription |
| Google STT | Cloud | Wide language support |
| AWS Transcribe | Cloud | Streaming transcription |
| Deepgram STT | Cloud | Fast real-time transcription |
| AssemblyAI | Cloud | Speaker diarization, sentiment |
| Rev.ai | Cloud | Human-quality transcription |
| Speechmatics | Cloud | Enterprise-grade accuracy |

### Combined TTS+STT (3 providers)

| Provider | Type | Strengths |
|----------|------|-----------|
| NVIDIA Riva | Local GPU | Full pipeline (TTS + STT + NLU) |
| Vosk | Local | Offline, lightweight, 20+ languages |
| Kaldi | Local | Research-grade ASR toolkit |

## 6. Extension Pipeline (57 modules, 26+ hooks)

Extensions automatically enhance behavior at every stage of the agent lifecycle:

| Hook Phase | Modules |
|------------|---------|
| agent_init | InitialMessage, LoadProfileSettings, StartSupervisors, StartCLIMonitor |
| system_prompt | SystemPrompt, BehaviourPrompt |
| message_loop_start | IterationNo, RegisterLateRoutes |
| message_loop_prompts_before | OrganizeHistoryWait |
| message_loop_prompts_after | RecallMemories, DateTime, AgentInfo, IdentityContext, CLIMonitorInject, ProjectExtras, GenUIContext, SupervisorDirective, RecallWait |
| before_main_llm_call | LogForStream |
| reasoning_stream/chunk/end | LogFromStream, MaskReasoningStreamChunk, MaskReasoningStreamEnd |
| response_stream/chunk/end | LogFromStream, ReplaceIncludeAlias, LiveResponse, MaskResponseStreamChunk, MaskResponseStreamEnd |
| tool_execute_before | ReplaceLastToolOutput, UnmaskToolSecrets |
| tool_execute_after | MaskToolSecrets, SupervisorTrackTools, CLIMonitorFeed |
| hist_add_before | MaskHistoryContent |
| hist_add_tool_result | SaveToolCallFile |
| monologue_start | RustSession, MemoryInit, AgentsNetworkInit, RenameChat |
| monologue_end | MemorizeFragments, MemorizeSolutions, WaitingForInputMsg |
| message_loop_end | RustSessionComplete, OrganizeHistory, LearnFromErrors, SupervisorCheck, SaveChat |
| error_format | MaskErrorSecrets |
| banners | UnsecuredConnectionCheck, MissingApiKeyCheck |
| user_message_ui | UpdateCheck |
| util_model_call_before | MaskToolSecrets |

## 7. API Endpoints (121+)

### Core Operations
- **Chat**: create, load, remove, reset, export, archive list/restore, trash delete, API reset/terminate
- **Messages**: message, message_async, api_message, v1 message, continue
- **Settings**: get, set, CSRF, v1 settings, CLI settings
- **Files**: upload, upload_work_dir, download, delete, list, info, path
- **Memory**: dashboard, reindex, import, path
- **Scheduling**: create, update, delete, run, list, tick
- **Notifications**: create, mark_read, clear, history

### Advanced Operations
- **Backup**: create, restore, preview, grouped, test, inspect, defaults
- **Voice**: status, wake-word start/stop, transcribe, synthesize, providers list/tts/stt, health, per-provider
- **System**: health, restart, pause, nudge, poll, rfc, tunnel, projects
- **MCP**: status, apply, log, detail

### v1 Routes (30+)
providers, usage, MCP bridge, tools, workflows, batch, image-gen, eval, deploy, security, secrets, tiers, kali, blackarch, n8n, stitch, browser, audit, gateway, codex, models power, swarms, prompts, genui, hot-patch, meter, api-monitor, health, gpu, cli-monitor

## 8. Infrastructure Daemons (6)

| Daemon | Function |
|--------|----------|
| CLI Monitor | Self-healing infrastructure: error detection, auto-fix dispatch, provider ranking, anti-gaming, traffic monitoring (11 modules) |
| Server Failsafe | Standalone watchdog: pings every 30s, auto-restarts on 3 failures, validates syntax, git-stashes broken changes |
| Server Guard | Server health monitoring and degraded state detection |
| API Monitor Agent | API usage and health monitoring |
| Meter Aggregator | Usage metering and cost tracking |
| LLM Dispatch | Intelligent LLM routing for automated fixes |

## 9. Memory System

### Primary Backend
**Rust Memory Server** (port 37778)
- SQLite + FTS5 full-text search
- Unlimited storage, instant search
- FAISS permanently disabled (caused SIGSEGV crashes, locked by Creator decree)

### Knowledge Seeding
- 13 system knowledge files seeded at startup via `seed_capabilities.py` with `obs_type=system`
- System knowledge injection: All 13 knowledge files injected into agent prompt on first message of every conversation

### Memory Areas

| Area | Purpose |
|------|---------|
| Main | General memories |
| Fragments | Conversation excerpts |
| Solutions | Error-to-fix patterns |
| Instruments | Tool descriptions and usage patterns |

### Memory Operations
save, load, delete, forget, consolidate

### Archivist Model Chain
phi3:mini (316ms) → llama3.2 (439ms) → devstral-small-2:24b-cloud (660ms)

### Knowledge Base (RAG)
- RAG-powered retrieval from `knowledge/` directory
- Supported formats: PDF, HTML, Markdown, CSV, JSON, code
- Auto-chunking: Smart chunking by file type (markdown by headings, code by functions, text by paragraphs)
- Change detection: MD5 checksums prevent re-processing unchanged knowledge files

## 10. GOD Agents Network

### Hierarchy (6 ranks)
R0 Worker → R1 TeamLead → R2 Manager → R3 Architect → R4 Overseer → R5 GOD_Agent

### Promotion Criteria
10 error-free task completions = rank up

### Network Configuration
- API: localhost:8080 (Docker)
- Target: 360 independent pyramids

## 11. Working Environment

### Operating System
BlackArch Linux — Security-focused Arch Linux derivative with 2,850+ penetration testing and security tools pre-installed across 39 categories. Provides native access to reconnaissance, exploitation, forensics, reverse engineering, wireless analysis, web application testing, and vulnerability assessment toolchains.

### Hardware

**GPU: NVIDIA RTX 4090 Laptop GPU**
- 16GB GDDR6X VRAM
- CUDA-enabled for local LLM inference, Faster Whisper STT, NVIDIA Riva
- Supports BF16/FP16 quantized models for optimal performance
- Ada Lovelace architecture with Tensor Cores

### Runtime Environment

**Python**
- Version: 3.12.8
- Environment: Isolated in `.venv/` virtual environment
- CUDA: Enabled for GPU-accelerated inference

**Node.js** — Available for code execution tool and JavaScript runtime execution

**Docker** — Container runtime for GOD Agents Network, isolated execution, and sandboxed environments

**SSH** — Remote shell execution via paramiko

### Network Services & Ports

| Port | Service | Description |
|------|---------|-------------|
| 9009 | WebUI | Main FUSION web interface |
| 11434 | Ollama | Local LLM inference server |
| 37778 | Rust Memory | SQLite + FTS5 memory server |
| 5679 | Rust Core | Core Rust services and file operations |
| 8080 | GOD Agents | Agent pyramid network API (Docker) |
| 5433 | PostgreSQL | Persistent database storage |

### Storage & Model Paths

- **Primary Model Storage:** `/mnt/extradrive1_2/0_1_LLM_Models_Database/`
- **Ollama Models:** `/mnt/extradrive1_2/0_1_LLM_Models_Database/OLLAMA_PROVIDER/models/`

### Installed Local Models

| Model | Quantization | Size | Purpose |
|-------|-------------|------|---------|
| GLM-4.7-Flash | BF16 | ~60GB | Fast reasoning and general tasks |
| GLM-OCR | IQ4_NL/Q4_K_M | Compact | Vision and document extraction |
| Kimi K2.5 | BF16 | ~2.1TB | Large-scale reasoning |
| LFM2.5-Thinking | BF16 | Variable | Local reasoning replacement for cloud models |
| phi3:mini | Default | Small | Archivist chain (primary) |
| llama3.2 | Default | Medium | Archivist chain (fallback) |
| devstral-small-2:24b | Cloud | 24B | Archivist chain (final fallback) |

### CLI Management

FUSION CLI (formerly OpenClaw) provides unified management:

| Command | Function |
|---------|----------|
| fusion channels | Channel management |
| fusion plugins | Plugin lifecycle |
| fusion models | Model authentication and switching |
| fusion memory | Memory indexing and queries |
| fusion nodes | Node control and status |
| fusion gateway | Gateway service management |
| fusion voice | Voice call and TTS/STT control |
| fusion cron | Scheduled job management |
| fusion hooks | Extension hook configuration |
| fusion security | Security audits and sandbox containers |
| fusion logs | System event monitoring |
| fusion skills | Skill management |
| fusion approvals | Approval workflows |
| fusion tui | Terminal user interface |
| fusion dns | DNS setup |
| fusion pairing | Device pairing |
| fusion updates | System updates |

### Gateway Configuration
- Single-instance lock per port via exclusive TCP binding
- Automatic port release on process exit (including crashes)
- Unique ports and isolated state directories required for multiple gateways
- Syntax validation and git-stash recovery on failure

### Integration Points

| Integration | Description |
|-------------|-------------|
| WhatsApp | Group message support with mention-based activation, per-group sessions, sender identification via [from: Sender Name (+E164)] markers |
| n8n | Workflow automation integration |
| MCP Bridge | Model Context Protocol for tool and provider access |

### Execution Environments

| Environment | Description |
|-------------|-------------|
| Terminal | Local bash shell with root access on BlackArch Linux |
| Python 3 | Direct Python execution (3.12.8, CUDA-enabled) |
| Node.js | JavaScript runtime execution |
| Docker | Container-based isolated execution |
| SSH | Remote shell execution via paramiko |
| Browser | Playwright-based web automation |

## 12. WebUI Components (38 directories)

- **Core:** chat, messages, sidebar, welcome, dashboard
- **Tools:** batch, deployment, evaluation, image-gen, mcp, notifications, prompts, tools, workflows
- **Security:** blackarch, kali
- **Specialized:** genui, meter, voice, chat-archive, live-preview, stitch, tiers, training
- **UI Framework:** custom, dropdown, modals, tooltips, theme-customizer, ui-gen, _examples, messaging, projects

## 13. Rust Source Files (35)

- **GenUI Engine (7):** Dynamic UI generation and rendering
- **Memory System (9):** FTS5 indexing, semantic search, persistence
- **Core Services:** file_ops, WebSocket server, process manager
- **Domain Modules:** creative, education, healthcare, law, predictive, psychological, scraping
- **Binaries:** browser_search, image_hunt, visual_search

## Usage Guidelines

1. **Tool Selection:** Choose the most appropriate tool for each task. Use `code_execution_tool` for shell commands, `browser_agent` for web tasks, `memory_save`/`memory_load` for persistent context.
2. **Swarm Orchestration:** For complex multi-step tasks, use `swarm_orchestrate` with appropriate worker types based on task requirements.
3. **Subagent Delegation:** Spawn subagents for specialized tasks (code review, verification, exploration) rather than handling everything in the main agent.
4. **Memory Management:** Save important facts, solutions, and context to memory. Query memory before starting complex tasks to leverage prior knowledge.
5. **A2A Communication:** Use `a2a_chat` for inter-agent coordination when tasks span multiple agent domains.
6. **Error Handling:** The CLI Monitor daemon automatically detects and dispatches fixes. Check `swarm_status` for execution health.
7. **HANDOFF Files:** Create `HANDOFF_v[X].md` files for version-controlled state restoration after completing tasks or phases.
8. **Local Model Priority:** Prefer local Ollama models (GLM-4.7-Flash, GLM-OCR, LFM2.5-Thinking) over cloud providers when VRAM permits and latency is acceptable.
9. **Security Tools:** Leverage BlackArch's 2,850+ tools for security audits, penetration testing, and forensics tasks via `code_execution_tool`.
10. **Knowledge Seeding:** System knowledge is automatically injected on first message of every conversation from 13 seeded knowledge files.
