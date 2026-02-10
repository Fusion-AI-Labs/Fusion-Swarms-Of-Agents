<p align="center">
  <img src="webui/img/logo_icon.png" alt="Fusion Swarms Logo" width="120" />
</p>

<h1 align="center">Fusion Swarms Of Agents</h1>

<p align="center">
  <strong>A full-stack, multi-agent AI orchestration platform with swarm intelligence, self-healing infrastructure, and 35+ LLM provider integrations.</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#agent-tools">Agent Tools</a> •
  <a href="#swarm-orchestration">Swarm Orchestration</a> •
  <a href="#god-agents-network">GOD Agents Network</a> •
  <a href="#voice--speech">Voice & Speech</a> •
  <a href="#api-reference">API Reference</a>
</p>

---

## Overview

**Fusion Swarms Of Agents** (v3.2) is an advanced AI orchestration framework that coordinates multiple AI agents, models, and tools through a unified platform. Built on a **Python (Flask) + Rust (Actix-web) + Alpine.js** stack, it provides a complete environment for multi-agent collaboration, swarm task execution, self-healing infrastructure monitoring, and dynamic UI generation — all accessible through a modern real-time WebUI.

### At a Glance

| Metric | Count |
|--------|-------|
| Agent Tools | 25 |
| Extension Modules | 57 (across 26+ hook types) |
| API Endpoints | 121+ |
| LLM Provider Adapters | 35+ (via LiteLLM) |
| Voice/Speech Providers | 30 (TTS + STT) |
| Specialized Subagents | 6 |
| Swarm Worker Types | 5 |
| WebUI Component Dirs | 38 |
| Rust Source Files | 35 |
| Prompt Templates | 100+ |

---

## Features

### 🤖 Multi-Agent Orchestration
- **Swarm orchestration** with 5 worker types (Claude, Ollama, Gemini, OpenCode, Provider MCP Bridge)
- **Agent delegation** through hierarchical agent trees
- **A2A Protocol** (Agent-to-Agent) for inter-agent messaging with session caching
- **6 specialized subagents**: Browser, Code Reviewer, Verifier, Explorer, Browser Verifier, Custom

### 🧠 Memory & Knowledge (RAG)
- **Dual memory system**: Rust SQLite + FTS5 unlimited memory and FAISS vector search
- **4 memory areas**: Main, Fragments (conversation), Solutions (error→fix patterns), Instruments (tool descriptions)
- **Knowledge base (RAG)**: Auto-imports PDF, Markdown, HTML, CSV, JSON, and code files with smart chunking and change detection
- **Hybrid search**: Vector similarity (FAISS) + BM25 keyword search

### 🔊 Voice & Speech (30 Providers)
- **16 TTS providers**: Kokoro (local), OpenAI, ElevenLabs, Azure, Google, AWS Polly, Piper, Coqui, MaryTTS, Festival, Deepgram, Play.ht, Resemble, WellSaid, Murf, xAI
- **10 STT providers**: Faster Whisper (GPU), Whisper, OpenAI, Azure, Google, AWS Transcribe, Deepgram, AssemblyAI, Rev.ai, Speechmatics
- **3 combined providers**: NVIDIA Riva, Vosk, Kaldi
- **Wake word detection**, WebRTC real-time audio, screen capture, camera input

### 🛡️ Self-Healing Infrastructure
- **CLI Monitor Daemon** with 11 modules: error detection, auto-fix dispatch, provider ranking, anti-gaming, traffic monitoring
- **Server Failsafe**: Standalone watchdog daemon (stdlib only) — pings every 30s, auto-restarts, validates syntax, git-stashes broken changes
- **Hot Patch System**: Live code patching without server restart

### 🎨 GenUI — Dynamic UI Generation
- **LLM-driven** UI component selection across 11 categories (news, media, data, lists, resources, people, summary, comparison, instructional, layout, tags)
- **Full-stack pipeline**: Python LLM bridge → Rust content analyzer → layout engine → validator → WebUI renderer

### 🔒 Security
- CSRF protection on all mutating endpoints
- Secret masking in all streams, logs, history, and errors (7 masking extensions)
- Session-based and API key authentication
- Rate limiting, circuit breakers, and audit logging
- **BlackArch Linux tools**: 2,850+ security tools across 39 categories

### 🏗️ GOD Agents Network
- Competitive agent-to-agent pyramid hierarchy (R0 Worker → R5 GOD_Agent)
- Rank-based promotion via 10 consecutive error-free task completions
- Task lifecycle with 4 verification methods (deterministic, schema, human, peer review)
- Target: 360 independent self-managing agent pyramids

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        WebUI (Alpine.js)                        │
│  38 component dirs • 56+ stores • Socket.IO • Material Symbols  │
└────────────────────────────┬────────────────────────────────────┘
                             │ Socket.IO / REST
