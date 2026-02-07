# GenUI System & WebUI Components — Complete Knowledge

This document describes the GenUI dynamic UI generation system and all WebUI components. Updated 2026-02-07.

## GenUI System

### Overview
GenUI is an LLM-driven dynamic UI generation system that creates contextual dashboard components based on content analysis. It operates across Python, Rust, and JavaScript layers.

### Architecture

#### Python Layer
- **`python/genui/__init__.py`** — Module marker
- **`python/genui/llm_bridge.py`** — LLM bridge for UI component selection
  - `COMPONENT_CATALOG_SUMMARY` — 11 component categories (news, media, data, lists, resources, people, summary, comparison, instructional, layout, tags)
  - `SURFACE_PROMPT` — JSON-based UI component selection logic
  - Uses the agent's LLM to analyze content and select appropriate UI components

#### Rust Layer (`rust_core/src/genui/`)
- **`mod.rs`** — Module root
- **`api.rs`** — REST API endpoints for GenUI operations
- **`components.rs`** — Component catalog definitions (all UI component types)
- **`content_analyzer.rs`** — Analyzes content to determine best component type
- **`layout_engine.rs`** — Computes layout (positioning, sizing, responsive breakpoints)
- **`protocol.rs`** — Protocol definitions for Python↔Rust communication
- **`validator.rs`** — Validates generated UI structures before rendering

#### Agent Tool
- **`python/tools/genui_dashboard.py`** (GenUIDashboard) — Agent tool for generating dynamic dashboard content
- Allows the agent to create rich, contextual UI components on-the-fly

#### Extension Integration
- **`python/extensions/message_loop_prompts_after/_76_genui_context.py`** (GenUIContextInject) — Injects GenUI context into agent prompts so the agent knows what UI components are available

#### API Routes
- **`python/api/genui_v1.py`** — REST endpoints for GenUI operations

#### WebUI
- **`webui/components/genui/`** — Frontend rendering of generated UI components

### Component Categories (11)
1. **News** — Article cards, news feeds, headlines
2. **Media** — Image galleries, video players, audio players
3. **Data** — Tables, charts, metrics dashboards
4. **Lists** — Ordered/unordered lists, checklists, timelines
5. **Resources** — Link collections, file browsers, downloads
6. **People** — Profile cards, team grids, org charts
7. **Summary** — Overview cards, stat summaries, KPI displays
8. **Comparison** — Side-by-side views, diff displays, matrices
9. **Instructional** — Step-by-step guides, tutorials, code walkthroughs
10. **Layout** — Grid layouts, card decks, masonry grids
11. **Tags** — Tag clouds, category badges, label systems

## WebUI Components (38 Directories)

### Core Components
| Directory | Purpose |
|-----------|---------|
| `chat/` | Main chat interface (input, messages, top section) |
| `messages/` | Message rendering, process groups, streaming display |
| `sidebar/` | Left navigation sidebar + right sidebar |
| `welcome/` | Welcome/landing screen |

### Dashboard Components
| Directory | Purpose |
|-----------|---------|
| `dashboard/` | Main dashboard framework |
| `agents/` | Agent management dashboard |
| `memory/` | Memory analytics and management |
| `providers/` | LLM provider status and configuration |
| `security/` | Security policies dashboard |
| `settings/` | System settings (CLI, agents, providers, security) |
| `swarms/` | Swarm orchestration dashboard |

### Tool Dashboards
| Directory | Purpose |
|-----------|---------|
| `batch/` | Batch job management |
| `deployment/` | Deployment management |
| `evaluation/` | Model evaluation and benchmarks |
| `image-gen/` | Image generation interface |
| `mcp/` | MCP server management |
| `notifications/` | Notification center |
| `prompts/` | Prompt template editor |
| `tools/` | Tool invocation interface |
| `workflows/` | Workflow builder and execution |

### Security Tool Dashboards
| Directory | Purpose |
|-----------|---------|
| `blackarch/` | BlackArch Linux tools (2,850+) |
| `kali/` | Kali Linux tools integration |

### Specialized Components
| Directory | Purpose |
|-----------|---------|
| `genui/` | GenUI dynamic component rendering |
| `meter/` | Usage metering and cost display |
| `voice/` | Voice interface controls |
| `chat-archive/` | Chat history and archive |
| `live-preview/` | Live code/content preview |
| `stitch/` | Stitch UI generation |
| `tiers/` | Tier/quota management display |
| `training/` | Agent training interface |

### UI Framework Components
| Directory | Purpose |
|-----------|---------|
| `custom/` | Custom reusable components |
| `dropdown/` | Dropdown menus |
| `modals/` | Modal dialogs |
| `tooltips/` | Tooltip displays |
| `theme-customizer/` | Theme customization panel |
| `ui-gen/` | UI generation utilities |
| `_examples/` | Component examples/documentation |
| `messaging/` | Inter-component messaging |
| `projects/` | Project management |

## WebUI Technology Stack
- **Framework**: Alpine.js (reactive data binding, no build step)
- **Stores**: 56+ Alpine.js stores for state management
- **Transport**: Socket.IO for real-time backend communication
- **Styling**: CSS with CSS variables, KDE-style window manager
- **Themes**: desktop-pro-theme.css (dp-*) primary, fusion-plasma-theme.css (fp-*) legacy
- **Icons**: Material Symbols Outlined
- **Markdown**: Marked.js for response rendering
- **Syntax Highlighting**: Neon highlight (custom, lazy-loaded)
- **No build step**: All files served directly as static assets

## Key WebUI Files
| File | Purpose |
|------|---------|
| `webui/index.html` | SPA shell |
| `webui/index.js` | Module orchestrator (component loading, routing) |
| `webui/js/messages.js` | Message rendering (markdown, syntax highlighting, KVP formatting) |
| `webui/js/components.js` | Component registration and loading |
| `webui/js/dashboard-nav-store.js` | Dashboard navigation state |
| `webui/css/messages.css` | Message styling |
| `webui/css/infra-pages.css` | Infrastructure page styling |
