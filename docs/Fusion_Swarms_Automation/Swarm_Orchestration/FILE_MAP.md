# Swarm Orchestration File Map

Every file created or modified as part of the swarm orchestration implementation.

## Phase 10 Changes (Hardening)

| File | Change |
|------|--------|
| `python/swarms/review.py` | Clarified worker escalation dispatch with explicit if/else |
| `python/swarms/planner.py` | Updated `_pick_provider_model` return type docstring |
| `python/swarms/storage.py` | Full rewrite: JSON disk persistence in `tmp/swarms/`, lazy-load, write-through |
| `python/swarms/models.py` | Added `SwarmExecution.from_dict()` classmethod |
| `python/swarms/config.py` | Added `EXECUTION_TIMEOUT` (default 600s, env `SWARM_EXECUTION_TIMEOUT`) |
| `python/swarms/executor.py` | Added execution timeout, step timeout via `asyncio.wait_for`, cancellation propagation, `_cancel_remaining()` |
| `python/api/swarms_v1.py` | Added `GET /swarms/v1/health` endpoint with component checks |
| `docs/.../Swarm_Orchestration/HARDENING.md` | Phase 10 documentation |

---

## Files Created (20)

### Core Models & Storage
| File | Purpose |
|------|---------|
| `python/swarms/__init__.py` | Package init, exports all public classes |
| `python/swarms/models.py` | WorkerType, WorkerMode, StepStatus, PlanStatus enums; SwarmStep, SwarmPlan, SwarmExecution dataclasses |
| `python/swarms/storage.py` | Thread-safe singleton SwarmStorage with in-memory dicts |
| `python/swarms/config.py` | Configuration constants, worker availability checks, model discovery |

### Workers
| File | Purpose |
|------|---------|
| `python/swarms/workers/__init__.py` | Exports all worker classes |
| `python/swarms/workers/claude_worker.py` | ClaudeWorker - uses call_llm with utility model |
| `python/swarms/workers/ollama_worker.py` | OllamaWorker - HTTP calls to Ollama API |
| `python/swarms/workers/gemini_worker.py` | GeminiWorker - runs Gemini CLI as subprocess |
| `python/swarms/workers/opencode_worker.py` | OpenCodeWorker - runs OpenCode CLI as subprocess |
| `python/swarms/workers/provider_worker.py` | ProviderWorker - universal adapter for 30+ LLM providers |

### Planner, Executor, Reviewer
| File | Purpose |
|------|---------|
| `python/swarms/planner.py` | SwarmPlanner - decomposes tasks into steps, selects workers/models |
| `python/swarms/executor.py` | SwarmExecutor - runs steps, dispatches to workers, retries, emits events |
| `python/swarms/review.py` | SwarmReviewer - Claude reviews outputs, creates fix steps |

### MCP Tools
| File | Purpose |
|------|---------|
| `python/mcp_hub/ollama_mcp_server.py` | ollama_list and ollama_call MCP tools, registered in Hub |
| `python/mcp_hub/provider_mcp_bridge.py` | Auto-discovers all providers, registers universal + per-provider MCP tools |

### Agent Tools
| File | Purpose |
|------|---------|
| `python/tools/swarm_orchestrate.py` | SwarmOrchestrate Tool class - agent delegates tasks to swarm |
| `python/tools/swarm_status.py` | SwarmStatus Tool class - agent queries execution status |

### API Routes
| File | Purpose |
|------|---------|
| `python/api/swarms_v1.py` | REST endpoints: plans CRUD, execute, executions, workers |
| `python/api/provider_mcp_v1.py` | REST endpoints: provider list, models, call, health |

### WebUI
| File | Purpose |
|------|---------|
| `webui/components/swarms/swarms-dashboard.html` | Dashboard HTML with stats, plan form, tabs, execution viewer |
| `webui/components/swarms/swarms-store.js` | Alpine.js store with state, API calls, WebSocket listener |

### Prompt Files
| File | Purpose |
|------|---------|
| `prompts/agent.system.tool.swarm_orchestrate.md` | Tool description for agent system prompt |
| `prompts/agent.system.tool.swarm_status.md` | Tool description for agent system prompt |

## Files Modified (11)

| File | Change |
|------|--------|
| `initialize.py` | Added `initialize_swarm_mcp()` function that registers Ollama MCP, provider bridge MCP, and inits SwarmStorage |
| `run_ui.py` | Added `initialize.initialize_swarm_mcp()` call in `init_a0()` startup sequence |
| `python/api/socket_io.py` | Added `join_swarm` / `leave_swarm` SocketIO event handlers |
| `webui/index.html` | Added `<template x-if>` for swarms dashboard in Automation section |
| `webui/js/dashboard-nav-store.js` | Added `swarms` page entry (icon: hive, group: auto) and component path mapping |
| `webui/components/sidebar/dashboard-nav.html` | Added Swarms nav item in Automation dropdown |
| `prompts/agent.system.tools.py` | Added swarm tool .md files to `essential_tools` list |
| `python/swarms/models.py` | Added `WorkerType.PROVIDER = "provider"` enum value |
| `python/swarms/executor.py` | Added ProviderWorker to dispatch map |
| `python/swarms/planner.py` | Added provider model selection with `_pick_provider_model()` |
| `python/api/swarms_v1.py` | Updated workers endpoint to include all LLM providers |

## Directory Tree

```
python/
  swarms/
    __init__.py
    models.py
    storage.py
    config.py
    planner.py
    executor.py
    review.py
    workers/
      __init__.py
      claude_worker.py
      ollama_worker.py
      gemini_worker.py
      opencode_worker.py
      provider_worker.py
  mcp_hub/
    ollama_mcp_server.py      (new)
    provider_mcp_bridge.py    (new)
  tools/
    swarm_orchestrate.py      (new)
    swarm_status.py           (new)
  api/
    swarms_v1.py              (new)
    provider_mcp_v1.py        (new)
    socket_io.py              (modified)
webui/
  components/
    swarms/
      swarms-dashboard.html   (new)
      swarms-store.js         (new)
    sidebar/
      dashboard-nav.html      (modified)
  js/
    dashboard-nav-store.js    (modified)
  index.html                  (modified)
prompts/
  agent.system.tools.py                    (modified)
  agent.system.tool.swarm_orchestrate.md   (new)
  agent.system.tool.swarm_status.md        (new)
initialize.py                              (modified)
run_ui.py                                  (modified)
```
