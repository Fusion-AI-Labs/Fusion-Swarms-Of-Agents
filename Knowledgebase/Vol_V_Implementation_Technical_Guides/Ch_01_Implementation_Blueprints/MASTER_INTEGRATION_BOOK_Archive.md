# FUSION SWARMS OF AGENTS
## Complete Integration & Build Manual

**Version:** 2.0
**Date:** 2026-01-30
**Status:** Active Development
**Build Target:** Rust + WebSocket (Low Latency)
**Containment:** venv + Docker

---

# TABLE OF CONTENTS

## PART I: FOUNDATION
- [Chapter 1: Vision & Architecture](#chapter-1-vision--architecture)
- [Chapter 2: Current State Analysis](#chapter-2-current-state-analysis)
- [Chapter 3: Technology Stack](#chapter-3-technology-stack)

## PART II: CORE CAPABILITIES (150+ Features)
- [Chapter 4: Core Functional Tools](#chapter-4-core-functional-tools)
- [Chapter 5: File & Codebase Operations](#chapter-5-file--codebase-operations)
- [Chapter 6: Browser Automation](#chapter-6-browser-automation)
- [Chapter 7: Multi-Channel Messaging Gateway](#chapter-7-multi-channel-messaging-gateway)
- [Chapter 8: Voice & Companion](#chapter-8-voice--companion)
- [Chapter 9: Agent System](#chapter-9-agent-system)
- [Chapter 10: Verification System](#chapter-10-verification-system)
- [Chapter 11: UI Design Generation](#chapter-11-ui-design-generation)
- [Chapter 12: Deployment & Cloud](#chapter-12-deployment--cloud)
- [Chapter 13: Workflow Automation](#chapter-13-workflow-automation)
- [Chapter 14: Security & Permissions](#chapter-14-security--permissions)
- [Chapter 15: MCP Integration](#chapter-15-mcp-integration)
- [Chapter 16: Rules & Memory System](#chapter-16-rules--memory-system)
- [Chapter 17: Execution Modes & Controls](#chapter-17-execution-modes--controls)
- [Chapter 18: API Layer](#chapter-18-api-layer)

## PART III: IMPLEMENTATION
- [Chapter 19: Phase 1 - Foundation](#chapter-19-phase-1---foundation)
- [Chapter 20: Phase 2 - Core Tools](#chapter-20-phase-2---core-tools)
- [Chapter 21: Phase 3 - Browser & Automation](#chapter-21-phase-3---browser--automation)
- [Chapter 22: Phase 4 - Multi-Channel](#chapter-22-phase-4---multi-channel)
- [Chapter 23: Phase 5 - Agent System](#chapter-23-phase-5---agent-system)
- [Chapter 24: Phase 6 - Verification & Security](#chapter-24-phase-6---verification--security)
- [Chapter 25: Phase 7 - UI Generation & Deployment](#chapter-25-phase-7---ui-generation--deployment)
- [Chapter 26: Phase 8 - Final Integration](#chapter-26-phase-8---final-integration)

## PART IV: TESTING & VERIFICATION
- [Chapter 27: Testing Protocol](#chapter-27-testing-protocol)
- [Chapter 28: Dashboard Verification](#chapter-28-dashboard-verification)
- [Chapter 29: Integration Tests](#chapter-29-integration-tests)

## PART V: APPENDICES
- [Appendix A: Source Inspirations](#appendix-a-source-inspirations)
- [Appendix B: API Reference](#appendix-b-api-reference)
- [Appendix C: Configuration Reference](#appendix-c-configuration-reference)
- [Appendix D: Handoff Version Log](#appendix-d-handoff-version-log)

---

# PART I: FOUNDATION

---

## Chapter 1: Vision & Architecture

### 1.1 Mission Statement

**Fusion Swarms Of Agents** will become a **unified, all-in-one autonomous agent platform** that combines ALL capabilities from the following systems into a single, cohesive platform:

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

### 1.2 Architecture Principles

1. **Rust Core with WebSocket**: Low-latency communication using Rust and native WebSocket (not Socket.io)
2. **Python Orchestration**: High-level orchestration via Python/Flask for flexibility
3. **Containment**: venv for development, Docker for production
4. **Browser Extension**: Native extension for browser integration
5. **MCP Protocol**: Standard Model Context Protocol for tool interoperability
6. **Human-in-the-Loop**: Approval gates for all risky operations

### 1.3 System Topology

```
┌─────────────────────────────────────────────────────────────────┐
│                    FUSION SWARMS OF AGENTS                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐          │
│  │ Web UI      │    │ Browser Ext │    │ Voice/Wake  │          │
│  │ (Dashboard) │    │ (Companion) │    │ (Speech)    │          │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘          │
│         │                  │                  │                  │
│         └──────────────────┼──────────────────┘                  │
│                            │                                     │
│                    ┌───────▼───────┐                             │
│                    │  WebSocket    │  (Rust/Low Latency)         │
│                    │  Gateway      │                             │
│                    └───────┬───────┘                             │
│                            │                                     │
│  ┌─────────────────────────┼─────────────────────────┐          │
│  │                         │                         │          │
│  │  ┌─────────────┐  ┌─────▼─────┐  ┌─────────────┐  │          │
│  │  │ Automation  │  │   Agent   │  │ Messaging   │  │          │
│  │  │ Engine      │◄─┤   Core    ├─►│ Gateway     │  │          │
│  │  └─────────────┘  └─────┬─────┘  └─────────────┘  │          │
│  │                         │                         │          │
│  │  ┌─────────────┐  ┌─────▼─────┐  ┌─────────────┐  │          │
│  │  │ Browser     │  │   Tool    │  │ Verification│  │          │
│  │  │ Controller  │◄─┤  System   ├─►│ Engine      │  │          │
│  │  └─────────────┘  └─────┬─────┘  └─────────────┘  │          │
│  │                         │                         │          │
│  │  ┌─────────────┐  ┌─────▼─────┐  ┌─────────────┐  │          │
│  │  │ UI Design   │  │  Memory   │  │ Deployment  │  │          │
│  │  │ Generator   │◄─┤  System   ├─►│ Engine      │  │          │
│  │  └─────────────┘  └───────────┘  └─────────────┘  │          │
│  │                                                   │          │
│  │              PYTHON ORCHESTRATION LAYER           │          │
│  └───────────────────────────────────────────────────┘          │
│                                                                  │
│  ┌───────────────────────────────────────────────────┐          │
│  │                   RUST CORE                        │          │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐            │          │
│  │  │WebSocket│  │  File   │  │ Process │            │          │
│  │  │ Server  │  │  Ops    │  │ Manager │            │          │
│  │  └─────────┘  └─────────┘  └─────────┘            │          │
│  └───────────────────────────────────────────────────┘          │
│                                                                  │
│  ┌───────────────────────────────────────────────────┐          │
│  │                   STORAGE                          │          │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐            │          │
│  │  │ Memory  │  │ Vector  │  │ Chat    │            │          │
│  │  │ (FAISS) │  │ DB      │  │ History │            │          │
│  │  └─────────┘  └─────────┘  └─────────┘            │          │
│  └───────────────────────────────────────────────────┘          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Chapter 2: Current State Analysis

### 2.1 Existing Components (Operational)

| Component | Status | Location |
|-----------|--------|----------|
| Flask Web Server | ✅ Active | `run_ui.py` |
| Agent Core | ✅ Active | `agent.py` |
| Model Providers | ✅ Active | `models.py` |
| WebUI Dashboard | ✅ Active | `webui/` |
| Chat System | ✅ Active | `python/api/message.py` |
| Tool System | ✅ Active | `python/tools/` |
| Extension System | ✅ Active | `python/extensions/` |
| Memory System | ✅ Active | `memory/`, `python/helpers/memory.py` |
| Browser Extension | ✅ Active | `browser-extension/` |
| Automation API | ✅ Active | `python/api/automation.py` |
| n8n Connector | ✅ Active | `python/helpers/n8n.py` |
| Tools Batch | ✅ Active | `python/api/tools_batch.py` |

### 2.2 Dashboard Verification Status

**Last Verified:** 2026-01-30
**HTTP Status:** 200 OK
**URL:** http://localhost:5000/
**Chat UI:** Operational
**Composer:** Operational

### 2.3 Features To Build

| Category | Count | Priority |
|----------|-------|----------|
| File/Codebase Ops | 12 | HIGH |
| Browser Automation | 15 | HIGH |
| Multi-Channel Gateway | 12 | MEDIUM |
| Voice & Companion | 7 | LOW |
| Agent System | 10 | HIGH |
| Verification System | 9 | HIGH |
| UI Design Generation | 8 | MEDIUM |
| Deployment & Cloud | 8 | MEDIUM |
| Workflow Automation | 10 | HIGH |
| Security & Permissions | 10 | HIGH |
| MCP Integration | 6 | HIGH |
| Rules & Memory | 12 | HIGH |
| Execution Modes | 10 | HIGH |
| API Layer | 10+ | IN PROGRESS |

**TOTAL: 139+ new features across 14 categories**

---

## Chapter 3: Technology Stack

### 3.1 Core Technologies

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

### 3.2 Build Requirements

**Rust Core:**
- Rust 1.75+
- Cargo
- tokio (async runtime)
- warp/axum (WebSocket)
- serde (serialization)

**Python Layer:**
- Python 3.11+
- venv containment
- Flask 3.0+
- Flask-SocketIO
- LiteLLM
- Playwright
- FastMCP

**Frontend:**
- Yarn (NO npm/npx)
- Alpine.js 3.x
- Socket.io client

### 3.3 Containment Strategy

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

---

# PART II: CORE CAPABILITIES (150+ Features)

---

## Chapter 4: Core Functional Tools

### 4.1 Overview
These are the foundational capabilities that already exist and will be enhanced.

### 4.2 Feature Matrix

| ID | Feature | Description | Status | Location |
|----|---------|-------------|--------|----------|
| CORE-001 | Code Execution | Bash, Python, Node.js execution | ✅ Existing | `python/tools/code_execution_tool.py` |
| CORE-002 | System Access | Root terminal, package management | ✅ Existing | `python/helpers/shell_local.py` |
| CORE-003 | Vision Analysis | Multimodal image loading/analysis | ✅ Existing | `python/tools/vision_load.py` |
| CORE-004 | Agent Delegation | Spawn subordinate agents | ✅ Existing | `python/tools/call_subordinate.py` |
| CORE-005 | Memory Management | Save/retrieve context | ✅ Existing | `python/helpers/memory.py` |

### 4.3 Enhancement Tasks

| Task ID | Description | Priority |
|---------|-------------|----------|
| CORE-E01 | Add sandboxed execution mode | HIGH |
| CORE-E02 | Implement execution checkpointing | HIGH |
| CORE-E03 | Add execution audit logging | MEDIUM |

---

## Chapter 5: File & Codebase Operations

### 5.1 Overview
Comprehensive file system operations inspired by Verdent AI and Claude Code.

### 5.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| FILE-001 | file_read | Read files with line context, range support | 🔨 Build | Verdent/Claude |
| FILE-002 | file_edit | Exact-match replacements, preserve formatting | 🔨 Build | Verdent/Claude |
| FILE-003 | file_write | Create/overwrite files | 🔨 Build | Verdent/Claude |
| FILE-004 | list_dir | Directory tree inspection | 🔨 Build | All agents |
| FILE-005 | glob | Pattern-based file discovery | 🔨 Build | All agents |
| FILE-006 | grep_file | List files matching regex | 🔨 Build | Verdent/Claude |
| FILE-007 | grep_content | Regex search with context | 🔨 Build | Verdent/Claude |
| FILE-008 | bash | Shell commands with sandbox | 🔨 Build | Claude Code |
| FILE-009 | Fresh Read Method | Always read before edit | 🔨 Build | Best practice |
| FILE-010 | Minimal Scope | Smallest safe change | 🔨 Build | Best practice |
| FILE-011 | Git Checkpoints | Status/diff/commit tracking | 🔨 Build | All agents |
| FILE-012 | File Watcher | Real-time file change detection | 🔨 Build | Extension |

### 5.3 Implementation Specification

**file_read Tool:**
```python
class FileReadTool(Tool):
    """
    Read files with line context and range support.

    Args:
        file_path: Absolute path to file
        start_line: Optional start line (1-indexed)
        end_line: Optional end line

    Returns:
        File content with line numbers
    """
```

**file_edit Tool:**
```python
class FileEditTool(Tool):
    """
    Exact-match targeted replacements.

    Args:
        file_path: Absolute path to file
        old_string: Exact text to replace
        new_string: Replacement text
        replace_all: Replace all occurrences

    Returns:
        Success/failure with diff
    """
```

---

## Chapter 6: Browser Automation

### 6.1 Overview
Full browser control inspired by Clawdbot, Verdent, and Antigravity.

### 6.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| BROWSER-001 | Browser Launch | Open URLs at 1920×1080 | 🔨 Build | Verdent |
| BROWSER-002 | Browser Click | Coordinate-based clicking | 🔨 Build | All |
| BROWSER-003 | Browser Type | Type into elements | 🔨 Build | All |
| BROWSER-004 | Browser Scroll | Up/down scrolling | 🔨 Build | All |
| BROWSER-005 | Browser Screenshot | Capture state | 🔨 Build | Clawdbot |
| BROWSER-006 | Browser Snapshot | Structured DOM dump | 🔨 Build | Clawdbot |
| BROWSER-007 | Console Reading | Read browser console | 🔨 Build | Antigravity |
| BROWSER-008 | Video Recording | Record sessions | 🔨 Build | Antigravity |
| BROWSER-009 | Tab Management | List/open/focus/close | 🔨 Build | Clawdbot |
| BROWSER-010 | Form Filling | Fill forms, upload | 🔨 Build | Clawdbot |
| BROWSER-011 | Dialog Handling | Handle alerts | 🔨 Build | Clawdbot |
| BROWSER-012 | PDF Export | Export as PDF | 🔨 Build | Clawdbot |
| BROWSER-013 | JS Evaluation | Run JS in browser | 🔨 Build | Clawdbot |
| BROWSER-014 | Session Persistence | Stateful sessions | 🔨 Build | Verdent |
| BROWSER-015 | URL Allowlist | Restrict navigation | 🔨 Build | Antigravity |

---

## Chapter 7: Multi-Channel Messaging Gateway

### 7.1 Overview
Multi-platform messaging inspired by Clawdbot/OpenClaw.

### 7.2 Feature Matrix

| ID | Channel | Status | Priority |
|----|---------|--------|----------|
| MSG-001 | WebChat | 🔨 Build | HIGH |
| MSG-002 | WhatsApp | 🔨 Build | MEDIUM |
| MSG-003 | Telegram | 🔨 Build | MEDIUM |
| MSG-004 | Slack | 🔨 Build | MEDIUM |
| MSG-005 | Discord | 🔨 Build | MEDIUM |
| MSG-006 | Google Chat | 🔨 Build | LOW |
| MSG-007 | Signal | 🔨 Build | LOW |
| MSG-008 | iMessage | 🔨 Build | LOW |
| MSG-009 | Microsoft Teams | 🔨 Build | LOW |
| MSG-010 | Matrix | 🔨 Build | LOW |
| MSG-011 | SMS | 🔨 Build | LOW |
| MSG-012 | Email | 🔨 Build | MEDIUM |

### 7.3 Gateway Features

| ID | Feature | Description |
|----|---------|-------------|
| GW-001 | Multi-agent Routing | Isolated agents per channel |
| GW-002 | DM Pairing | Allowlist flow for DMs |
| GW-003 | Presence Indicators | Typing, online status |
| GW-004 | Session Management | Per-user sessions |
| GW-005 | Message Routing Rules | Configurable routing |

---

## Chapter 8: Voice & Companion

### 8.1 Overview
Voice control and companion features from Clawdbot.

### 8.2 Feature Matrix

| ID | Feature | Description | Status |
|----|---------|-------------|--------|
| VOICE-001 | Voice Wake | "Hey Fusion" wake word | 🔨 Build |
| VOICE-002 | Talk Mode | Always-on speech input | 🔨 Build |
| VOICE-003 | Voice Output | Text-to-speech responses | 🔨 Build |
| VOICE-004 | Camera Integration | Snap/clip from camera | 🔨 Build |
| VOICE-005 | Screen Recording | Record desktop/canvas | 🔨 Build |
| VOICE-006 | Location Services | Get device location | 🔨 Build |
| VOICE-007 | Notifications | Push notifications | 🔨 Build |

---

## Chapter 9: Agent System

### 9.1 Overview
Multi-agent orchestration inspired by Verdent and Claude Code.

### 9.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| AGENT-001 | Subagents | Specialist agents with own context | 🔨 Build | Verdent |
| AGENT-002 | @Verifier | Correctness/logic/syntax checks | 🔨 Build | Verdent |
| AGENT-003 | @Explorer | Repo discovery, architecture | 🔨 Build | Verdent |
| AGENT-004 | @Code-reviewer | Quality/security/perf review | 🔨 Build | Verdent |
| AGENT-005 | @Browser | Browser automation subagent | 🔨 Build | Antigravity |
| AGENT-006 | Custom Subagents | User-defined specialists | 🔨 Build | All |
| AGENT-007 | Agent Routing | Auto-select based on task | 🔨 Build | Verdent |
| AGENT-008 | Agent Isolation | Separate context windows | 🔨 Build | All |
| AGENT-009 | spawn_subagent | Dispatch specialists | 🔨 Build | Verdent |
| AGENT-010 | Agent Communication | Inter-agent messaging | 🔨 Build | Extension |

---

## Chapter 10: Verification System

### 10.1 Overview
Continuous verification inspired by Verdent's Verify Loop.

### 10.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| VERIFY-001 | Verify Loop | Continuous validation | 🔨 Build | Verdent |
| VERIFY-002 | Linter Integration | ESLint, Pylint, Rubocop | 🔨 Build | Verdent |
| VERIFY-003 | Type Checker | tsc, mypy, Flow | 🔨 Build | Verdent |
| VERIFY-004 | Formatter | Prettier, Black, gofmt | 🔨 Build | Verdent |
| VERIFY-005 | Security Scanner | npm audit, Snyk, Bandit | 🔨 Build | Verdent |
| VERIFY-006 | Test Runner | Unit/integration/E2E | 🔨 Build | Verdent |
| VERIFY-007 | Browser Verify | Screenshot comparison | 🔨 Build | Verdent |
| VERIFY-008 | Auto-fix Cycles | Fix and revalidate | 🔨 Build | Verdent |
| VERIFY-009 | Build Verification | Compile/build checks | 🔨 Build | Extension |

---

## Chapter 11: UI Design Generation

### 11.1 Overview
AI-powered UI generation inspired by Google Stitch.

### 11.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| UI-001 | Text → UI | Natural language to UI | 🔨 Build | Stitch |
| UI-002 | Image → UI | Wireframe to UI | 🔨 Build | Stitch |
| UI-003 | Variants | Generate alternatives | 🔨 Build | Stitch |
| UI-004 | Code Export | HTML/CSS/JS output | 🔨 Build | Stitch |
| UI-005 | Figma Export | Design handoff | 🔨 Build | Stitch |
| UI-006 | Design System | DESIGN.md consistency | 🔨 Build | Stitch |
| UI-007 | Components | React/Vue/Svelte gen | 🔨 Build | Stitch |
| UI-008 | Theme Refinement | Iterative adjustments | 🔨 Build | Stitch |

---

## Chapter 12: Deployment & Cloud

### 12.1 Overview
Deployment capabilities inspired by Vercel.

### 12.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| DEPLOY-001 | One-click Deploy | Deploy from prompt | 🔨 Build | Vercel |
| DEPLOY-002 | Preview Deploys | Per-branch deployments | 🔨 Build | Vercel |
| DEPLOY-003 | Environment Mgmt | Dev/staging/prod | 🔨 Build | Vercel |
| DEPLOY-004 | Serverless Func | Node.js/Edge runtime | 🔨 Build | Vercel |
| DEPLOY-005 | Cron Jobs | Scheduled execution | 🔨 Build | Vercel |
| DEPLOY-006 | Build Output API | Standard output format | 🔨 Build | Vercel |
| DEPLOY-007 | Domain Management | Custom domains | 🔨 Build | Vercel |
| DEPLOY-008 | Logs & Monitoring | Build/runtime logs | 🔨 Build | Vercel |

---

## Chapter 13: Workflow Automation

### 13.1 Overview
Visual workflow automation inspired by n8n.

### 13.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| WF-001 | Visual Editor | Drag-drop workflows | 🔨 Build | n8n |
| WF-002 | Webhook Triggers | HTTP-triggered workflows | ✅ Built | n8n |
| WF-003 | Schedule Triggers | Cron-based execution | 🔨 Build | n8n |
| WF-004 | App Triggers | Third-party events | 🔨 Build | n8n |
| WF-005 | Code Node | Custom JS/Python | 🔨 Build | n8n |
| WF-006 | HTTP Request | API calls in workflows | 🔨 Build | n8n |
| WF-007 | Error Workflows | Automatic error handling | 🔨 Build | n8n |
| WF-008 | Queue Mode | Scalable execution | 🔨 Build | n8n |
| WF-009 | Templates | Pre-built automations | 🔨 Build | n8n |
| WF-010 | AI Agent Node | AI in workflows | 🔨 Build | n8n |

---

## Chapter 14: Security & Permissions

### 14.1 Overview
Comprehensive security inspired by Claude Code and Antigravity.

### 14.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| SEC-001 | Permission Modes | default/plan/acceptEdits/dontAsk/bypass | 🔨 Build | Claude |
| SEC-002 | Checkpointing | Undo points before edits | 🔨 Build | Claude |
| SEC-003 | Sandboxed Exec | OS-level isolation | 🔨 Build | Claude |
| SEC-004 | Tool Allow/Deny | Control tool access | 🔨 Build | Claude |
| SEC-005 | URL Allowlist | Browser restriction | 🔨 Build | Antigravity |
| SEC-006 | Command Deny | Block dangerous commands | 🔨 Build | Antigravity |
| SEC-007 | HITL Gates | Approval for risky actions | ✅ Built | n8n |
| SEC-008 | Audit Logging | Complete action trail | ✅ Built | All |
| SEC-009 | Secrets Protection | Never expose .env/keys | 🔨 Build | All |
| SEC-010 | Rate Limiting | Request throttling | 🔨 Build | Extension |

---

## Chapter 15: MCP Integration

### 15.1 Overview
Model Context Protocol integration.

### 15.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| MCP-001 | MCP Server | Expose Fusion tools via MCP | 🔨 Build | All |
| MCP-002 | MCP Client | Connect to external servers | ✅ Built | All |
| MCP-003 | Tool Discovery | Dynamic tool listing | 🔨 Build | Claude |
| MCP-004 | Programmatic Calling | Invoke tools from code | 🔨 Build | Claude |
| MCP-005 | Tool-use Examples | Usage patterns | 🔨 Build | Claude |
| MCP-006 | External Bridges | APIs, databases, CI/CD | 🔨 Build | Verdent |

---

## Chapter 16: Rules & Memory System

### 16.1 Overview
Configuration and memory system.

### 16.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| RULES-001 | AGENTS.md | Project-level instructions | ✅ Partial | All |
| RULES-002 | FUSION.md | Global preferences | 🔨 Build | Verdent |
| RULES-003 | SOUL.md | Persona/boundaries | 🔨 Build | Clawdbot |
| RULES-004 | TOOLS.md | Tool conventions | 🔨 Build | Clawdbot |
| RULES-005 | BOOTSTRAP.md | First-run ritual | 🔨 Build | Clawdbot |
| RULES-006 | IDENTITY.md | Name/avatar | 🔨 Build | Clawdbot |
| RULES-007 | USER.md | User preferences | 🔨 Build | Clawdbot |
| RULES-008 | Skills (SKILL.md) | Custom slash commands | 🔨 Build | Claude |
| RULES-009 | Hooks | Pre/Post tool events | 🔨 Build | Claude |
| RULES-010 | Rule Precedence | AGENTS > Global > Default | 🔨 Build | Verdent |
| RULES-011 | Memory Consolidation | Automatic cleanup | ✅ Built | Extension |
| RULES-012 | Memory Search | Semantic retrieval | ✅ Built | Extension |

---

## Chapter 17: Execution Modes & Controls

### 17.1 Overview
Execution mode control.

### 17.2 Feature Matrix

| ID | Feature | Description | Status | Source |
|----|---------|-------------|--------|--------|
| MODE-001 | Plan Mode | Read/analyze only | 🔨 Build | Verdent |
| MODE-002 | Agent Mode | Full capability | ✅ Built | Verdent |
| MODE-003 | Planning vs Fast | Deep vs direct | 🔨 Build | Antigravity |
| MODE-004 | Reasoning Effort | Low/medium/high | 🔨 Build | Codex |
| MODE-005 | Model Selection | Switch models | ✅ Built | All |
| MODE-006 | Cloud vs Local | Remote or local | 🔨 Build | Codex |
| MODE-007 | Artifacts System | Rich outputs | 🔨 Build | Antigravity |
| MODE-008 | Review Policy | Always/Agent/Never | 🔨 Build | Antigravity |
| MODE-009 | Context Tracking | Session management | ✅ Built | Extension |
| MODE-010 | Timeout Controls | Execution limits | 🔨 Build | Extension |

---

## Chapter 18: API Layer

### 18.1 Overview
API endpoints for all capabilities.

### 18.2 Existing Endpoints

| Endpoint | Method | Status | Purpose |
|----------|--------|--------|---------|
| `/automation/v1/execute` | POST | ✅ Built | Trigger workflow |
| `/automation/v1/jobs/{id}/events` | POST | ✅ Built | Receive callbacks |
| `/automation/v1/approvals` | POST | ✅ Built | Request approval |
| `/automation/v1/approvals/{id}` | POST | ✅ Built | Decide approval |
| `/tools_batch` | POST | ✅ Built | Batch tool execution |
| `/message` | POST | ✅ Built | Send chat message |
| `/chat/create` | POST | ✅ Built | Create new chat |

### 18.3 New Endpoints To Build

| Endpoint | Method | Priority | Purpose |
|----------|--------|----------|---------|
| `/tools/v1/file_read` | POST | HIGH | Read file |
| `/tools/v1/file_edit` | POST | HIGH | Edit file |
| `/tools/v1/file_write` | POST | HIGH | Write file |
| `/tools/v1/browser/*` | POST | HIGH | Browser control |
| `/tools/v1/verify/*` | POST | HIGH | Verification |
| `/messaging/v1/*` | POST | MEDIUM | Multi-channel |
| `/deploy/v1/*` | POST | MEDIUM | Deployment |
| `/ui/v1/generate` | POST | MEDIUM | UI generation |

---

*[Continued in HANDOFF_v2_Implementation_Plan.md]*
