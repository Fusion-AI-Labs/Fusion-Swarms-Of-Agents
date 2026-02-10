# Fusion Swarms Of Agents — Architecture & Infrastructure Knowledge

This document describes the system architecture, infrastructure, and how all components connect. Updated 2026-02-07.

## System Architecture

### Python Backend (Flask + SocketIO)
- **Server**: Flask on port 9009 with Flask-SocketIO (threading async mode)
- **WebSocket**: Socket.IO with websocket transport preference, 10s ping interval
- **API Layer**: 121+ REST endpoints via 95+ handler files + 13+ v1 route modules
- **Agent Core**: Message loop with extension pipeline (57 modules), tool execution (26 tools), memory system
- **Providers**: 35 LLM providers via LiteLLM abstraction + 30 voice/speech providers
- **CLI Monitor**: Self-healing daemon with 11 modules (error detection, auto-fix, provider ranking, traffic monitoring)
- **Server Failsafe**: Standalone watchdog daemon (stdlib only, no project imports)

### Rust Backend (rust_core)
- **Framework**: Actix-web 4 with SQLite (via rusqlite) for memory, GenUI, file ops
- **Modules**: 35 source files across GenUI, memory, file_ops, WebSocket, process management, and domain modules
- **GenUI Engine**: Content analyzer → layout engine → component catalog → validator → API
- **Memory System**: FTS5 full-text search, context management, timeline queries, settings store
- **File Operations**: Read, write, edit operations via WebSocket bridge
- **Port**: 5679 for WebSocket bridge to Python layer

### WebUI
- **Framework**: Alpine.js with 56+ stores, no build step (vanilla JS served as static files)
- **Transport**: Socket.IO real-time updates
- **Components**: 38 component directories (agents, chat, genui, memory, meter, providers, security, settings, sidebar, voice, etc.)
- **Layout**: KDE-style window manager with draggable/resizable dashboard windows
- **Themes**: desktop-pro-theme.css (dp-*) primary, fusion-plasma-theme.css (fp-*) legacy
- **Icons**: Material Symbols Outlined
- **Message Rendering**: Marked.js markdown + neon syntax highlighting + KVP formatted values

### Voice/Speech System
- **Directory**: `python/voice/` — 30 provider adapters
- **TTS**: 16 providers (Kokoro local, OpenAI, ElevenLabs, Azure, Google, AWS Polly, Piper, Coqui, MaryTTS, Festival, Deepgram, Play.ht, Resemble, WellSaid, Murf, xAI)
- **STT**: 10 providers (Faster Whisper GPU, Whisper local, OpenAI, Azure, Google, AWS Transcribe, Deepgram, AssemblyAI, Rev.ai, Speechmatics)
- **Combined**: 3 providers (NVIDIA Riva, Vosk, Kaldi)
- **Additional**: Wake word detection, WebRTC, screen capture, camera, location, notifications

### GenUI System
- **Python**: `python/genui/llm_bridge.py` — LLM-driven UI component selection (11 component categories)
- **Rust**: `rust_core/src/genui/` — Content analyzer, layout engine, component catalog, validator, API, protocol
- **WebUI**: `webui/components/genui/` — Frontend rendering of generated UI components
- **Tool**: `genui_dashboard` — Agent tool for generating dynamic dashboard content

### CLI Monitor & Self-Healing Infrastructure
- **Daemon**: `python/cli_monitor/daemon.py` (CLIMonitorDaemon singleton) — Main monitoring loop
- **Book**: `python/cli_monitor/book.py` — Persistent JSON documentation + auto-generated Markdown book
- **Error Detection**: `python/cli_monitor/error_detector.py` — Severity classification + pattern-based fix suggestions
- **Traffic Monitor**: `python/cli_monitor/traffic_monitor.py` — Ring buffer events, aggregated stats, anomaly detection
- **Provider Ranker**: `python/cli_monitor/provider_ranker.py` — Performance tracking and ranking
- **Anti-Gaming**: `python/cli_monitor/anti_gaming.py` — Detects suspicious agent behavior
- **Server Guard**: `python/cli_monitor/server_guard.py` — Server health watchdog
- **API Monitor**: `python/cli_monitor/api_monitor_agent.py` — API usage and health monitoring
- **LLM Dispatch**: `python/cli_monitor/llm_dispatch.py` — Intelligent routing for automated fixes
- **Tool Bridge**: `python/cli_monitor/tool_bridge.py` — Tool execution bridge
- **Extension Integration**: `_73_cli_monitor_inject.py` injects CLI monitor advice into agent prompts; `_52_cli_monitor_feed.py` feeds tool results back

