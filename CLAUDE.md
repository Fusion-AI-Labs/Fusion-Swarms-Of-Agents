# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Fusion Swarms Of Agents (v3.2) — a multi-agent autonomous framework. Python/Flask backend with vanilla JS frontend. Agents use LiteLLM to route across 15+ LLM providers, with FAISS vector memory, browser automation (Playwright/browser-use), voice (Whisper STT + Kokoro TTS), and MCP protocol support.

## Running the Server

```bash
python run_ui.py                    # Main server on localhost:9009
python server_failsafe.py           # Independent watchdog daemon (auto-restarts server)
```

The server binds to the port from `WEB_UI_PORT` env var (default 9009). Host from `WEB_UI_HOST` env var (default `localhost`).

## Running Tests

```bash
python -m pytest tests/                          # All tests
python -m pytest tests/test_integration.py       # Single test file
python -m pytest tests/test_book_dedup.py -v     # Verbose single test
```

No test framework is in requirements.txt; install pytest separately if needed.

## Environment Setup

Configuration lives in `.env`. Key variables: API keys for providers (OpenAI, Anthropic, Moonshot, xAI, etc.), model selections for chat/utility/browser/embedding, `OLLAMA_HOST`, `WEB_UI_PORT`, `WEB_UI_HOST`.

Agent settings are loaded via `python/helpers/settings.py` and `python/helpers/dotenv.py`. The `initialize.py` module reads settings and constructs `AgentConfig` with four model configs: `chat_model`, `utility_model`, `embeddings_model`, `browser_model`.

## Architecture

### Startup Flow

1. `run_ui.py` → Flask app + Flask-SocketIO
2. Loads API handlers from `python/api/*.py` via `load_classes_from_folder()` (auto-discovery, alphabetical)
3. Registers v1 route modules from `python/api/*_v1.py` (any `register_*_routes(app)` function)
4. Mounts `/mcp` and `/a2a` as ASGI middleware
5. `init_a0()` → initializes agent contexts, MCP, swarm MCP tools, job loop, CLI monitor daemon

### Core Files

- **`agent.py`** — `AgentContext` (manages agent state, contexts dict) and main agent loop. Patches `nest_asyncio` + Python 3.14 compatibility shims for `sniffio` and `asyncio.timeouts`.
- **`models.py`** — `ModelConfig` and `ModelType` (CHAT/EMBEDDING). Wraps LiteLLM `completion`/`acompletion`/`embedding`. `NullEmbeddings` fallback returns zero vectors. Disables LiteLLM telemetry and verbose logging.
- **`initialize.py`** — `initialize_agent()` reads settings, creates four `ModelConfig` instances, builds `AgentConfig`. `initialize_chats()`, `initialize_mcp()`, `initialize_swarm_mcp()`, `initialize_job_loop()`.
- **`server_failsafe.py`** — Standalone daemon (stdlib only, no project imports). Pings `localhost:9009` every 30s, auto-restarts on 3 failures, validates syntax of critical files before startup, git-stashes broken changes as last resort.

### API Routing

Two patterns coexist:

1. **Class-based**: Files in `python/api/` with classes extending `ApiHandler`. Auto-discovered by `load_classes_from_folder("python/api", "*.py", ApiHandler)`. Route name = module filename. Default method: POST.
2. **Function-based v1**: Files matching `python/api/*_v1.py` with `register_*_routes(app)` functions. Registered via `_register_v1_routes()`.

`ApiHandler` subclasses control auth, CSRF, API key requirements, and HTTP methods via class methods (`requires_auth`, `requires_csrf`, `get_methods`, etc.).

### Extension System

Hook-based architecture in `python/extensions/`. Each subdirectory is a lifecycle hook point. Extensions are Python files containing a class that extends `Extension` (from `python/helpers/extension.py`), implementing `async execute(self, loop_data, **kwargs)`.

Hook points (in approximate execution order):
- `agent_init/` → `system_prompt/` → `message_loop_start/` → `message_loop_prompts_before/` → `message_loop_prompts_after/`
- `before_main_llm_call/` → `reasoning_stream/` → `reasoning_stream_chunk/` → `reasoning_stream_end/`
- `response_stream/` → `response_stream_chunk/` → `response_stream_end/`
- `tool_execute_before/` → `tool_execute_after/`
- `hist_add_before/` → `hist_add_tool_result/`
- `monologue_start/` → `monologue_end/` → `message_loop_end/`
- `error_format/`, `banners/`, `god_model/`, `user_message_ui/`, `util_model_call_before/`

Files are loaded alphabetically within each hook directory. Prefix with `_NN_` (e.g., `_73_cli_monitor_inject.py`) to control ordering.

### Agent Tools

Located in `python/tools/`. Each tool is a class loaded via `load_classes_from_folder`. Tools include: code execution, browser automation, web search, memory save/delete/forget, file operations, agent-to-agent chat, subordinate spawning, swarm orchestration, notifications.

### Provider System

`python/providers/` contains adapters for 15+ LLM providers (Google, Anthropic, OpenAI, AWS Bedrock, xAI, etc.). `python/helpers/model_router.py` handles routing. `python/helpers/providers.py` manages provider configuration.

### Memory & Knowledge

FAISS-based vector store in `memory/`. `python/helpers/vector_store.py` manages indexing. Embeddings via `sentence-transformers`. Knowledge imports processed by `unstructured`.

### CLI Monitor

`python/cli_monitor/daemon.py` — monitoring daemon that tracks API usage, provider performance, error rates. Injects advice into agent prompts via the `_73_cli_monitor_inject.py` extension. Also includes `server_guard.py`, `api_monitor_agent.py`, `llm_dispatch.py`, `provider_ranker.py`.

### Web UI

`webui/` — vanilla JS single-page app. `index.html` is the SPA shell, `index.js` is the orchestrator. 40+ component directories under `webui/components/`. Communication with backend via WebSocket (Flask-SocketIO). No build step — served directly as static files.

### Swarm System

`python/swarms/` — multi-agent task orchestration with `planner.py`, `executor.py`, `review.py`, `storage.py`, and worker implementations in `workers/`.

## Important Patterns

- **MKL/FAISS threading**: `run_ui.py` sets `MKL_THREADING_LAYER=GNU` and `MKL_NUM_THREADS=2` to prevent segfaults.
- **LiteLLM config**: `litellm.modify_params = True`, `litellm.telemetry = False`, `litellm.drop_params = True` set globally in `models.py`.
- **Agent numbering**: Main agent is `agent.number == 0`. Extensions check this to only inject for the root agent.
- **Settings flow**: `.env` → `dotenv.py` → `settings.py` → `initialize.py` → `AgentConfig` → `agent.py`.
- **Auto-discovery**: Both API handlers and extensions use filename-sorted auto-discovery. Naming/prefixing controls load order.

## Build Rules

- **No npm/npx/pnpm** — use Yarn for any Node/JS tooling.
- **Rust projects** use Cargo.
- Frontend has no build step (vanilla JS served as static files).