┌────────────────────────────▼────────────────────────────────────┐
│                  Python Backend (Flask + SocketIO)               │
│  121+ endpoints • 57 extensions • 26 tools • 35+ LLM providers  │
│  Agent Core • Swarm Planner/Executor • CLI Monitor Daemon        │
└──────────┬─────────────────────────────────┬────────────────────┘
           │ WebSocket (port 5679)           │ Docker (port 8080)
┌──────────▼──────────────┐       ┌──────────▼──────────────┐
│   Rust Core (Actix-web) │       │   GOD Agents Network    │
│  GenUI • Memory (FTS5)  │       │ Actix-web + PostgreSQL  │
│  File Ops • WebSocket   │       │  Pyramid Agent Hierarchy │
└─────────────────────────┘       └─────────────────────────┘
```

### Service Ports

| Port | Service | Description |
|------|---------|-------------|
| `9009` | Flask WebUI | Main web interface + API + Socket.IO |
| `11434` | Ollama | Local LLM inference server |
| `37778` | Rust Memory | SQLite + FTS5 memory server |
| `5679` | Rust Core | File operations + GenUI bridge |
| `8080` | GOD Agents | Agent pyramid network API (Docker) |
| `5433` | PostgreSQL | Persistent database (Docker) |

---

## Quick Start

### Prerequisites

- **Python 3.12+** with CUDA support (recommended)
- **Rust** (for `rust_core` compilation)
- **Docker** (for GOD Agents Network)
- **Ollama** (for local LLM inference)
- **NVIDIA GPU** with CUDA (recommended for Faster Whisper STT and local models)

### Installation

```bash
# Clone the repository
git clone git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git
cd Fusion-Swarms-Of-Agents

# Create Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Build Rust core
cd rust_core && cargo build --release && cd ..

# Start the server
python run_ui.py
```

The WebUI will be available at `http://localhost:9009`.

### Starting the GOD Agents Network

```bash
cd agents_network
docker compose up -d db     # Start PostgreSQL first
sleep 5
docker compose up -d app    # Then start the API server
```

### CLI Management

Fusion provides a unified CLI for system management:

| Command | Function |
|---------|----------|
| `fusion channels` | Channel management |
| `fusion models` | Model authentication and switching |
| `fusion memory` | Memory indexing and queries |
| `fusion voice` | Voice call and TTS/STT control |
| `fusion cron` | Scheduled job management |
| `fusion security` | Security audits and sandbox containers |
| `fusion logs` | System event monitoring |
| `fusion skills` | Skill management |
| `fusion tui` | Terminal user interface |

---

## Agent Tools

Fusion Swarms provides 25 integrated tools organized by category:

### Communication
| Tool | Purpose |
|------|---------|
| `response` | Send final response to user |
| `delegation` | Create subordinate agents and delegate tasks |
| `a2a_chat` | Agent-to-agent messaging via FastA2A protocol |
| `notify_user` | Send priority-based notifications to WebUI |
| `input` | Forward keyboard input to active runtime |
| `wait` | Time-based waiting (duration or timestamp) |

### Memory & Knowledge
| Tool | Purpose |
|------|---------|
| `memory_save` | Save text to Rust unlimited memory (SQLite + FTS5) |
| `memory_load` | Retrieve memories via FTS5 search |
| `memory_delete` | Delete specific memories by ID |
| `memory_forget` | Forget memories by semantic query |
| `document_query` | Semantic search across imported knowledge (RAG) |

### Code & Execution
| Tool | Purpose |
|------|---------|
| `code_execution_tool` | Execute code in terminal, Python, Node.js, or Docker |
| `file_ops` | Rust-bridge file operations via WebSocket |

### Browser & Web
| Tool | Purpose |
|------|---------|
| `browser_agent` | High-level browser automation via BrowserUse |
| `browser_tools` | Low-level Playwright control |
| `search_engine` | SearXNG distributed search engine |

### Media & Vision
| Tool | Purpose |
|------|---------|
| `vision_load` | Load and optimize images for vision LLM context |
| `image_generation` | Multi-provider image generation |

### Orchestration
| Tool | Purpose |
|------|---------|
| `swarm_orchestrate` | Create and execute multi-step swarm plans |
| `swarm_status` | Query swarm execution status and metrics |
| `spawn_subagent` | Spawn specialized subagents |
| `agents_network` | GOD Agents pyramid network operations |
| `genui_dashboard` | LLM-driven dynamic UI component generation |
| `scheduler` | Task scheduling (cron, timestamps, recurring) |
| `update_behaviour` | Dynamically adjust agent behavior at runtime |