### Infrastructure
- **OS**: BlackArch Linux (Arch-based, rolling release, 2,850+ security tools)
- **GPU**: NVIDIA RTX 4090 Laptop (16GB VRAM) with CUDA
- **Docker**: Multi-stage builds via DockerfileLocal
- **PostgreSQL**: Via docker-compose for god_agent_network (port 5433)

## Port Map
| Port | Service | Status |
|------|---------|--------|
| 9009 | Flask WebUI + API + Socket.IO | RUNNING |
| 11434 | Ollama (local LLM inference) | RUNNING |
| 5679 | Rust core (file_ops + memory + GenUI bridge) | AVAILABLE |
| 5433 | PostgreSQL (god_agent_network) | DOCKER |
| 8080 | GOD Agents API (Rust/Actix) | DOCKER |
| 5000 | RFC HTTP | AVAILABLE |
| 55022 | RFC SSH | AVAILABLE |

## Memory System Architecture
- **Vector DB**: FAISS (Facebook AI Similarity Search) — IndexFlatIP with cosine similarity
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2 (384-dimensional), cached in memory/embeddings/
- **Rust Memory**: FTS5 full-text search, context management, timeline queries (unlimited storage)
- **Memory Areas**: Main (general), Fragments (conversation), Solutions (problem patterns), Instruments (tool descriptions)
- **Knowledge Base**: Documents auto-imported from `knowledge/` directory, indexed into FAISS
- **Recall Pipeline**: Async with 30s overall timeout
  - Query generation by utility LLM (15s timeout, fallback to raw input)
  - FAISS similarity search (10s timeout, threshold 0.4)
  - Hybrid search: Vector similarity + BM25 keyword search
  - Results injected into agent's next prompt
- **Change Detection**: MD5 checksums in knowledge_import.json prevent re-processing
- **Auto-Chunking**: Smart chunking by file type (markdown by headings, code by functions, text by paragraphs, ~500 token chunks with 50-token overlap)

## Extension Pipeline
26+ hook types with 57 implementation modules fire at every stage of the agent lifecycle:
- Agent initialization → system prompt building → message loop start
- Prompt enrichment (memories, datetime, agent info, project context, CLI monitor, GenUI context, supervisor directive)
- Before/during/after LLM calls and streaming (with secret masking at every stage)
- Tool execution wrapping (secret masking/unmasking, supervisor tracking, CLI monitor feed)
- History management and chat persistence
- Monologue end (memory storage, solution capture)
- Error formatting, banners, update checks, utility model call preparation

## MCP Hub
Model Context Protocol federation:
- **Ollama MCP Server** — Exposes local Ollama models as MCP tools
- **Provider MCP Bridge** — Exposes all 35+ configured providers as MCP tools
- Dynamic model discovery and routing
- External MCP servers configurable via settings

## Security Architecture
- CSRF protection on all mutating endpoints
- Secret masking in all streams, logs, history, and errors (7 masking extensions)
- Session-based authentication with configurable login
- API key authentication for external access
- Loopback address restriction for sensitive endpoints
- Rate limiting per provider
- Circuit breaker for failing providers
- Audit logging for all tool operations
- Anti-gaming detection for suspicious agent behavior

## Agent Profiles
| Profile | Purpose |
|---------|---------|
| `fusion_swarms` | Default — full-capability orchestrator |
| `developer` | Code-focused development agent |
| `researcher` | Research methodology agent |
| `hacker` | Security/penetration testing agent |
| `default` | Minimal general-purpose agent |

## File Structure
```
/
├── agents/               # Agent profiles (fusion_swarms, developer, hacker, etc.)
├── conf/                 # Configuration (model_providers.yaml)
├── knowledge/            # Knowledge base (custom/ and default/, 4 areas each)
├── memory/               # FAISS vector indexes + embeddings cache
├── prompts/              # 100+ prompt templates
├── python/
│   ├── api/              # 95+ API endpoint handler files + 13+ v1 route modules
│   ├── cli_monitor/      # Self-healing infrastructure (11 modules)
│   ├── extensions/       # 57 extension modules (26+ hook types)
│   ├── genui/            # GenUI LLM bridge
│   ├── helpers/          # 90+ utility modules
│   ├── mcp_hub/          # MCP server/bridge
│   ├── providers/        # 35 LLM provider adapters
│   ├── subagents/        # 6 specialized subagents
│   ├── swarms/           # Swarm orchestration (7 modules)
│   ├── tools/            # 26 agent tools
│   └── voice/            # Voice system (30 providers + wake word + WebRTC)
├── rust_core/            # Rust backend (35 source files: GenUI, memory, file_ops, WebSocket)
├── webui/                # Alpine.js UI (38 component dirs, 56+ stores)
├── agent.py              # Agent core
├── initialize.py         # Startup sequence
├── models.py             # LLM routing via LiteLLM
├── run_ui.py             # Server entry point
└── server_failsafe.py    # Standalone watchdog daemon
```
