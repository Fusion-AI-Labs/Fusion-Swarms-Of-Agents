# Fusion Swarms Of Agents — Architecture & Infrastructure Knowledge

This document describes the system architecture, infrastructure, and how all components connect.

## System Architecture

### Python Backend (Flask + SocketIO)
- **Server**: Flask on port 9009 with Flask-SocketIO (threading async mode)
- **WebSocket**: Socket.IO with websocket transport preference, 10s ping interval
- **API Layer**: 104 REST endpoints + v1 route modules
- **Agent Core**: Message loop with extension pipeline, tool execution, memory system
- **Providers**: 40+ LLM providers via LiteLLM abstraction

### Rust Backend (god_agent_network)
- **Framework**: Actix-web 4 with PostgreSQL via SQLx
- **Purpose**: Agent lifecycle management, task distribution, verification, reputation
- **Status**: Source code exists (34 modules), binary NOT YET COMPILED
- **Port**: 5679 (planned) for WebSocket bridge to Python layer

### WebUI
- **Framework**: Alpine.js with 56 stores
- **Transport**: Socket.IO real-time updates
- **Layout**: KDE-style window manager with draggable/resizable dashboard windows
- **Themes**: desktop-pro-theme.css (dp-*) primary, fusion-plasma-theme.css (fp-*) legacy
- **Icons**: Material Symbols Outlined

### Infrastructure
- **OS**: BlackArch Linux (Arch-based, rolling release, 2,850+ security tools)
- **Docker**: Multi-stage builds via DockerfileLocal
- **PostgreSQL**: Via docker-compose for god_agent_network
- **N8N**: Workflow automation stack via compose

## Port Map
| Port | Service |
|------|---------|
| 9009 | Flask WebUI + API + Socket.IO |
| 11434 | Ollama (local LLM inference) |
| 5679 | Rust core (file_ops bridge) — NOT RUNNING |
| 5432 | PostgreSQL (god_agent_network) — NOT PROVISIONED |
| 5000 | RFC HTTP |
| 55022 | RFC SSH |

## Memory System Architecture
- **Vector DB**: FAISS (Facebook AI Similarity Search)
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2
- **Memory Areas**: Main (general), Fragments (conversation), Solutions (problem patterns)
- **Knowledge Base**: Documents imported from `knowledge/` directory, indexed into FAISS
- **Recall Pipeline**: Async with 30s overall timeout
  - Query generation by utility LLM (15s timeout, fallback to raw input)
  - FAISS similarity search (10s timeout, threshold 0.4)
  - Results injected into agent's next prompt

## Extension Pipeline
26 hook types with 46 implementation modules fire at every stage of the agent lifecycle:
- Agent initialization → system prompt building → message loop start
- Prompt enrichment (memories, datetime, agent info, project context)
- Before/during/after LLM calls and streaming
- Tool execution wrapping (secret masking/unmasking)
- History management and chat persistence
- Monologue end (memory storage, solution capture)

## MCP Hub
Model Context Protocol federation:
- **Ollama MCP Server** — Exposes local Ollama models as MCP tools
- **Provider MCP Bridge** — Exposes all 40+ configured providers as MCP tools
- Dynamic model discovery and routing
- External MCP servers configurable via settings

## Security Architecture
- CSRF protection on all mutating endpoints
- Secret masking in all streams, logs, history, and errors
- Session-based authentication with configurable login
- API key authentication for external access
- Loopback address restriction for sensitive endpoints
- Rate limiting per provider
- Circuit breaker for failing providers
- Audit logging for all tool operations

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
├── agents/           # Agent profiles (fusion_swarms, developer, hacker, etc.)
├── conf/             # Configuration (model_providers.yaml)
├── knowledge/        # Knowledge base (custom/ and default/)
├── memory/           # FAISS vector indexes
├── prompts/          # 100+ prompt templates
├── python/
│   ├── api/          # 104 API endpoint modules
│   ├── extensions/   # 46 extension modules (26 hook types)
│   ├── helpers/      # 90+ utility modules
│   ├── mcp_hub/      # MCP server/bridge
│   ├── providers/    # Provider adapters
│   ├── subagents/    # 6 specialized subagents
│   ├── swarms/       # Swarm orchestration (7 modules)
│   └── tools/        # 24 agent tools
├── god_agent_network/ # Rust backend (34 modules)
├── webui/            # Alpine.js UI (56 stores, 25+ dashboards)
├── agent.py          # Agent core
├── initialize.py     # Startup sequence
└── run_ui.py         # Server entry point
```
