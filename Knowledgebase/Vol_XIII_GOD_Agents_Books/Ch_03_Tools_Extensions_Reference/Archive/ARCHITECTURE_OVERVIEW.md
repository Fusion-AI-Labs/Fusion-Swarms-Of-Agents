# Fusion Swarms Of Agents — Architecture Overview

**Date:** 2026-02-02
**Version:** 1.0

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         WEBUI LAYER                              │
│  Flask Static Files + Alpine.js (56 stores) + Socket.IO          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │   Chat    │ │Dashboard │ │ Settings │ │ Providers│  ...25+   │
│  │   UI      │ │ Windows  │ │  Panel   │ │  Panel   │  pages    │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │
│              KDE-style Window Manager                            │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/WebSocket (port 9009)
┌────────────────────────────┴────────────────────────────────────┐
│                      PYTHON BACKEND                              │
│  Flask + Flask-SocketIO (async_mode='threading')                │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                    API LAYER (104 endpoints)              │    │
│  │  Chat │ Message │ Settings │ Files │ Memory │ Schedule   │    │
│  │  Backup │ Notify │ Providers │ MCP │ Workflows │ ...     │    │
│  └────────────────────────┬────────────────────────────────┘    │
│                           │                                      │
│  ┌────────────────────────┴────────────────────────────────┐    │
│  │                   AGENT CORE (agent.py)                   │    │
│  │                                                           │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐             │    │
│  │  │ Message  │ │Extension │ │   Tool        │             │    │
│  │  │  Loop    │ │ System   │ │  Execution    │  24 tools   │    │
│  │  │ (async)  │ │(46 hooks)│ │  Pipeline     │             │    │
│  │  └──────────┘ └──────────┘ └──────────────┘             │    │
│  │                                                           │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐             │    │
│  │  │ Memory   │ │ Swarm    │ │  Subagent     │             │    │
│  │  │ (FAISS)  │ │Orchestr. │ │  System       │  6 types   │    │
│  │  │          │ │ 5 workers│ │               │             │    │
│  │  └──────────┘ └──────────┘ └──────────────┘             │    │
│  └──────────────────────────────────────────────────────────┘    │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              PROVIDER LAYER (40+ LLM Providers)           │   │
│  │  ┌────────┐┌───────┐┌──────┐┌──────┐┌──────┐┌────────┐  │   │
│  │  │Anthropic││OpenAI ││Google││Ollama││ Groq ││Mistral │  │   │
│  │  └────────┘└───────┘└──────┘└──────┘└──────┘└────────┘  │   │
│  │  ┌────────┐┌───────┐┌──────┐┌──────┐┌──────┐┌────────┐  │   │
│  │  │DeepSeek││Cohere ││ xAI  ││Venice││Kimi  ││  30+   │  │   │
│  │  └────────┘└───────┘└──────┘└──────┘└──────┘└────────┘  │   │
│  │                    via LiteLLM                            │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    MCP HUB                                │   │
│  │  ┌──────────────┐  ┌──────────────────────┐              │   │
│  │  │ Ollama MCP   │  │ Provider MCP Bridge  │              │   │
│  │  │ Server       │  │ (all providers)      │              │   │
│  │  └──────────────┘  └──────────────────────┘              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                 EXECUTION RUNTIMES                        │   │
│  │  ┌─────────┐ ┌────────┐ ┌──────┐ ┌────────┐ ┌────────┐  │   │
│  │  │Terminal │ │ Python │ │Node  │ │ Docker │ │ SSH    │  │   │
│  │  │ (local) │ │ (exec) │ │(exec)│ │(remote)│ │(remote)│  │   │
│  │  └─────────┘ └────────┘ └──────┘ └────────┘ └────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                             │
                    ┌────────┴────────┐
                    │                 │
┌───────────────────┴──┐  ┌──────────┴───────────────┐
│   RUST BACKEND       │  │   EXTERNAL SERVICES       │
│   god_agent_network  │  │                           │
│   (NOT YET BUILT)    │  │  ┌───────┐ ┌───────────┐ │
│                      │  │  │Ollama │ │ SearXNG   │ │
│  ┌────────────┐      │  │  │(local)│ │ (search)  │ │
│  │ Actix-web  │      │  │  └───────┘ └───────────┘ │
│  │ PostgreSQL │      │  │  ┌───────┐ ┌───────────┐ │
│  │ Agent CRUD │      │  │  │ N8N   │ │ Playwright│ │
│  │ Task Mgmt  │      │  │  │(wflow)│ │ (browser) │ │
│  │ Verification│     │  │  └───────┘ └───────────┘ │
│  └────────────┘      │  └──────────────────────────┘
└──────────────────────┘

```

---

## Data Flow

### User Message → Agent Response
```
1. User types message in WebUI
2. Socket.IO sends to Flask backend
3. message.py creates agent task
4. Agent message loop starts:
   a. Extensions fire (memory recall, datetime, agent info)
   b. System prompt assembled
   c. LLM called via provider layer
   d. Response streamed back via Socket.IO
   e. Tools executed if requested
   f. Loop continues until response tool called
5. Chat saved to persistent storage
```

### Swarm Execution
```
1. swarm_orchestrate tool called
2. SwarmPlanner creates multi-step plan
3. SwarmExecutor dispatches each step:
   - Claude worker → direct API call
   - Ollama worker → MCP tool call
   - Gemini worker → CLI execution
   - OpenCode worker → CLI execution
   - Provider worker → MCP bridge
4. SwarmReviewer validates results
5. 3-tries escalation if issues found
6. Results stored in SwarmStorage
```

### Memory Pipeline
```
1. Agent processes user message
2. _50_recall_memories extension fires (async)
3. Utility LLM generates search query (15s timeout)
4. FAISS similarity search (10s timeout)
5. Results injected into next prompt
6. Agent responds with relevant context
7. On monologue end: fragments/solutions saved
```

---

## Port Map

| Port | Service | Status |
|------|---------|--------|
| 9009 | Flask WebUI + API + Socket.IO | ACTIVE |
| 11434 | Ollama (local inference) | EXTERNAL |
| 5679 | Rust core (file_ops bridge) | NOT RUNNING |
| 5432 | PostgreSQL (god_agent_network) | NOT PROVISIONED |
| 5000 | RFC HTTP | CONFIGURED |
| 55022 | RFC SSH | CONFIGURED |

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5 + Alpine.js + Socket.IO + Material Symbols |
| CSS | desktop-pro-theme.css (dp-*) + fusion-plasma-theme.css (fp-*) |
| Backend | Python 3.12 + Flask + Flask-SocketIO |
| Async | threading mode + asyncio + nest-asyncio |
| LLM Abstraction | LiteLLM (40+ providers) |
| Vector DB | FAISS (langchain-community) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Browser | Playwright + BrowserUse |
| Search | SearXNG + DuckDuckGo + Perplexity |
| MCP | FastMCP (Model Context Protocol) |
| Rust Backend | Actix-web 4 + SQLx 0.8 + Tokio |
| Database | PostgreSQL 15 (via Docker) |
| Containerization | Docker (multi-stage build) |
| Workflow | N8N (compose stack) |
| Voice | OpenAI Whisper (STT) + Kokoro (TTS) |
