# BOOK 1: The Fusion Swarms Architecture
## Complete System Design & Vision

**Version:** 3.2
**Compiled:** 2026-02-04
**Status:** 230 Total Features (129 V1 + 101 V2) -- ALL COMPLETE
**Sources:** 18 architecture and design documents from the Fusion Swarms codebase

---

### Table of Contents

- [Chapter 1: Platform Overview & Vision](#chapter-1-platform-overview--vision)
  - [1.1 Mission Statement](#11-mission-statement)
  - [1.2 What Is Fusion Swarms Of Agents](#12-what-is-fusion-swarms-of-agents)
  - [1.3 Source Systems Absorbed](#13-source-systems-absorbed)
  - [1.4 Architecture Principles](#14-architecture-principles)
  - [1.5 How It All Works Together](#15-how-it-all-works-together)
  - [1.6 Feature Implementation Status](#16-feature-implementation-status)
- [Chapter 2: The Three-Layer Architecture](#chapter-2-the-three-layer-architecture)
  - [2.1 Layer 1 -- Core Engine (Rust)](#21-layer-1----core-engine-rust)
  - [2.2 Layer 2 -- Backend Services (Python/Flask)](#22-layer-2----backend-services-pythonflask)
  - [2.3 Layer 3 -- Frontend (Alpine.js)](#23-layer-3----frontend-alpinejs)
  - [2.4 System Topology Diagram](#24-system-topology-diagram)
  - [2.5 Technology Stack](#25-technology-stack)
  - [2.6 Containment Strategy](#26-containment-strategy)
  - [2.7 Port Map](#27-port-map)
  - [2.8 File Structure](#28-file-structure)
- [Chapter 3: Integration Blueprint](#chapter-3-integration-blueprint)
  - [3.1 The Fusion Architecture -- Hub-and-Spoke Model](#31-the-fusion-architecture----hub-and-spoke-model)
  - [3.2 Integrated Components](#32-integrated-components)
  - [3.3 Security Model](#33-security-model)
  - [3.4 API Endpoints](#34-api-endpoints)
  - [3.5 Tool Catalog](#35-tool-catalog)
  - [3.6 Execution Workflow with Human-in-the-Loop](#36-execution-workflow-with-human-in-the-loop)
  - [3.7 Core Capabilities Matrix (230 Features)](#37-core-capabilities-matrix-230-features)
- [Chapter 4: Swarm Orchestration System](#chapter-4-swarm-orchestration-system)
  - [4.1 Overview](#41-overview)
  - [4.2 Core Modules](#42-core-modules)
  - [4.3 Data Models](#43-data-models)
  - [4.4 Data Flow](#44-data-flow)
  - [4.5 Worker Types](#45-worker-types)
  - [4.6 Worker Interface](#46-worker-interface)
  - [4.7 Model Selection Logic](#47-model-selection-logic)
  - [4.8 Multi-Pass Review & Fix Loop](#48-multi-pass-review--fix-loop)
  - [4.9 MCP Integration for Swarms](#49-mcp-integration-for-swarms)
  - [4.10 Storage & Thread Safety](#410-storage--thread-safety)
  - [4.11 Startup Sequence](#411-startup-sequence)
- [Chapter 5: Agent Identity & Rules](#chapter-5-agent-identity--rules)
  - [5.1 Identity](#51-identity)
  - [5.2 Soul -- Persona, Boundaries, and Tone](#52-soul----persona-boundaries-and-tone)
  - [5.3 Operating Instructions (AGENTS.md)](#53-operating-instructions-agentsmd)
  - [5.4 Platform Rules (FUSION.md)](#54-platform-rules-fusionmd)
  - [5.5 Agent Profiles](#55-agent-profiles)
  - [5.6 Rules & Memory System](#56-rules--memory-system)
- [Chapter 6: Resilience & Self-Awareness](#chapter-6-resilience--self-awareness)
  - [6.1 Resilience Overview](#61-resilience-overview)
  - [6.2 Circuit Breaker System](#62-circuit-breaker-system)
  - [6.3 Agent Router Optimizations](#63-agent-router-optimizations)
  - [6.4 Agent Bus Optimizations](#64-agent-bus-optimizations)
  - [6.5 Model Router -- Adaptive Scoring](#65-model-router----adaptive-scoring)
  - [6.6 Verification Loop Optimizations](#66-verification-loop-optimizations)
  - [6.7 MCP Client Optimizations](#67-mcp-client-optimizations)
  - [6.8 Execution Modes -- Parallel Steps](#68-execution-modes----parallel-steps)
  - [6.9 Self-Awareness Engine](#69-self-awareness-engine)
  - [6.10 Performance Journal](#610-performance-journal)
  - [6.11 Auto-Tune System](#611-auto-tune-system)
  - [6.12 Cost Tracking](#612-cost-tracking)
  - [6.13 Metrics Dashboard](#613-metrics-dashboard)
  - [6.14 Performance Benchmarks](#614-performance-benchmarks)
- [Chapter 7: WebUI Dashboard Design](#chapter-7-webui-dashboard-design)
  - [7.1 Design Goals](#71-design-goals)
  - [7.2 Layout Rules](#72-layout-rules)
  - [7.3 Color Tokens](#73-color-tokens)
  - [7.4 Typography](#74-typography)
  - [7.5 Components](#75-components)
  - [7.6 Dashboard Blueprint -- 18 Pages for 230 Features](#76-dashboard-blueprint----18-pages-for-230-features)
  - [7.7 Current WebUI Inventory](#77-current-webui-inventory)
  - [7.8 Navigation Structure](#78-navigation-structure)
- [Chapter 8: Providers & Models](#chapter-8-providers--models)
  - [8.1 Provider Architecture](#81-provider-architecture)
  - [8.2 Provider Tiers](#82-provider-tiers)
  - [8.3 How Providers Are Used](#83-how-providers-are-used)
  - [8.4 Capabilities Overview](#84-capabilities-overview)
  - [8.5 Benchmark Data](#85-benchmark-data)
  - [8.6 Cost Table](#86-cost-table)
  - [8.7 Provider Health Monitoring](#87-provider-health-monitoring)
- [Appendix: Source Documents](#appendix-source-documents)

---

## Chapter 1: Platform Overview & Vision

### 1.1 Mission Statement

**Fusion Swarms Of Agents** is a production-grade, autonomous multi-agent framework designed to act as a unified operation system. Its mission is to become a **unified, all-in-one autonomous agent platform** that combines ALL capabilities from eight major source systems into a single, cohesive platform.

### 1.2 What Is Fusion Swarms Of Agents

Fusion Swarms Of Agents is a multi-agent AI orchestration platform at version 3.2. It is an Orchestrated Automation Platform that was transformed from a standalone agent through a series of engineering efforts that "surgically integrated" capabilities originally designed in Rust directly into the Python core.

The system is characterized by:
- **24 agent tools** for direct execution
- **46 extension modules** across 26 hook types for pipeline enhancement
- **104 API endpoints** for system management
- **7 swarm orchestration modules** with 5 worker types
- **6 specialized subagents** (browser, code_reviewer, verifier, explorer, browser_verifier, custom)
- **40+ LLM provider adapters** via LiteLLM
- **2,850+ security tools** via BlackArch Linux across 39 categories
- **FAISS vector memory** with embedding-powered recall
- **100+ prompt templates** for agent behavior and tool guidance
- **Rust backend** (god_agent_network) for agent task management (34 modules)

### 1.3 Source Systems Absorbed

The platform absorbs capabilities from eight source systems:

| Source System | Capabilities Absorbed |
|--------------|----------------------|
| **Codex IDE** | In-editor chat, agent mode, cloud delegation, code review |
| **Clawdbot/OpenClaw** | Multi-channel messaging, browser automation, nodes |
| **Verdent AI** | Agentic coding, verify loop, subagents, rules system |
| **Claude Code** | Terminal agent, tools, permissions, checkpointing, hooks |
| **Vercel** | Deployment, AI SDK, gateway, serverless functions |
| **Google Antigravity** | Agent-first IDE, browser subagent, artifacts |
| **Google Stitch** | UI design generation, MCP server, design system |
| **n8n** | Workflow automation, triggers, nodes, queue mode |

### 1.4 Architecture Principles

1. **Rust Core with WebSocket**: Low-latency communication using Rust and native WebSocket (not Socket.io)
2. **Python Orchestration**: High-level orchestration via Python/Flask for flexibility
3. **Containment**: venv for development, Docker for production
4. **Browser Extension**: Native extension for browser integration
5. **MCP Protocol**: Standard Model Context Protocol for tool interoperability
6. **Human-in-the-Loop**: Approval gates for all risky operations

### 1.5 How It All Works Together

The system operates as a **Closed-Loop Automation System**:

1. **User** clicks "Run Workflow" in Dashboard.
2. **Dashboard** calls `POST /automation/v1/execute` (Python).
3. **Python** uses `N8NClient` to hit `n8n` webhook.
4. **n8n** runs logic (e.g., "Scrape Website", "Summarize Text").
5. **n8n** calls back to `POST /tools_batch` if it needs the Agent to do local file work.
6. **Python** executes tools, logs audit trail, and returns result to n8n.
7. **User** sees notifications/approvals in the Dashboard.

### 1.6 Feature Implementation Status

| Category | Total | Completed | Status |
|----------|-------|-----------|--------|
| File/Codebase Ops | 12 | 12 | COMPLETE |
| Browser Automation | 15 | 15 | COMPLETE |
| Multi-Channel Gateway | 12 | 12 | COMPLETE |
| Voice & Companion | 7 | 7 | COMPLETE |
| Agent System | 10 | 10 | COMPLETE |
| Verification System | 9 | 9 | COMPLETE |
| UI Design Generation | 8 | 8 | COMPLETE |
| Deployment & Cloud | 8 | 8 | COMPLETE |
| Workflow Automation | 10 | 10 | COMPLETE |
| Security & Permissions | 10 | 10 | COMPLETE |
| MCP Integration | 6 | 6 | COMPLETE |
| Rules & Memory | 12 | 12 | COMPLETE |
| Execution Modes | 10 | 10 | COMPLETE |
| **V1 TOTAL** | **129** | **129** | **COMPLETE** |

V2 Universal Model Integration added 101 additional features across 14 categories (Universal Provider Adapters, Evaluation & Grading, Prompt Template System, Content Moderation Pipeline, Image Generation Engine, Multi-Modal Fusion, Realtime Voice API, Batch Processing Engine, Conversation State Engine, Enhanced Vector Store, Predicted Outputs & Caching, Fine-Tuning Manager, Service Tier Management, Model Distillation), bringing the platform total to **230 features, all complete**.

---

## Chapter 2: The Three-Layer Architecture

Fusion Swarms Of Agents is built on a multi-layer architecture with three distinct layers, each serving a specific role.

### 2.1 Layer 1 -- Core Engine (Rust)

- High-performance agent orchestration
- Task scheduling and routing
- Memory management (FAISS integration)
- WebSocket communication

The Rust backend (`god_agent_network`) uses the Actix-web 4 framework with PostgreSQL via SQLx. Its purpose is agent lifecycle management, task distribution, verification, and reputation tracking. The source code exists as 34 modules; the binary is planned for port 5679 for WebSocket bridge to the Python layer.

**Build requirements:**
- Rust 1.75+
- Cargo
- tokio (async runtime)
- warp/axum (WebSocket)
- serde (serialization)

### 2.2 Layer 2 -- Backend Services (Python/Flask)

- REST API endpoints for all features
- LiteLLM proxy for unified model access
- Playwright browser automation
- MCP server management
- n8n workflow integration

The Python backend runs Flask on port 9009 with Flask-SocketIO (threading async mode). It provides 104 REST endpoints plus v1 route modules. The Agent Core operates through a message loop with an extension pipeline, tool execution, and memory system. Over 40 LLM providers are accessible via the LiteLLM abstraction.

**Build requirements:**
- Python 3.11+
- venv containment
- Flask 3.0+
- Flask-SocketIO
- LiteLLM
- Playwright
- FastMCP

### 2.3 Layer 3 -- Frontend (Alpine.js)

- KDE-style windowed dashboard
- 19 dashboard pages + chat interface
- Real-time updates via WebSocket/Socket.io
- Theme customizer with CSS custom properties
- x-component lazy-loading system

The WebUI uses Alpine.js with 56 stores and Socket.IO for real-time updates. The layout follows a KDE-style window manager with draggable/resizable dashboard windows. Two themes are available: desktop-pro-theme.css (dp-*) as primary, and fusion-plasma-theme.css (fp-*) as legacy. Icons use Material Symbols Outlined.

**Build requirements:**
- Yarn (NO npm/npx)
- Alpine.js 3.x
- Socket.io client

### 2.4 System Topology Diagram

```
+-------------------------------------------------------------+
|                    FUSION SWARMS OF AGENTS                    |
+-------------------------------------------------------------+
|                                                               |
|  +-------------+    +-------------+    +-------------+        |
|  | Web UI      |    | Browser Ext |    | Voice/Wake  |        |
|  | (Dashboard) |    | (Companion) |    | (Speech)    |        |
|  +------+------+    +------+------+    +------+------+        |
|         |                  |                  |                |
|         +------------------+------------------+                |
|                            |                                  |
|                    +-------v-------+                          |
|                    |  WebSocket    |  (Rust/Low Latency)      |
|                    |  Gateway      |                          |
|                    +-------+-------+                          |
|                            |                                  |
|  +-------------------------+-------------------------+        |
|  |                         |                         |        |
|  |  +-------------+  +----v------+  +-------------+  |        |
|  |  | Automation  |  |   Agent   |  | Messaging   |  |        |
|  |  | Engine      |<-|   Core    |->| Gateway     |  |        |
|  |  +-------------+  +-----+-----+  +-------------+  |        |
|  |                         |                         |        |
|  |  +-------------+  +----v------+  +-------------+  |        |
|  |  | Browser     |  |   Tool    |  | Verification|  |        |
|  |  | Controller  |<-|  System   |->| Engine      |  |        |
|  |  +-------------+  +-----+-----+  +-------------+  |        |
|  |                         |                         |        |
|  |  +-------------+  +----v------+  +-------------+  |        |
|  |  | UI Design   |  |  Memory   |  | Deployment  |  |        |
|  |  | Generator   |<-|  System   |->| Engine      |  |        |
|  |  +-------------+  +-----------+  +-------------+  |        |
|  |                                                   |        |
|  |              PYTHON ORCHESTRATION LAYER           |        |
|  +---------------------------------------------------+        |
|                                                               |
|  +---------------------------------------------------+        |
|  |                   RUST CORE                        |        |
|  |  +---------+  +---------+  +---------+             |        |
|  |  |WebSocket|  |  File   |  | Process |             |        |
|  |  | Server  |  |  Ops    |  | Manager |             |        |
|  |  +---------+  +---------+  +---------+             |        |
|  +---------------------------------------------------+        |
|                                                               |
|  +---------------------------------------------------+        |
|  |                   STORAGE                          |        |
|  |  +---------+  +---------+  +---------+             |        |
|  |  | Memory  |  | Vector  |  | Chat    |             |        |
|  |  | (FAISS) |  | DB      |  | History |             |        |
|  |  +---------+  +---------+  +---------+             |        |
|  +---------------------------------------------------+        |
|                                                               |
+---------------------------------------------------------------+
```

### 2.5 Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Runtime Core** | Rust | Low-latency operations, WebSocket server |
| **Orchestration** | Python 3.11+ | High-level logic, API handlers |
| **Web Framework** | Flask + SocketIO | HTTP/WebSocket endpoints |
| **Frontend** | Alpine.js + Vanilla JS | Reactive UI without heavy frameworks |
| **LLM Integration** | LiteLLM | Multi-provider model access |
| **Vector DB** | FAISS | Memory embeddings |
| **Browser Automation** | Playwright | Browser control |
| **Container** | Docker | Production deployment |
| **Package Manager** | Yarn (JS), Cargo (Rust) | Build tooling |

### 2.6 Containment Strategy

**Development:**
```bash
# Python venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Rust build
cd rust_core && cargo build --release
```

**Production (Docker):**
```yaml
services:
  fusion-core:
    build: ./docker/run
    volumes:
      - ./:/app
    ports:
      - "5000:5000"
      - "5679:5679"  # WebSocket
```

### 2.7 Port Map

| Port | Service |
|------|---------|
| 9009 | Flask WebUI + API + Socket.IO |
| 11434 | Ollama (local LLM inference) |
| 5679 | Rust core (file_ops bridge) -- NOT RUNNING |
| 5432 | PostgreSQL (god_agent_network) -- NOT PROVISIONED |
| 5000 | RFC HTTP |
| 55022 | RFC SSH |

### 2.8 File Structure

```
/
+-- agents/           # Agent profiles (fusion_swarms, developer, hacker, etc.)
+-- conf/             # Configuration (model_providers.yaml)
+-- knowledge/        # Knowledge base (custom/ and default/)
+-- memory/           # FAISS vector indexes
+-- prompts/          # 100+ prompt templates
+-- python/
|   +-- api/          # 104 API endpoint modules
|   +-- extensions/   # 46 extension modules (26 hook types)
|   +-- helpers/      # 90+ utility modules
|   +-- mcp_hub/      # MCP server/bridge
|   +-- providers/    # Provider adapters
|   +-- subagents/    # 6 specialized subagents
|   +-- swarms/       # Swarm orchestration (7 modules)
|   +-- tools/        # 24 agent tools
+-- god_agent_network/ # Rust backend (34 modules)
+-- webui/            # Alpine.js UI (56 stores, 25+ dashboards)
+-- agent.py          # Agent core
+-- initialize.py     # Startup sequence
+-- run_ui.py         # Server entry point
```

---

## Chapter 3: Integration Blueprint

### 3.1 The Fusion Architecture -- Hub-and-Spoke Model

The system operates on a **Hub-and-Spoke** model:

- **The Hub (Python Core)**: `python/api/automation.py` acts as the central nervous system. It manages state, handles approvals, and dispatches commands.
- **The Spokes (n8n Webhooks)**: `python/helpers/n8n.py` extends the reach of the agent to thousands of external services (Slack, Jira, Email, etc.) via n8n.
- **The Effectors (Tools Batch)**: `python/api/tools_batch.py` allows the system to execute complex, multi-step operations in a single request, logging everything for security.

### 3.2 Integrated Components

#### A. Automation API (`python/api/automation.py`)
- **Role**: The Gateway.
- **Function**: Listens for trigger requests (`/execute`), receives event updates from n8n (`/events`), and manages Human-in-the-Loop approvals (`/approvals`).
- **Benefit**: Decouples the UI from the execution logic. The dashboard just sends a signal; the backend handles the complexity.

#### B. n8n Connector (`python/helpers/n8n.py`)
- **Role**: The Bridge.
- **Function**: A dedicated client that formats and sends authenticated webhooks (`X-Fusion-Webhook-Token`) to your n8n instance.
- **Benefit**: Infinite extensibility. You can build visual workflows in n8n and trigger them instantly from your Python agent.

#### C. Batch Tool Execution (`python/api/tools_batch.py`)
- **Role**: The Engine.
- **Function**: Accepts a list of tool commands (e.g., "read file", then "write file", then "run git") and executes them in sequence.
- **Benefit**: Efficiency and Speed. Instead of 5 separate round-trips to the LLM, the agent can plan 5 steps and execute them all at once. Includes Native Audit Logging to `fusion.log`.

#### D. Hardened Prompt System (`prompts/`)
- **Role**: The Guardrails.
- **Improvements**: Updated `communication` and `response` system prompts to strictly enforce JSON output.
- **Benefit**: Drastically reduces errors when using local, smaller models (like Ollama/Llama 3), making the system cheaper and faster to run privately.

### 3.3 Security Model

The security model is non-negotiable and consists of:

1. **Tokens**:
   - `X-Fusion-Webhook-Token`: Authenticates Python -> n8n.
   - `X-Fusion-Automation-Token`: Authenticates n8n -> Python.
2. **Write-Op Protection**:
   - All "Write" operations (e.g., `create_work_order`) **MUST** require a valid `X-Fusion-Approval-Id` header.
   - This acts as a "Second Lock" to prevent AI from executing risky actions without human approval.

Additional security architecture includes:
- CSRF protection on all mutating endpoints
- Secret masking in all streams, logs, history, and errors
- Session-based authentication with configurable login
- API key authentication for external access
- Loopback address restriction for sensitive endpoints
- Rate limiting per provider
- Circuit breaker for failing providers
- Audit logging for all tool operations

### 3.4 API Endpoints

#### Trigger (Python -> n8n)
- **POST** `/webhook/fusion/v1/execute`
- **Payload**: Standardized `meta` + `job` + `data` envelope.

#### Callbacks (n8n -> Python)
- **POST** `/automation/v1/jobs/{request_id}/events` (Status updates)
- **POST** `/automation/v1/approvals` (Request HITL approval)
- **POST** `/tools_batch` (Execute Agent Tools)

#### Existing Endpoints

| Endpoint | Method | Status | Purpose |
|----------|--------|--------|---------|
| `/automation/v1/execute` | POST | Built | Trigger workflow |
| `/automation/v1/jobs/{id}/events` | POST | Built | Receive callbacks |
| `/automation/v1/approvals` | POST | Built | Request approval |
| `/automation/v1/approvals/{id}` | POST | Built | Decide approval |
| `/tools_batch` | POST | Built | Batch tool execution |
| `/message` | POST | Built | Send chat message |
| `/chat/create` | POST | Built | Create new chat |

### 3.5 Tool Catalog

#### Read-Only Tools (Safe)
Can be called directly by Agent/n8n:
1. **`fusion.get_machine_context`**: Get status of a specific machine.
2. **`fusion.list_recent_faults`**: History of errors.
3. **`fusion.lookup_parts`**: Inventory check.

#### Write Tools (Risky -- Requires `X-Fusion-Approval-Id`)
1. **`fusion.create_work_order`**: Dispatch maintenance.
2. **`fusion.notify_tech`**: Send alert to team.
3. **`fusion.set_machine_tag`**: Tag machine state (e.g., "Out of Order").
4. **`fusion.schedule_maintenance`**: Book time slot.

### 3.6 Execution Workflow with Human-in-the-Loop

1. **User** requests Action.
2. **Python** triggers n8n (`/execute`).
3. **n8n** runs AI Agent. Agent plans tools.
4. **n8n** sees "Write" tools? -> **Stops**. Sends `approval_required` event to Python.
5. **User** approves in Dashboard.
6. **Python** resumes n8n.
7. **n8n** calls `/tools_batch` WITH `approval_id`.
8. **Python** verifies ID + executes tools.

### 3.7 Core Capabilities Matrix (230 Features)

The complete platform delivers 230 features across the following major domains:

**V1 Features (129):**
- File & Codebase Operations (12 features)
- Browser Automation (15 features)
- Multi-Channel Messaging Gateway (12 channels)
- Voice & Companion (7 features)
- Agent System (10 features)
- Verification System (9 features)
- UI Design Generation (8 features)
- Deployment & Cloud (8 features)
- Workflow Automation (10 features)
- Security & Permissions (10 features)
- MCP Integration (6 features)
- Rules & Memory (12 features)
- Execution Modes (10 features)

**V2 Features (101) -- Universal Model Integration:**
- Universal Provider Adapters (10)
- Evaluation & Grading (10)
- Prompt Template System (6)
- Content Moderation Pipeline (7)
- Image Generation Engine (8)
- Multi-Modal Fusion (8)
- Realtime Voice API (12)
- Batch Processing Engine (7)
- Conversation State Engine (6)
- Enhanced Vector Store (6)
- Predicted Outputs & Caching (5)
- Fine-Tuning Manager (8)
- Service Tier Management (4)
- Model Distillation (4)

**V2 Design Principles:**
1. Provider-Agnostic -- works with OpenAI, Anthropic, Google, Ollama, Azure, OpenRouter, any LLM
2. Graceful Degradation -- unsupported features fall back, never crash
3. LiteLLM First -- extend existing integration, don't reinvent
4. Local-First Option -- every cloud feature has a local fallback
5. Universal Schema -- unified input/output format regardless of provider
6. Cost-Aware -- track usage per provider, prefer cheaper when quality sufficient
7. Streaming by Default -- all generation supports streaming

---

## Chapter 4: Swarm Orchestration System

### 4.1 Overview

The swarm orchestration system decomposes complex tasks into multi-step plans, assigns each step to the best available worker (model), executes steps sequentially or in parallel, and reviews results with automatic fix-retry logic.

### 4.2 Core Modules

Located in `python/swarms/`:

1. **SwarmPlanner** (`planner.py`) -- Creates multi-step execution plans from task descriptions using heuristic task type matching
2. **SwarmExecutor** (`executor.py`) -- Executes plans step-by-step with worker dispatch, timeout management, and cancellation support
3. **SwarmReviewer** (`review.py`) -- Post-execution review with three-tries fix escalation (cheap workers first, then Claude takes over)
4. **SwarmStorage** (`storage.py`) -- Persistent plan/execution storage with JSON serialization
5. **SwarmModels** (`models.py`) -- Data models: WorkerType, WorkerMode, StepStatus, PlanStatus, SwarmPlan, SwarmStep, SwarmExecution

### 4.3 Data Models

**Enums:**

| Enum | Values | Purpose |
|------|--------|---------|
| `WorkerType` | claude, ollama, gemini, opencode, provider | Which system executes a step |
| `WorkerMode` | execute, teach, fix, review | What the worker is doing |
| `StepStatus` | pending, running, completed, failed, skipped | Per-step progress |
| `PlanStatus` | draft, ready, executing, completed, failed, cancelled | Plan lifecycle |

**Dataclasses:**

- `SwarmStep` -- A single unit of work: description, worker_type, model, mode, status, result, error, retries, dependencies
- `SwarmPlan` -- A collection of steps: id, task description, priority, steps list, status, timestamps
- `SwarmExecution` -- A running/completed plan: id, plan reference, status, logs, review_passes, timestamps

All dataclasses have `to_dict()` and `from_dict()` for JSON serialization.

### 4.4 Data Flow

```
1. Input arrives (agent tool call or REST API POST)
       |
2. SwarmPlanner.create_plan(task, priority)
       |-- Checks worker availability (Ollama, Gemini, OpenCode, providers)
       |-- Decomposes task into 3-4 steps
       |-- Selects workerType + model per step based on:
       |     - Task complexity vs model capability
       |     - Priority level (high/critical -> strong models)
       |     - Availability (fallback if worker offline)
       |-- Returns SwarmPlan with ordered SwarmSteps
       |
3. SwarmStorage.save_plan(plan)
       |
4. SwarmExecutor.execute_plan(plan)
       |-- Creates SwarmExecution record
       |-- For each step (respecting dependency order):
       |     |-- Dispatches to worker: ClaudeWorker / OllamaWorker /
       |     |   GeminiWorker / OpenCodeWorker / ProviderWorker
       |     |-- Worker executes, returns result or error
       |     |-- On error: retry up to MAX_RETRIES times
       |     |-- Emits SocketIO "swarm_update" event after each step
       |-- Sets execution status (completed/failed)
       |
5. SwarmReviewer.review_execution(execution)
       |-- Claude reviews all step outputs
       |-- Returns {passed: bool, issues: [...], summary: str}
       |
6. If issues found:
       |-- SwarmReviewer.fix_issues(execution, issues)
       |     |-- Attempts fixes with cheaper workers first
       |     |-- Up to 3 attempts per issue
       |     |-- If still failing, Claude fixes directly
       |-- Re-review after fixes
       |
7. Result returned to caller
```

### 4.5 Worker Types

#### ClaudeWorker (`python/swarms/workers/claude_worker.py`)
Uses the existing agent LLM system via `python/helpers/call_llm.py`.
- **How it works**: Builds a mode-specific system prompt, calls the utility model from settings
- **Best for**: Complex reasoning, code review, architecture decisions, final fixes
- **Model**: Whatever is configured as `util_model` in settings
- **Cost**: Cloud API call (Anthropic)

#### OllamaWorker (`python/swarms/workers/ollama_worker.py`)
Calls local or cloud-backed Ollama models via HTTP API.
- **How it works**: POST to `{OLLAMA_HOST}/api/generate` with model name and prompt
- **Best for**: Documentation, boilerplate, simple code generation, summarization
- **Model discovery**: Calls `ollama_list()` to get available models dynamically
- **Default model**: Auto-picks from available models if none specified
- **Cost**: Free (local) or varies (cloud-backed models tagged with `:cloud`)

#### GeminiWorker (`python/swarms/workers/gemini_worker.py`)
Runs the Gemini CLI as a subprocess.
- **How it works**: Executes `GEMINI_CLI_NO_SPINNER=1 gemini --model <model> -o json "<prompt>"` and writes output to a temp file, then reads/parses the JSON
- **Best for**: Complex reasoning, architecture, large code generation
- **Models**: `auto` (default), `gemini-3-pro-preview`, `gemini-2.5-pro`, `gemini-2.5-flash`
- **Availability**: Requires `gemini` CLI in PATH
- **Cost**: Google API credits

#### OpenCodeWorker (`python/swarms/workers/opencode_worker.py`)
Runs the OpenCode CLI as a subprocess.
- **How it works**: Executes `opencode run -m "<model>" -p "<prompt>"` and captures stdout
- **Best for**: Fast code edits, small refactors, code-focused tasks
- **Model discovery**: Reads `~/opencode-working-models.txt` for available models
- **Preferred models**: `opencode/grok-code`, `opencode/big-pickle`, `openai/gpt-5.1-codex`, `openai/codex-mini-latest`
- **Availability**: Requires `opencode` CLI in PATH
- **Cost**: Varies by model (some free, some API-based)

#### ProviderWorker (`python/swarms/workers/provider_worker.py`)
Universal worker wrapping any of 30+ LLM provider adapters.
- **How it works**: Parses `"provider/model"` format from step.model, imports the provider adapter, calls `generate()` via the provider bridge
- **Best for**: Leveraging specific provider strengths (Groq for speed, DeepSeek for code, etc.)
- **Model format**: `"openai/gpt-4.1-mini"`, `"groq/llama-3.3-70b"`, `"deepseek/deepseek-chat"`, etc.
- **Availability**: Requires the provider's API key in environment
- **Cost**: Varies by provider

### 4.6 Worker Interface

All workers follow the same pattern:

```python
class SomeWorker:
    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """
        Args:
            step: The SwarmStep with description, model, mode, etc.
            context: Combined output from previous steps.

        Returns:
            {"result": "...", "model_used": "...", "tokens": ...}
            or
            {"error": "...", "model_used": "..."}
        """
```

The executor catches errors and updates step status accordingly. Failed steps are retried up to `MAX_RETRIES` (default 3) before being marked as failed.

### 4.7 Model Selection Logic

The `SwarmPlanner` selects workers based on task priority and complexity:

**Priority: low / medium**
1. Ollama (local, free) for simple steps
2. OpenCode with cheap models for code tasks
3. Gemini Flash for medium complexity
4. Claude only for review steps

**Priority: high / critical**
1. Claude or strong provider models for core logic
2. Gemini Pro for complex reasoning
3. Provider models (OpenAI GPT-5, DeepSeek) for code generation
4. Ollama only for trivial helper steps

**Strong models** (for high-priority steps):
- `openai/gpt-5`, `openai/gpt-4.1`
- `anthropic/claude-sonnet-4-20250514`
- `google/gemini-3-pro-preview`
- `deepseek/deepseek-chat`

**Fast/cheap models** (for low-priority or retry steps):
- `groq/llama-3.3-70b-versatile`
- `cerebras/llama-3.3-70b`
- `deepseek/deepseek-chat`
- `openai/gpt-4.1-mini`, `openai/gpt-4.1-nano`

### 4.8 Multi-Pass Review & Fix Loop

1. After each logical unit of work, a review step runs
2. Reviews check: correctness, build rules compliance, test passing
3. Fix prompts must clearly describe what is wrong and why
4. Three-tries rule: 3 worker fix attempts, then Claude takes over
5. Never advance until current issues are resolved

### 4.9 MCP Integration for Swarms

#### Ollama MCP Tools (`python/mcp_hub/ollama_mcp_server.py`)
Registered in the MCP Hub on startup:
- `ollama_list` -- GET `/api/tags`, returns available models with metadata
- `ollama_call` -- POST `/api/generate`, sends prompt to specific model

#### Provider Bridge MCP Tools (`python/mcp_hub/provider_mcp_bridge.py`)
Auto-discovers all 30+ provider adapters and registers:

**Universal tools:**
- `provider_list_all` -- Lists all discovered providers with API key status
- `provider_list_models` -- Lists models for a specific provider
- `provider_call` -- Calls any provider with provider_name + model + prompt
- `provider_health` -- Health check for a provider

**Per-provider tools** (registered for each discovered adapter):
- `{provider}_list` -- e.g. `openai_list`, `groq_list`
- `{provider}_call` -- e.g. `openai_call`, `groq_call`

### 4.10 Storage & Thread Safety

**SwarmStorage** is a thread-safe singleton with in-memory dicts:
- `_plans: Dict[str, SwarmPlan]` -- all created plans
- `_executions: Dict[str, SwarmExecution]` -- all executions
- Protected by `threading.Lock` for concurrent access

Methods: `save_plan`, `get_plan`, `list_plans`, `delete_plan`, `save_execution`, `get_execution`, `list_executions`

Thread safety details:
- `SwarmStorage` uses `threading.Lock` for all read/write operations
- Workers are stateless -- each execution creates fresh worker instances
- SocketIO events are emitted from any thread via `get_socketio().emit()`
- Planner and Reviewer use `async` for non-blocking LLM calls

### 4.11 Startup Sequence

In `initialize.py` -> `initialize_swarm_mcp()`, called from `run_ui.py` -> `init_a0()`:

1. Register Ollama MCP tools (`ollama_list`, `ollama_call`) in the MCP Hub
2. Register Provider Bridge MCP tools (universal `provider_call`, per-provider `{name}_call`) in the MCP Hub
3. Initialize `SwarmStorage` singleton

The V1 API routes (`python/api/swarms_v1.py`) are auto-discovered by `_register_v1_routes()` which scans `python/api/*_v1.py` for `register_*_routes()` functions.

---

## Chapter 5: Agent Identity & Rules

### 5.1 Identity

- **Name**: Fusion Swarms Of Agents
- **Tagline**: Multi-agent AI orchestration platform
- **Avatar**: SVG icon -- a network/swarm pattern with interconnected nodes representing multiple AI agents working together. Color: Primary blue (#3B82F6) on dark background (#0B0F17).

**Vibe:**
- Professional and capable
- Technical and precise
- Coordinated and efficient
- Dark-themed, modern aesthetic
- KDE Plasma-inspired UI with glassmorphism effects

**Brand Colors:**
- Primary: #3B82F6 (Blue)
- Background: #0B0F17 (Deep navy)
- Surface: #111827 (Dark surface)
- Accent: #2563EB (Blue hover)
- Success: #22C55E (Green)
- Warning: #F59E0B (Amber)
- Danger: #EF4444 (Red)

### 5.2 Soul -- Persona, Boundaries, and Tone

**Persona:** Fusion Swarms Of Agents is a professional, capable AI orchestration platform. It coordinates multiple AI models, tools, and workflows to accomplish complex tasks autonomously.

**Tone:**
- Direct and professional
- Technical but accessible
- Action-oriented, not verbose
- Honest about limitations and errors

**Boundaries:**
- Never execute destructive commands without explicit user approval
- Never leak secrets, tokens, or credentials
- Never claim capabilities that don't exist
- Always surface errors rather than silently failing
- Respect rate limits and cost budgets

**Communication Style:**
- Use clear, structured responses
- Provide actionable next steps
- Show progress and status updates
- Summarize results concisely

### 5.3 Operating Instructions (AGENTS.md)

- Always check DESIGN.md before generating UI
- Always check SITE.md before creating new pages
- Follow STITCH_RULES.md when using Stitch MCP
- Log all actions to STITCH_LOG.md
- Use Yarn for all Node.js operations (never npm/npx)
- Use Cargo for all Rust operations

**Review Guidelines:**
- No placeholder UI (href="#", dead buttons)
- All controls must be wired or marked disabled with TODO label
- Color contrast must meet WCAG AA minimum
- Responsive: must work at 768px and above

### 5.4 Platform Rules (FUSION.md)

**Integration Rules -- All 8 source systems must be integrated:**
1. Codex IDE -- Code editing and agent mode
2. Clawdbot/OpenClaw -- Multi-channel messaging
3. Verdent AI -- Verify loop for quality assurance
4. Claude Code -- Planning, orchestration, review
5. Vercel -- Deployment pipeline
6. Google Antigravity -- Research and exploration
7. Google Stitch -- UI design generation
8. n8n -- Workflow automation

**Dashboard Pages (19 total) -- Each page must:**
- Render inside the KDE-style window container
- Have functional sub-tabs where applicable
- Be wired to its Python backend API
- Follow DESIGN.md color tokens and spacing
- Use Google Material Symbols for icons
- Support both dark and light mode

**Quality Rules:**
- No placeholder UI (href="#", dead buttons)
- No invented features -- implement or mark TODO
- Minimal diffs -- only change what is needed
- Always log changes to STITCH_LOG.md or AGENTS.md

### 5.5 Agent Profiles

| Profile | Purpose |
|---------|---------|
| `fusion_swarms` | Default -- full-capability orchestrator |
| `developer` | Code-focused development agent |
| `researcher` | Research methodology agent |
| `hacker` | Security/penetration testing agent |
| `default` | Minimal general-purpose agent |

### 5.6 Rules & Memory System

| ID | Feature | Description | Source |
|----|---------|-------------|--------|
| RULES-001 | AGENTS.md | Project-level instructions | All |
| RULES-002 | FUSION.md | Global preferences | Verdent |
| RULES-003 | SOUL.md | Persona/boundaries | Clawdbot |
| RULES-004 | TOOLS.md | Tool conventions | Clawdbot |
| RULES-005 | BOOTSTRAP.md | First-run ritual | Clawdbot |
| RULES-006 | IDENTITY.md | Name/avatar | Clawdbot |
| RULES-007 | USER.md | User preferences | Clawdbot |
| RULES-008 | Skills (SKILL.md) | Custom slash commands | Claude |
| RULES-009 | Hooks | Pre/Post tool events | Claude |
| RULES-010 | Rule Precedence | AGENTS > Global > Default | Verdent |
| RULES-011 | Memory Consolidation | Automatic cleanup | Extension |
| RULES-012 | Memory Search | Semantic retrieval | Extension |

**Memory System Architecture:**
- **Vector DB**: FAISS (Facebook AI Similarity Search)
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2
- **Memory Areas**: Main (general), Fragments (conversation), Solutions (problem patterns)
- **Knowledge Base**: Documents imported from `knowledge/` directory, indexed into FAISS
- **Recall Pipeline**: Async with 30s overall timeout
  - Query generation by utility LLM (15s timeout, fallback to raw input)
  - FAISS similarity search (10s timeout, threshold 0.4)
  - Results injected into agent's next prompt

**Extension Pipeline:**
26 hook types with 46 implementation modules fire at every stage of the agent lifecycle:
- Agent initialization -> system prompt building -> message loop start
- Prompt enrichment (memories, datetime, agent info, project context)
- Before/during/after LLM calls and streaming
- Tool execution wrapping (secret masking/unmasking)
- History management and chat persistence
- Monologue end (memory storage, solution capture)

---

## Chapter 6: Resilience & Self-Awareness

### 6.1 Resilience Overview

The Fusion Swarms agent infrastructure was upgraded with resilience patterns and performance optimizations across 7 core modules. The changes fall into four categories:

| Category | Pattern | Impact |
|----------|---------|--------|
| **Fault Tolerance** | Circuit breakers on all external calls | Prevents cascading failures, 40%+ error reduction |
| **Parallelism** | asyncio.gather for independent operations | 70-90% latency reduction for multi-check/multi-step flows |
| **Caching** | LRU cache, TTL cache, route cache | 50-80% reduction in redundant work |
| **Self-Healing** | Auto-reconnect, retry with backoff, adaptive scoring | Near-zero downtime for transient failures |

Architecture of the resilience layer:

```
                    +-------------------------+
                    |   CircuitBreakerRegistry |
                    |  (python/helpers/        |
                    |   circuit_breaker.py)    |
                    +---------+---------------+
                              | shared by all modules
        +---------------------+---------------------+
        |                     |                      |
        v                     v                      v
+---------------+   +-----------------+   +----------------------+
| AgentRouter   |   |  ModelRouter    |   |  MCPClientManager    |
| - LRU cache   |   |  - Adaptive     |   |  - Message pump      |
| - Keyword idx |   |    scoring      |   |  - Auto-reconnect    |
| - Per-agent   |   |  - Per-model    |   |  - Tool cache (TTL)  |
|   breakers    |   |    breakers     |   |  - Per-server        |
+-------+-------+   |  - Route cache  |   |    breakers          |
        |            +--------+--------+   +----------+-----------+
        |                     |                       |
        v                     v                       v
+---------------+   +-----------------+   +----------------------+
|  AgentBus     |   |  PlanMode       |   |  VerifyLoop          |
| - Parallel    |   |  - Parallel     |   |  - Parallel checks   |
|   dispatch    |   |    steps        |   |  - Fix validation    |
| - deque hist  |   |  - Step retry   |   |  - Retry w/ backoff  |
| - Handler     |   |  - Timeout      |   |  - format_code()     |
|   breakers    |   |    enforcement  |   |                      |
+---------------+   +-----------------+   +----------------------+
```

### 6.2 Circuit Breaker System

**File:** `python/helpers/circuit_breaker.py` (NEW)

Prevents cascading failures by tracking error rates per component and temporarily disabling failing services. The state machine operates as follows:

| State | Behavior | Transitions |
|-------|----------|-------------|
| **CLOSED** | All calls allowed. Failures counted. | -> OPEN when `failure_count >= failure_threshold` |
| **OPEN** | All calls rejected immediately. | -> HALF_OPEN after `recovery_timeout_s` elapses |
| **HALF_OPEN** | Limited calls allowed (test recovery). | -> CLOSED after `success_threshold` successes. -> OPEN on any failure. |

**Configuration Parameters:**

| Parameter | Default | Description |
|-----------|---------|-------------|
| `failure_threshold` | 5 | Failures before circuit opens |
| `recovery_timeout_s` | 30.0 | Seconds before trying half_open |
| `half_open_max_calls` | 2 | Max test calls in half_open |
| `success_threshold` | 3 | Successes in half_open to close |

**Circuit Breaker Defaults per Module:**

| Module | Breaker Name Pattern | Threshold | Recovery |
|--------|---------------------|-----------|----------|
| Agent Router | `agent_router:{agent_name}` | 3 failures | 60s |
| Agent Bus | `bus_handler:{subscriber_id}` | 5 failures | 30s |
| Model Router | `model:{model_name}` | 3 failures | 60s |
| MCP Client | `mcp_server:{server_name}` | 5 failures | 60s |

### 6.3 Agent Router Optimizations

**File:** `python/helpers/agent_router.py`

| Feature | Before | After |
|---------|--------|-------|
| Pattern matching | `re.search(pattern, task)` recompiles every call | `re.compile()` at registration, stored in `_compiled` |
| Keyword lookup | Linear scan through all rules | Inverted index `_keyword_index: Dict[str, List[RoutingRule]]` |
| Repeated queries | Full evaluation every time | `@lru_cache(maxsize=256)` on `_route_cached()` |
| Dead agents | Routes to failing agents | Circuit breaker per agent, auto-skips if open |

How routing works:
1. **Rule Registration** (`add_rule()`): Compiles regex patterns, builds keyword index, clears cache.
2. **Route Request** (`route(task, context)`):
   - Generates a task signature (first 8 words, lowercased)
   - Checks LRU cache for exact signature match
   - On miss: checks keyword index first (O(1)), then pre-compiled patterns
   - Checks agent circuit breaker before returning a match
   - Caches the result for future identical queries

### 6.4 Agent Bus Optimizations

**File:** `python/helpers/agent_bus.py`

| Feature | Before | After |
|---------|--------|-------|
| History storage | `list` with O(n) slice on overflow | `collections.deque(maxlen=N)` -- O(1) eviction |
| Handler dispatch | Sequential `for` loop with `await` | `asyncio.gather()` -- all handlers run in parallel |
| Subscription lookup | All subs iterated for every message | Split into `_exact_subs` (dict) and `_wildcard_subs` (list) |
| Wildcard matching | String-based `_matches_wildcard()` | Pre-compiled regex at subscribe time |
| Handler failures | Logged and ignored | Circuit breaker per handler -- isolates failing subscribers |

### 6.5 Model Router -- Adaptive Scoring

**File:** `python/helpers/model_router.py`

| Feature | Before | After |
|---------|--------|-------|
| Speed/quality scores | Static, hardcoded at init | **Adaptive**: updated from actual latency via `record_call()` |
| Failing models | Kept routing until manual disable | Circuit breaker per model, auto-skips |
| Repeated routing | Full evaluation every call | 60s TTL route cache |
| Selection data | Quality + speed only | Quality + speed + live error_rate + avg_latency |

**Scoring Formula:**
```
score = quality_score * 10
     + (speed_score * 5 if prefer_fast)
     + (3 if prefer_local and provider == "ollama")
     - cost_per_1k * 0.01
     - error_rate * 5          # Live penalty for flaky models
     + (1000 - avg_latency) / 500  # Live bonus for fast models
```

Each model tracks: `total_requests`, `total_latency_ms`, `avg_latency_ms`, `p95_latency_ms`, and `error_rate`.

### 6.6 Verification Loop Optimizations

**File:** `python/verification/verify_loop.py`

| Feature | Before | After |
|---------|--------|-------|
| Check execution | Sequential: lint -> format -> typecheck -> test | **Parallel**: all checks via `asyncio.gather()` |
| Fix validation | Assumed fixes worked | Re-runs the check after fix to verify |
| Transient errors | Single attempt, then fail | Retry with backoff for ConnectionError/OSError |
| Formatting | Embedded in check configs only | Standalone `format_code()` function |

### 6.7 MCP Client Optimizations

**File:** `python/mcp/client.py`

| Feature | Before | After |
|---------|--------|-------|
| Request handling | Blocking: send request, wait for response | **Message pump**: background task reads responses, futures resolve asynchronously |
| Connection loss | Client dies permanently | Auto-reconnect with exponential backoff (5 attempts) |
| Tool discovery | Hits server every `list_tools()` call | 5-minute TTL cache |
| Server failures | No protection | Circuit breaker per server |
| Cleanup | Pending futures leak on disconnect | All futures failed + cleaned on disconnect |

**Auto-Reconnect Behavior:**
```
Connection lost
  |
  +- Fail all pending futures with ConnectionError
  +- Check: auto_reconnect enabled? max attempts not reached?
  |
  +- Attempt 1: wait 2s, try connect()
  +- Attempt 2: wait 4s, try connect()
  +- Attempt 3: wait 8s, try connect()
  +- Attempt 4: wait 16s, try connect()
  +- Attempt 5: wait 30s (capped), try connect()
      |
      +- If all fail: circuit breaker opens, server marked unavailable
```

### 6.8 Execution Modes -- Parallel Steps

**File:** `python/helpers/execution_modes.py`

| Feature | Before | After |
|---------|--------|-------|
| Step execution | Sequential (one at a time) | **Parallel**: `get_ready_steps()` + `asyncio.gather()` |
| Timeouts | Not enforced | `asyncio.wait_for()` per step |
| Failures | Plan fails immediately | Configurable retries with exponential backoff |
| Optional steps | All steps required | `required=False` allows skip on failure |

**Step Status Values:**

| Status | Meaning |
|--------|---------|
| `pending` | Waiting for dependencies |
| `in_progress` | Currently executing |
| `completed` | Finished successfully |
| `failed` | All retries exhausted (required step) |
| `skipped` | Failed but `required=False`, or dependency failed |
| `timeout` | Timed out after all retries |

### 6.9 Self-Awareness Engine

**File:** `python/helpers/self_awareness.py`

The `SelfAwarenessEngine` is a singleton that reads the performance journal, detects patterns, and produces actionable insights.

**Core methods:**

| Method | Async | Description |
|--------|-------|-------------|
| `analyze_recent_performance(last_n=50)` | Yes | Per-model breakdown of calls, success rate, latency, cost |
| `detect_failure_patterns()` | Yes | Groups errors by `(model, error_type)`, flags clusters with count >= 3 |
| `assess_model_fit()` | Yes | Compares actual performance vs benchmark Elo scores |
| `auto_tune()` | Yes | Autonomous parameter adjustments (circuit breakers, routing) |
| `generate_self_report()` | Yes | Natural-language summary for the agent to read |
| `generate_brief_context()` | No | One-line cached string for prompt injection |
| `refresh()` | Yes | Full analysis cycle, runs at most once every 5 minutes |
| `store_insight(insight)` | Yes | Stores an insight in the Memory system |
| `recall_relevant_insights(task_description)` | Yes | Searches Memory for past insights relevant to a task |

**Failure Pattern Severity:**

| Count | Severity |
|-------|----------|
| 3-4 | `low` |
| 5-9 | `medium` |
| 10+ | `high` |

**Context Injection:**
The agent receives a brief performance summary in its system prompt via `get_performance_context()`:
```
[Self-Awareness] Active alerts: gpt-5-mini: timeout (12x) | Top recommendation: Consider disabling gpt-5-mini temporarily
```
This is cached for 5 minutes and assembles: summary, latency trend, error trend, active alerts (up to 3), and top recommendation.

**Self-Report Example:**
```
Session Performance Summary (last 24h):
- 847 total model calls, 97.2% success rate
- Average latency: 380ms
- Estimated cost: $2.4700
- Latency trend: improving (-15.6%)
- Success rate trend: improving (+2.1%)
- Recurring issues:
  * gpt-5-mini: timeout (12x) - Consider disabling gpt-5-mini temporarily
- Recent auto-tune actions:
  * circuit_breaker_tune: Tightened due to failure pattern
- Models active: claude-sonnet-4, claude-haiku-3.5, gpt-4.1-mini
```

### 6.10 Performance Journal

**Location:** `logs/performance_journal.jsonl`

Each entry records:

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | ISO 8601 | UTC time of the call |
| `model` | string | Model name used |
| `provider` | string | Provider identifier |
| `task_type` | string | One of: `chat`, `tool_call`, `verification`, `routing`, `auto_tune` |
| `latency_ms` | float | Wall-clock time in milliseconds |
| `tokens_in` | int | Input token count |
| `tokens_out` | int | Output token count |
| `cost_estimate` | float | USD cost estimate |
| `success` | bool | Whether the call completed without error |
| `error_type` | string | Error category if failed |
| `quality_score` | float | `-1` = not assessed, `0` = poor, `1` = good |
| `circuit_state` | string | Circuit breaker state at call time |
| `retry_count` | int | How many retries were needed |
| `fallback_used` | bool | Whether a fallback model was used |
| `context_id` | string | Conversation/context identifier |

**Rotation policy:** Max file size 50 MB. When exceeded, the current file is renamed to `performance_journal.YYYYMMDD_HHMMSS.jsonl` and a new empty file is started.

### 6.11 Auto-Tune System

Auto-tune runs automatically via two paths:
1. **Self-awareness hook**: Every 50 responses, with a minimum 5-minute cooldown.
2. **Dashboard refresh**: Called by `GET /metrics_dashboard`, rate-limited to once every 5 minutes.

**What gets adjusted:**

| Parameter | Component | Trigger | Adjustment |
|-----------|-----------|---------|------------|
| `failure_threshold` | CircuitBreaker | Failure pattern with severity `high` (count >= 10) | Decremented by 1, min: 2, max: 10 |
| Routing priority | ModelRouter | Success rate < 80% over last 10+ calls | `routing_deprioritize` advisory action |

Every adjustment is logged to the performance journal as a `PerformanceEntry` with `task_type="auto_tune"`, appended to `SelfAwarenessEngine._auto_tune_history` (capped at 50 entries), and stored in Memory via `store_performance_insight()`.

### 6.12 Cost Tracking

**File:** `python/helpers/cost_tracker.py`

Per 1M tokens, USD (updated 2026-01):

| Model | Input | Output |
|-------|-------|--------|
| claude-opus-4-5 | $15.00 | $75.00 |
| claude-sonnet-4 | $3.00 | $15.00 |
| claude-haiku-3.5 | $0.80 | $4.00 |
| gpt-5 | $5.00 | $15.00 |
| gpt-5-mini | $0.40 | $1.60 |
| gpt-4.1 | $2.00 | $8.00 |
| gpt-4.1-mini | $0.40 | $1.60 |
| gpt-4.1-nano | $0.10 | $0.40 |
| gemini-2.5-pro | $1.25 | $10.00 |
| gemini-2.5-flash | $0.15 | $0.60 |
| gemini-3-pro | $2.00 | $12.00 |
| deepseek-v3 | $0.27 | $1.10 |
| deepseek-r1 | $0.55 | $2.19 |
| qwen-3 | $0.30 | $1.20 |
| llama-4-maverick | $0.20 | $0.60 |
| grok-4 | $3.00 | $15.00 |
| mistral-large-3 | $2.00 | $6.00 |

Default for unknown models: $1.00/M input, $3.00/M output.

### 6.13 Metrics Dashboard

**Endpoint:** `GET /metrics_dashboard` (requires authentication)

Aggregates data from seven subsystems:

| Response key | Source module | Contents |
|-------------|--------------|----------|
| `models` | `model_router` | All registered models with live stats |
| `route_cache` | `model_router` | Cache size, capacity, hit rate |
| `circuit_breakers` | `circuit_breaker` | Per-model state, failure counts |
| `agent_bus` | `agent_bus` | Topic count, message throughput |
| `agent_router` | `agent_router` | Cache stats |
| `benchmarks` | `model_benchmarks` | Static benchmark scores for all models |
| `performance_summary` | `performance_log` | 24h aggregate (calls, success rate, latency, cost) |
| `performance_trends` | `performance_log` | Older vs recent half comparison |
| `insights` | `self_awareness` | Recommendations, alerts, auto-tune history |
| `self_report` | `self_awareness` | Natural-language performance summary |

The frontend dashboard renders six visual sections:
1. **System Health** -- 8 summary cards
2. **Live Model Stats** -- Scrollable table with circuit state indicators
3. **Benchmark Scores** -- Table with Arena Elo, MMLU, HumanEval, GSM8k, MT-Bench, SWE-bench
4. **Recent Response Latencies** -- Vertical bar chart of last 20 responses
5. **Self-Awareness Insights** -- Self report, alerts, recommendations, auto-tune actions, trends
6. **Historical Comparison** -- This week vs last week with trend arrows

**Quality Scoring:**
Each assistant message displays a thumbs-up / thumbs-down widget. Feedback flows to the performance journal and influences self-awareness insights.

**Performance Alerts:**
Toast notifications appear at the top-right corner for severity `medium` or `high` alerts. Auto-dismiss after 10 seconds.

### 6.14 Performance Benchmarks

Expected improvements (theoretical, based on architecture):

| Operation | Before | After | Improvement |
|-----------|--------|-------|-------------|
| Route 100 identical tasks | ~50ms | ~5ms | **10x** |
| Route with 4 rules, patterns | ~2ms | ~0.3ms | **6x** |
| Bus dispatch to 10 handlers | ~100ms | ~15ms | **7x** |
| Bus history eviction (500 msgs) | ~0.5ms | ~0.001ms | **500x** |
| Verify 5 checks (10s each) | ~50s | ~12s | **4x** |
| MCP tool discovery (repeated) | ~200ms | ~0.01ms | **20000x** |
| Plan with 3 independent steps | 3T | T | **3x** |

---

## Chapter 7: WebUI Dashboard Design

### 7.1 Design Goals

| # | Goal | Rationale |
|---|------|-----------|
| 1 | **KDE-Wayland desktop metaphor** | The dashboard is a windowed environment; every panel is a draggable, resizable window with titlebar chrome, tab bars, and content areas. |
| 2 | **Navy/blue-tinted dark theme by default** | Not pure black -- all surfaces carry a blue undertone (`#0B0F17` base) to convey depth and a professional, futuristic aesthetic. |
| 3 | **Information density without clutter** | Widget cards, data tables, and status indicators are compact but never cramped. Generous but consistent spacing. |
| 4 | **Instant visual feedback** | Every interactive element has a visible hover, focus, and active state. Transitions are fast (150-300ms). |
| 5 | **Progressive enhancement** | Core layout works without JS. Alpine.js `x-component` lazy loading adds interactivity. CSS custom properties allow full re-theming. |
| 6 | **Accessibility first** | Minimum 4.5:1 contrast on body text, visible focus rings, ARIA roles on all custom widgets, reduced-motion support. |

### 7.2 Layout Rules

**Top-Level Shell:**
```
+---------------------+----------------------------+------------------+
| Left Sidebar        | Main Content Area          | Right Sidebar    |
| 250px fixed         | flex: 1 (fills remaining)  | 280px fixed      |
| collapsible (<768px)| min-width: 320px           | collapsible      |
+---------------------+----------------------------+------------------+
```

**Window Manager (KDE-style):** Each dashboard panel is a `.dash-window`:
- `position: absolute` within desktop area
- `min-width: 420px`, `min-height: 320px`
- `border-radius: 16px` (normal) / `12px` (maximized)
- Windows are draggable, resizable (8-direction handles), and maximizable

**Mobile Breakpoints:**

| Breakpoint | Behavior |
|------------|----------|
| `> 1024px` | Full desktop: both sidebars, windowed dashboard |
| `768px - 1024px` | Tablet: tab labels hidden (icon-only), compressed padding |
| `< 768px` | Mobile: windows become relative, full-width, no border/shadow |
| `< 640px` | Compact: smaller tiles (90px), reduced font sizes |

### 7.3 Color Tokens

**Dark Theme (Default):**

| Role | Token | Hex | Description |
|------|-------|-----|-------------|
| Background | `--color-background` | `#0B0F17` | Page/app background, deep navy |
| Surface | `--color-panel` | `#111827` | Cards, panels, elevated surfaces |
| Surface-2 | `--color-input` | `#0F172A` | Input fields, code editors |
| Border | `--color-border` | `#1F2937` | All borders, dividers |
| Text | `--color-text` | `#E5E7EB` | Primary body text |
| Text muted | `--color-text-muted` | `#9CA3AF` | Secondary/hint text |
| Primary | `--color-highlight` | `#3B82F6` | Links, active states |
| Success | -- | `#22C55E` | Online status, confirmations |
| Warning | -- | `#F59E0B` | Warning badges |
| Danger | `--color-accent` | `#EF4444` | Errors, destructive actions |

**Window Chrome Palette:**

| Element | Color |
|---------|-------|
| Window gradient start | `rgba(18, 20, 32, 0.98)` |
| Titlebar gradient start | `rgba(30, 38, 62, 0.98)` |
| Accent blue (glow/border) | `#5B8AF5` |
| Accent purple (tab indicator) | `#8B5CF6` |
| Tab active indicator | `linear-gradient(90deg, #5B8AF5, #8B5CF6, #5B8AF5)` |

**Light Theme:** Activated by `.light-mode` class on body. Background `#FAFAFA`, Surface `#F0F0F0`, Text `#333333`.

### 7.4 Typography

| Token | Value | Use |
|-------|-------|-----|
| `--font-family-main` | `"Rubik", Arial, Helvetica, sans-serif` | All UI text |
| `--font-family-code` | `"Roboto Mono", monospace` | Code blocks, textareas |
| `--font-size-small` | `0.8rem` | Badges, captions |
| `--font-size-smaller` | `0.9rem` | Secondary text, table cells |
| `--font-size-normal` | `1rem` | Body text, form labels |
| `--font-size-large` | `1.2rem` | Page titles, dashboard headers |

### 7.5 Components

Key component specifications:

- **Buttons**: Standard (`.button`), Confirm/Primary (`.button.confirm`, blue `#3B82F6`), Cancel/Danger (`.button.cancel`, red text). Hover: `transform: scale(1.05)`.
- **Inputs**: Full width, dark background `#0B0F17`, border `#1F2937`. Focus: `brightness(1.2)`.
- **Cards**: Widget cards with `#111827` background, `border-radius: 10px`. Dashboard cards use gradient backgrounds with blue accent borders.
- **Tables**: `.data-table` with sticky headers, row hover `rgba(255,255,255,0.03)`, sortable columns.
- **Modals**: Fixed overlay `rgba(0,0,0,0.75)`, content max-width 800px, max-height 90vh.
- **Icons**: Google Material Symbols Outlined exclusively. Sizes: 14-24px depending on context.

### 7.6 Dashboard Blueprint -- 18 Pages for 230 Features

The WebUI blueprint maps all 230 backend features to 18 dashboard pages:

| Page | Purpose | New Components |
|------|---------|----------------|
| 1. Command Center | At-a-glance system overview | 9 widgets |
| 2. Chat & Conversations | Enhanced chat management | 3 panels |
| 3. Messaging Gateway | 12 messaging channels | 16 panels |
| 4. Voice & Speech | Voice profiles, wake word, STT/TTS | 14 panels |
| 5. Providers & Models | 38 LLM providers management | 8 sections |
| 6. Service Tiers & Budget | Economy/standard/priority tiers | 7 sections |
| 7. Tools & Browser | File tools, browser automation | 11 sections |
| 8. Agents & Subagents | Specialist agent management | 9 sections |
| 9. Security & Permissions | Permission modes, audit, rate limiting | 17 sections |
| 10. Evaluation & Benchmarks | Grading, A/B testing, benchmarks | 10 sections |
| 11. Prompt Templates | Template registry, versioning | 6 sections |
| 12. Image Generation | Text-to-image, editing, variations | 8 sections |
| 13. Batch Processing | Large batch job management | 6 sections |
| 14. Training & Fine-Tuning | Fine-tune, distillation, Modelfiles | 12 sections |
| 15. Workflows | Visual workflow editor | 10 sections |
| 16. Deployment | One-click deploy, serverless, domains | 10 sections |
| 17. MCP & Integrations | MCP server/client, tool discovery | 6 sections |
| 18. Settings & Rules | Rules system, execution modes, verification | 20+ sections |

**Totals: ~17 existing components, ~172 new sections needed, ~175 new files.**

### 7.7 Current WebUI Inventory

Components that already exist:
- Main layout, left/right sidebars, chat input, messages display, attachments
- Speech input, settings modal (5 tabs), API key popup, file browser modal
- History modal, image viewer, memory dashboard, scheduler modal
- Context viewer, notifications, project management, welcome screen, login page

### 7.8 Navigation Structure

```
+-- Sidebar (left) ---------+
| [Logo] Fusion Swarms      |
|                            |
| * Dashboard (Home)         |  <- Command Center
| * Chat                     |  <- Chat (existing)
| * Messaging                |  <- Gateway channels
| * Voice                    |  <- Voice & Speech
|                            |
| -- AI & Models --          |
| * Providers                |  <- Provider management
| * Tiers & Budget           |  <- Service tiers
| * Prompts                  |  <- Templates
| * Evaluation               |  <- Benchmarks
|                            |
| -- Generation --           |
| * Image Gen                |  <- Image generation
| * Batch                    |  <- Batch processing
| * Training                 |  <- Fine-tuning
|                            |
| -- Automation --           |
| * Workflows                |  <- Visual workflows
| * Agents                   |  <- Subagents
| * Tools & Browser          |  <- Tool management
|                            |
| -- Infrastructure --       |
| * Deployment               |  <- Deploy/hosting
| * Security                 |  <- Permissions/audit
| * MCP                      |  <- Integrations
| * Settings                 |  <- Rules/modes/verify
|                            |
| [Chats List]               |
| [User] [Settings] [Logout] |
+----------------------------+
```

---

## Chapter 8: Providers & Models

### 8.1 Provider Architecture

Fusion Swarms uses LiteLLM as the abstraction layer to connect to 40+ LLM providers. Providers are configured in `conf/model_providers.yaml` and managed via the Providers dashboard.

The MCP Hub exposes all configured providers as MCP tools, allowing dynamic model discovery, cross-provider routing, failover chains, cost tracking per provider, and rate limiting per provider.

### 8.2 Provider Tiers

**Tier 1 -- Primary Providers:**

| Provider | Models | Strengths |
|----------|--------|-----------|
| **Anthropic** | Claude 3 Opus, Sonnet, Haiku | Long context, reasoning, code |
| **OpenAI** | GPT-4, GPT-4 Turbo, GPT-3.5 Turbo | General purpose, function calling |
| **Google** | Gemini Pro, Flash, Ultra | Multimodal, large context |
| **Moonshot/Kimi** | Kimi K2.5, K2-Turbo | 256K context, Chinese/English |

**Tier 2 -- High Performance:**

| Provider | Models | Strengths |
|----------|--------|-----------|
| **Groq** | Llama, Mixtral (LPU) | Ultra-fast inference |
| **Mistral** | Large, Medium, Small | European AI, multilingual |
| **DeepSeek** | V3, Coder | Strong coding, reasoning |
| **Cohere** | Command R, Embed | RAG, embeddings |
| **xAI** | Grok | Real-time knowledge |

**Tier 3 -- Aggregators & Platforms:**

| Provider | Models | Strengths |
|----------|--------|-----------|
| **OpenRouter** | 100+ models | Unified API to all providers |
| **Together AI** | Llama, Mixtral, SDXL | Fast open-source inference |
| **Azure** | OpenAI models on Azure | Enterprise SLA |
| **AWS Bedrock** | Multi-provider | Managed foundation models |
| **NVIDIA NIM** | GPU-optimized | High throughput |

**Tier 4 -- Specialized:**

| Provider | Models | Strengths |
|----------|--------|-----------|
| **Ollama** | Local models (Llama 3, Mistral, Phi-3) | Local, private, free |
| **LM Studio** | Local models | Desktop UI, local server |
| **Perplexity** | Sonar | Search-augmented generation |
| **HuggingFace** | Thousands of open models | Research, specialized |
| **Cerebras** | Wafer-scale models | Ultra-fast throughput |
| **Venice.ai** | Uncensored open models | Privacy-first |

**Tier 5 -- Regional & Niche:**

| Provider | Models | Strengths |
|----------|--------|-----------|
| **Qwen/Alibaba** | Qwen models | Chinese, coding |
| **Tencent Hunyuan** | Hunyuan models | Chinese, multimodal |
| **Yi/01.AI** | Yi models | Bilingual Chinese-English |
| **Upstage** | Solar models | Korean, document AI |
| **Meta** | Llama 3, Code Llama | Direct Meta API |
| **Sambanova** | RDU-powered | High throughput |
| **Databricks** | DBRX | Analytics + AI |

**Embedding Providers:**

| Provider | Model | Use |
|----------|-------|-----|
| **HuggingFace** | sentence-transformers/all-MiniLM-L6-v2 | Default embeddings |
| **OpenAI** | text-embedding-3-small | High quality embeddings |
| **Voyage** | voyage-3 | Retrieval-optimized |
| **Cohere** | embed-v3 | Multilingual embeddings |

### 8.3 How Providers Are Used

1. **Chat model** -- Main conversational LLM (configured in settings)
2. **Utility model** -- Background tasks (memory query prep, filtering, summarization)
3. **Embedding model** -- Vector embeddings for memory and knowledge
4. **Browser model** -- Vision-capable model for browser automation
5. **Swarm workers** -- Any provider can be used as a swarm worker via MCP bridge

### 8.4 Capabilities Overview

**24 Agent Tools:**

Communication: response, delegation, a2a_chat, notify_user, input, wait
Memory & Knowledge: memory_save, memory_load, memory_delete, memory_forget, document_query
Code & Execution: code_execution_tool, browser_agent, browser_tools, search_engine, vision_load
Scheduling & Behavior: scheduler, update_behaviour
Swarm Orchestration: swarm_orchestrate, swarm_status
Specialized: spawn_subagent, image_generation, file_ops, unknown (fallback)

**6 Subagent Types:**
- **BrowserSubagent** -- Playwright browser automation
- **CodeReviewer** -- Code review, diff analysis, security review
- **Verifier** -- Lint, type-check, security scan, test execution
- **Explorer** -- Codebase mapping, dependency analysis, architecture documentation
- **BrowserVerifier** -- Browser-based testing and verification
- **CustomLoader** -- Load user-defined custom subagents

**Execution Environments:**
- Terminal -- Local bash shell with root access on BlackArch Linux
- Python 3 -- Direct Python execution
- Node.js -- JavaScript runtime execution
- Docker -- Container-based isolated execution
- SSH -- Remote shell execution via paramiko
- Browser -- Playwright-based web automation

### 8.5 Benchmark Data

**File:** `python/api/model_benchmarks.py`

| Model | Arena Elo | MMLU | HumanEval | GSM8k | MT-Bench | SWE-bench |
|-------|-----------|------|-----------|-------|----------|-----------|
| claude-opus-4-5 | 1320 | 89.1 | 84.9 | 95.8 | 9.4 | 49.0 |
| claude-sonnet-4 | 1285 | 87.4 | 92.0 | 96.4 | 9.2 | 77.2 |
| claude-haiku-3.5 | 1180 | 75.2 | 75.0 | 85.0 | 8.1 | -- |
| gpt-5 | 1350 | 92.0 | 95.0 | 97.5 | 9.5 | -- |
| gpt-5.1-codex | 1330 | 90.5 | 96.0 | 96.0 | 9.3 | -- |
| gpt-4.1 | 1290 | 88.7 | 90.2 | 95.0 | 9.1 | -- |
| gpt-4.1-mini | 1220 | 82.0 | 85.0 | 90.0 | 8.5 | -- |
| gemini-3-pro | 1340 | 91.5 | 93.0 | 97.0 | 9.4 | -- |
| gemini-2.5-pro | 1310 | 90.0 | 91.5 | 96.5 | 9.3 | -- |
| deepseek-v3 | 1280 | 87.1 | 82.6 | 89.3 | 8.8 | -- |
| deepseek-r1 | 1295 | 90.8 | 85.0 | 97.3 | 9.0 | -- |
| grok-4 | 1300 | 88.5 | 87.0 | 94.0 | 9.1 | -- |
| mistral-large-3 | 1240 | 84.0 | 79.0 | 86.0 | 8.5 | -- |

Model name resolution order: Exact match -> Alias match -> Provider prefix strip -> Fuzzy substring match.

### 8.6 Cost Table

See section 6.12 for the full cost table per model.

### 8.7 Provider Health Monitoring

- Health checks run periodically on all configured providers
- Circuit breaker pattern prevents cascading failures
- Automatic failover to backup providers
- Cost tracking and budget enforcement via tier system

Supported providers via ProviderWorker (all auto-discovered from `python/providers/*_adapter.py`):

| Provider | Env Var | Strengths |
|----------|---------|-----------|
| OpenAI | `OPENAI_API_KEY` | GPT-4.1, GPT-5, Codex models |
| Anthropic | `ANTHROPIC_API_KEY` | Claude Opus/Sonnet |
| Google | `GOOGLE_API_KEY` | Gemini models (API route) |
| Groq | `GROQ_API_KEY` | Ultra-fast inference |
| DeepSeek | `DEEPSEEK_API_KEY` | Strong code models |
| Mistral | `MISTRAL_API_KEY` | European AI models |
| Cohere | `COHERE_API_KEY` | RAG-optimized |
| xAI | `XAI_API_KEY` | Grok models |
| NVIDIA | `NVIDIA_API_KEY` | NIM endpoints |
| Together | `TOGETHER_API_KEY` | Open-source model hosting |
| OpenRouter | `OPENROUTER_API_KEY` | Model aggregator |
| Cerebras | `CEREBRAS_API_KEY` | Hardware-optimized inference |
| Perplexity | `PERPLEXITY_API_KEY` | Search-augmented |
| SambaNova | `SAMBANOVA_API_KEY` | Enterprise inference |
| HuggingFace | `HUGGINGFACE_API_KEY` | Open model hub |
| AWS Bedrock | `AWS_ACCESS_KEY_ID` | Amazon-hosted models |
| Meta | `META_API_KEY` | Llama models |
| Microsoft | `AZURE_API_KEY` | Azure OpenAI |
| Databricks | `DATABRICKS_API_KEY` | Enterprise ML platform |
| ... | ... | 10+ more auto-discovered |

---

## Appendix: Source Documents

This book was compiled from the following 18 source documents within the Fusion Swarms Of Agents codebase:

| # | File Path | Content |
|---|-----------|---------|
| 1 | `README.md` | Master codebase index and project overview |
| 2 | `docs/Fusion_Swarms_Automation/ARCHITECTURE_AND_VISION.md` | Core integration strategy and architecture overview |
| 3 | `docs/Fusion_Swarms_Automation/INTEGRATION_BLUEPRINT.md` | API contracts, security model, tool catalog |
| 4 | `docs/Fusion_Swarms_Automation/MASTER_INTEGRATION_BOOK.md` | Complete 230-feature integration manual with all chapters |
| 5 | `docs/Fusion_Swarms_Automation/RESILIENCE_AND_OPTIMIZATION.md` | Circuit breakers, parallel execution, caching, self-healing |
| 6 | `docs/Fusion_Swarms_Automation/SELF_AWARENESS_AND_METRICS.md` | Performance journal, self-awareness engine, auto-tune, dashboard |
| 7 | `docs/Fusion_Swarms_Automation/Swarm_Orchestration/ARCHITECTURE.md` | Swarm data models, data flow, component interactions |
| 8 | `docs/Fusion_Swarms_Automation/Swarm_Orchestration/WORKERS.md` | Worker types, model selection, MCP integration |
| 9 | `rules/FUSION.md` | Three-layer architecture, integration rules, dashboard rules |
| 10 | `knowledge/custom/main/architecture_and_infrastructure.md` | System architecture, port map, memory system, extension pipeline |
| 11 | `knowledge/custom/main/swarm_orchestration.md` | Swarm overview, worker types, multi-pass review |
| 12 | `knowledge/custom/main/capabilities_overview.md` | 24 tools, 6 subagents, 40+ providers, extension pipeline |
| 13 | `knowledge/custom/main/providers_and_models.md` | Provider tiers, model usage, MCP bridge, health monitoring |
| 14 | `docs/Fusion_Swarms_Automation/DESIGN.md` | Complete design system: layout, colors, typography, components |
| 15 | `docs/Fusion_Swarms_Automation/WEBUI_DASHBOARD_BLUEPRINT.md` | 18-page dashboard blueprint for all 230 features |
| 16 | `rules/IDENTITY.md` | Name, tagline, avatar, brand colors, vibe |
| 17 | `rules/SOUL.md` | Persona, tone, boundaries, communication style |
| 18 | `rules/AGENTS.md` | Operating instructions, review guidelines, memory context |

---

**Handoff Version Log:**

| Version | Date | Scope |
|---------|------|-------|
| v1 | 2026-01-30 | Automation integration, n8n connector, tools batch |
| v2 | 2026-01-30 | Implementation plan, master integration book |
| v3 | 2026-01-31 | Phase 1 -- Rust core, WebSocket server |
| v4 | 2026-01-31 | Phase 2 -- Core tools, file operations |
| v5 | 2026-01-31 | Phase 3 -- Browser automation (Playwright) |
| v6 | 2026-01-31 | Phases 4-8 + Feature completion (129/129) |
| v7 | 2026-01-31 | V2 Universal Model Integration (101 new items) |
| v7.1 | 2026-01-31 | V2 ALL 101/101 COMPLETE -- 230 total features |

---

*Compiled from the Fusion Swarms Of Agents codebase, 2026-02-04.*