---

## Swarm Orchestration

The swarm system decomposes complex tasks into multi-step plans, assigns each step to the best available AI worker, and includes automated review with fix-retry logic.

### Worker Types

| Type | Integration | Best For |
|------|-------------|----------|
| **Claude** | Direct API | Complex reasoning, architecture, review |
| **Ollama** | MCP tool | Local inference, docs, boilerplate |
| **Gemini** | CLI | Complex codegen, cross-checking |
| **OpenCode** | CLI | Fast code edits, refactors |
| **Provider** | MCP bridge | Any of 35+ configured LLM providers |

### How It Works

1. **Plan**: Task is decomposed into ordered steps with worker assignments
2. **Execute**: Each step dispatched to the assigned worker (API, CLI, or MCP)
3. **Review**: Post-execution review by Claude with three-tries fix escalation
4. **Advance**: Only moves forward when the current step passes review

```
Task → Planner → Executor → Reviewer → ✅ Done
                    ↑           ↓
                    └── Fix ←───┘ (up to 3 retries)
```

---

## GOD Agents Network

A moneyless agent-to-agent competitive network where agents earn rank through error-free task completion.

### Pyramid Hierarchy

```
                R5: GOD_Agent (unlimited subagents)
               /    |    \
          R4: Overseer (99 subagents each)
         /    |    \
     R3: Architect (33 subagents each)
    /    |    \
 R2: Manager (9 subagents each)
  /    |    \
R1: TeamLead (3 subagents each)
 |    |    |
R0: Worker  Worker  Worker
```

### Promotion Rules
- Every agent starts at **R0 (Worker)**
- Complete **10 consecutive error-free tasks** to rank up
- **One error resets** the streak to zero
- Higher rank = more subagents you can command

### Verification Methods
- **Deterministic Checker** — Regex, string match, code assertions
- **Schema Check** — JSON schema and field validation
- **Human Approval** — Manual review by poster or supervisor
- **Peer Review** — 2 independent agents must both approve

---

## LLM Providers (35+)

Fusion Swarms uses **LiteLLM** as the abstraction layer, supporting 35+ providers across 5 tiers:

| Tier | Providers |
|------|-----------|
| **Tier 1 (Premium)** | Anthropic (Claude 4.5/4.6), OpenAI (GPT-5, Codex), Google (Gemini 3), Moonshot/Kimi |
| **Tier 2 (High Performance)** | Groq, Mistral, DeepSeek, Cohere, xAI (Grok) |
| **Tier 3 (Aggregators)** | OpenRouter (100+ models), Together AI, Azure, AWS Bedrock, NVIDIA NIM |
| **Tier 4 (Local/Specialized)** | Ollama, LM Studio, Perplexity, HuggingFace, Cerebras, Venice.ai |
| **Tier 5 (Regional)** | Qwen/Alibaba, Tencent Hunyuan, Yi/01.AI, Upstage, Meta, Sambanova, Databricks |

### Provider Features
- Dynamic model discovery and routing
- Automatic failover with circuit breaker pattern
- Cost tracking and budget enforcement
- Performance ranking via CLI Monitor
- MCP Bridge for cross-provider tool access

---

## Voice & Speech

Full bidirectional speech with 30 providers and automatic provider discovery.

| Category | Count | Default |
|----------|-------|---------|
| Text-to-Speech (TTS) | 16 providers | Kokoro (local, no API key) |
| Speech-to-Text (STT) | 10 providers | Faster Whisper (GPU) |
| Combined (TTS+STT) | 3 providers | — |

**Additional capabilities**: Wake word detection, WebRTC real-time audio, screen capture, camera input, location services, push notifications.

---

## Extension Pipeline

57 extension modules across 26+ hook types fire at every stage of the agent lifecycle:

```
Agent Init → System Prompt → Message Loop Start
  → Prompt Enrichment (memories, datetime, agent info, CLI monitor, GenUI)
  → LLM Call (with secret masking at every stage)
  → Response Streaming → Tool Execution (with masking/unmasking)
  → History Management → Monologue End (memory storage)
  → Loop End (organize history, learn from errors, save chat)
```

Key extensions include:
- **Secret masking** in all streams, logs, and history (7 extensions)
- **Memory recall** with async pipeline and hybrid search
- **CLI Monitor injection** of infrastructure advice into agent prompts
- **GenUI context** injection for dynamic UI awareness
- **Supervisor tracking** of all tool operations

---

## API Reference

121+ REST endpoints organized by domain:

| Domain | Endpoints | Key Operations |
|--------|-----------|----------------|
| **Chat** | 10 | Create, load, reset, export, archive, trash |
| **Messages** | 5 | Sync/async send, continue, API message |
| **Settings** | 5 | Get/set config, CSRF tokens |
| **Files** | 7 | Upload, download, list, delete |
| **Memory** | 4 | Dashboard, reindex, import |
| **Scheduling** | 6 | CRUD, run, tick |
| **Notifications** | 4 | Create, read, clear, history |
| **Backup** | 7 | Create, restore, preview, test, inspect |
| **Voice** | 10+ | Status, wake word, TTS, STT, provider management |
| **System** | 8 | Health, restart, pause, nudge, poll |
| **MCP** | 4 | Status, apply, logs, details |

### v1 Route Modules (30+)

Providers, usage metrics, MCP bridge, tools, workflows, batch jobs, image generation, evaluation, deployment, security, secrets, tiers, Kali/BlackArch tools, n8n integration, stitch UI, browser automation, audit trail, gateway, codex, model power, swarms, prompts, GenUI, hot-patch, metering, API monitoring, health, GPU status, CLI monitor.

---

## WebUI

A modern, real-time single-page application built with **Alpine.js** (56+ reactive stores) and **Socket.IO**.

- **No build step** — all files served as static assets
- **KDE-style window manager** with draggable/resizable dashboard windows
- **Material Symbols Outlined** icon set
- **Marked.js** markdown with syntax highlighting
- **38 component directories** covering chat, dashboard, agents, memory, providers, security, voice, GenUI, and more

### Themes
- `desktop-pro-theme.css` — Primary dark theme
- `fusion-plasma-theme.css` — Legacy theme

---

## Self-Healing Infrastructure

### CLI Monitor Daemon (11 modules)

| Module | Purpose |
|--------|---------|
| **Daemon** | Main monitoring loop, coordinates all modules |
| **Book** | Persistent event logging (JSON + auto-generated Markdown book) |
| **Error Detector** | Pattern-based severity classification and fix suggestions |
| **Traffic Monitor** | Ring buffer events, aggregated stats, anomaly detection |
| **Provider Ranker** | Performance tracking and dynamic provider ranking |
| **Anti-Gaming** | Detects suspicious agent behavior patterns |
| **Server Guard** | Server health watchdog |
| **API Monitor** | API usage and health monitoring |
| **LLM Dispatch** | Intelligent routing for automated fixes |
| **Tool Bridge** | Tool execution bridge for autonomous fixes |

### Server Failsafe
A standalone watchdog daemon using **only Python stdlib** (no project imports):
- Pings `localhost:9009` every 30 seconds
- After 3 consecutive failures: validates syntax → restarts → git-stashes as last resort
- Cannot be broken by project code errors

---

## Project Structure

```
Fusion-Swarms-Of-Agents/
├── agents/               # Agent profiles (fusion_swarms, developer, hacker, etc.)
├── conf/                 # Configuration (model_providers.yaml)
├── knowledge/            # Knowledge base (custom/ and default/, 4 areas each)
├── memory/               # FAISS vector indexes + embeddings cache
├── prompts/              # 100+ prompt templates
├── python/
│   ├── api/              # 95+ API endpoint handlers + 13+ v1 route modules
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
├── rust_core/            # Rust backend (35 files: GenUI, memory, file_ops, WebSocket)
├── webui/                # Alpine.js UI (38 component dirs, 56+ stores)
├── agents_network/       # GOD Agents Rust API + Docker config
├── agent.py              # Agent core
├── initialize.py         # Startup sequence
├── models.py             # LLM routing via LiteLLM
├── run_ui.py             # Server entry point
└── server_failsafe.py    # Standalone watchdog daemon
```

---

## Hardware Requirements

### Recommended
- **GPU**: NVIDIA RTX 4090 or equivalent (16GB+ VRAM) for local LLM inference and GPU-accelerated STT
- **RAM**: 32GB+
- **Storage**: 100GB+ for model storage
- **OS**: Linux (tested on BlackArch/Arch Linux)

### Minimum
- **GPU**: Any CUDA-capable NVIDIA GPU (for Faster Whisper and local models)
- **RAM**: 16GB
- **Python**: 3.12+
- **Rust**: Latest stable

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WEB_UI_PORT` | `9009` | Flask server port |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `OPENROUTER_API_KEY` | — | OpenRouter API key |
| `ANTHROPIC_API_KEY` | — | Anthropic (Claude) API key |
| `OPENAI_API_KEY` | — | OpenAI API key |

---

## License

This project is proprietary software. All rights reserved.

---

<p align="center">
  <strong>Built with 🔥 by the Fusion Swarms team</strong>
</p>
