# Codebase Key Files Map

Updated 2026-02-07. This map covers all critical files and their purposes.

## Core Files (DANGER — modify with extreme care)

| File | Purpose | Risk Level |
|------|---------|------------|
| `agent.py` | Main agent class, message loop, tool execution, nest_asyncio patches | HIGH — breaks everything |
| `models.py` | LLM provider routing via LiteLLM, model loading, CUDA setup, NullEmbeddings fallback | HIGH — breaks all AI calls |
| `initialize.py` | Agent initialization: 4 ModelConfig instances, MCP, swarm MCP, job loop | HIGH — breaks startup |
| `run_ui.py` | Flask app + SocketIO entry point, MKL threading, ASGI middleware (/mcp, /a2a) | MEDIUM — breaks server |
| `server_failsafe.py` | Standalone watchdog daemon (stdlib only), pings every 30s, auto-restarts | LOW — independent daemon |
| `python/helpers/settings.py` | All configuration defaults and settings | MEDIUM — can break defaults |
| `python/helpers/memory.py` | FAISS memory database, embedding, search, 4 memory areas | HIGH — breaks memory system |
| `python/helpers/log.py` | Logging and UI streaming | MEDIUM — breaks UI output |
| `python/helpers/mcp_server.py` | MCP server management | MEDIUM — breaks MCP tools |
| `python/helpers/vector_store.py` | Enhanced vector store with FAISS/InMemory backends, hybrid search, BM25 | HIGH — breaks search |
| `python/helpers/knowledge_import.py` | Knowledge file loader with change detection, auto-chunking | MEDIUM — breaks knowledge |
| `python/helpers/model_router.py` | Model routing logic | HIGH — breaks provider selection |
| `python/helpers/providers.py` | Provider configuration management | HIGH — breaks providers |
| `python/helpers/kokoro_tts.py` | Kokoro TTS engine, 22+ voice profiles | LOW — only affects speech |

## CLI Monitor & Self-Healing Infrastructure

| File | Purpose | Risk Level |
|------|---------|------------|
| `python/cli_monitor/__init__.py` | Module header: "Self-Healing Agent Infrastructure" | LOW |
| `python/cli_monitor/daemon.py` | CLIMonitorDaemon singleton — main monitoring loop, error detection, auto-fix | HIGH — breaks self-healing |
| `python/cli_monitor/book.py` | Book class — persistent JSON store + auto-generated Markdown book | LOW — documentation only |
| `python/cli_monitor/error_detector.py` | ErrorDetector + ErrorReport — severity classification, pattern-based fix suggestions | MEDIUM |
| `python/cli_monitor/traffic_monitor.py` | TrafficMonitor — ring buffer events, aggregated stats, anomaly detection | LOW |
| `python/cli_monitor/provider_ranker.py` | Provider performance ranking | LOW |
| `python/cli_monitor/anti_gaming.py` | Detects suspicious agent behavior patterns | LOW |
| `python/cli_monitor/server_guard.py` | Server health watchdog | MEDIUM |
| `python/cli_monitor/api_monitor_agent.py` | API usage and health monitoring | LOW |
| `python/cli_monitor/llm_dispatch.py` | Intelligent LLM routing for automated fixes | MEDIUM |
| `python/cli_monitor/tool_bridge.py` | Tool execution bridge | LOW |

## GenUI System

| File | Purpose | Risk Level |
|------|---------|------------|
| `python/genui/__init__.py` | Module marker | LOW |
| `python/genui/llm_bridge.py` | LLM bridge for UI component selection (11 categories) | MEDIUM |
| `python/tools/genui_dashboard.py` | GenUIDashboard agent tool | LOW |
| `python/api/genui_v1.py` | GenUI REST API routes | LOW |
| `rust_core/src/genui/` | Rust GenUI engine (7 files: api, components, content_analyzer, layout_engine, protocol, validator) | MEDIUM |

## Voice/Speech System

| File | Purpose | Risk Level |
|------|---------|------------|
| `python/voice/__init__.py` | Voice module | LOW |
| `python/voice/tts.py` | TTS orchestration | MEDIUM |
| `python/voice/stt.py` | STT orchestration | MEDIUM |
| `python/voice/wake_word.py` | Wake word detection | LOW |
| `python/voice/webrtc.py` | WebRTC real-time audio | LOW |
| `python/voice/providers/` | 30 speech provider adapters (TTS + STT) | LOW |
| `python/api/voice_v1.py` | Voice REST API routes | LOW |
| `python/api/speech_providers_v1.py` | Speech provider REST API routes | LOW |

## Extension Pipeline Directories

Extensions run in numbered order (lower = earlier). Each directory is a hook point:

| Directory | When It Runs | Extensions |
|-----------|-------------|------------|
| `agent_init/` | Once when agent starts | InitialMessage, LoadProfileSettings, StartSupervisors, StartCLIMonitor |
| `system_prompt/` | Building system prompt | SystemPrompt, BehaviourPrompt |
| `message_loop_start/` | Start of each message loop | IterationNo, RegisterLateRoutes |
| `message_loop_prompts_before/` | Before prompts assembled | OrganizeHistoryWait |
| `message_loop_prompts_after/` | After prompts, before LLM call | RecallMemories, DateTime, AgentInfo, IdentityContext, CLIMonitorInject, ProjectExtras, GenUIContext, SupervisorDirective, RecallWait |
| `before_main_llm_call/` | Before LLM API call | LogForStream |
| `reasoning_stream/` | During reasoning | LogFromStream |
| `reasoning_stream_chunk/` | Each reasoning chunk | MaskReasoningStreamChunk |
| `reasoning_stream_end/` | Reasoning complete | MaskReasoningStreamEnd |
| `response_stream/` | During response | LogFromStream, ReplaceIncludeAlias, LiveResponse |
| `response_stream_chunk/` | Each response chunk | MaskResponseStreamChunk |
| `response_stream_end/` | Response complete | MaskResponseStreamEnd |
| `tool_execute_before/` | Before tool runs | ReplaceLastToolOutput, UnmaskToolSecrets |
| `tool_execute_after/` | After tool runs | MaskToolSecrets, SupervisorTrackTools, CLIMonitorFeed |
| `hist_add_before/` | Before history add | MaskHistoryContent |
| `hist_add_tool_result/` | After tool result in history | SaveToolCallFile |
| `monologue_start/` | Agent begins thinking | RustSession, MemoryInit, AgentsNetworkInit, RenameChat |
| `monologue_end/` | Agent done thinking | MemorizeFragments, MemorizeSolutions, WaitingForInputMsg |
| `message_loop_end/` | End of loop iteration | RustSessionComplete, OrganizeHistory, LearnFromErrors, SupervisorCheck, SaveChat |
| `error_format/` | Error formatting | MaskErrorSecrets |
| `banners/` | Banner checks | UnsecuredConnectionCheck, MissingApiKeyCheck |
| `user_message_ui/` | User message display | UpdateCheck |
| `util_model_call_before/` | Before utility model calls | MaskToolSecrets |

## Memory System Files

| Path | Purpose |
|------|---------|
| `memory/default/index.faiss` | FAISS vector index (binary) |
| `memory/default/index.pkl` | FAISS metadata pickle |
| `memory/default/knowledge_import.json` | Tracks imported files (checksums, document IDs) |
| `memory/default/embedding.json` | Embedding model metadata |
| `memory/embeddings/` | Cached embedding model files |
| `knowledge/custom/main/*.md` | General knowledge — auto-imported to MAIN area |
| `knowledge/custom/solutions/*.md` | Error→fix patterns — auto-imported to SOLUTIONS area |
| `knowledge/custom/fragments/*.md` | Conversation fragments — auto-imported to FRAGMENTS area |
| `knowledge/custom/instruments/*.md` | Tool/instrument definitions — auto-imported to INSTRUMENTS area |
| `knowledge/default/main/about/` | Default knowledge (installation.md, github_readme.md) |

## Rust Core Files

| Path | Purpose |
|------|---------|
| `rust_core/src/main.rs` | Binary entry point |
| `rust_core/src/lib.rs` | Library root |
| `rust_core/src/websocket/` | WebSocket server for Python bridge |
| `rust_core/src/file_ops/` | File read/write/edit operations |
| `rust_core/src/genui/` | GenUI engine (7 files) |
| `rust_core/src/memory/` | Memory system (9 files: api, context, db, models, search, settings, store, timeline) |
| `rust_core/src/process/` | Process manager |
| `rust_core/src/bin/` | Binaries: browser_search, image_hunt, visual_search |
| `rust_core/src/creative/` | Creative domain module |
| `rust_core/src/education/` | Education domain module |
| `rust_core/src/healthcare/` | Healthcare domain module |
| `rust_core/src/law/` | Legal domain module |
| `rust_core/src/predictive/` | Predictive analytics module |
| `rust_core/src/psychological/` | Psychological analysis module |
| `rust_core/src/scraping/` | Web scraping module |

## Known Gotchas

### Python Environment
- **Broken pip shebang**: The `.venv/` was created on a different mount path. Always use `.venv/bin/python -m pip` instead of `.venv/bin/pip`
- **numpy must be <2**: `unstructured 0.16.23` and `numba 0.63.1` both require `numpy<2`. Do NOT upgrade numpy
- **No faiss-gpu**: `faiss-gpu` / `faiss-gpu-cu12` requires `numpy>=2`, which conflicts. Keep `faiss-cpu`
- **CUDA works**: PyTorch 2.10.0+cu128 is installed and working. `models.py` auto-detects CUDA for sentence-transformers
- **Python 3.14 shims**: `agent.py` patches `sniffio` and `asyncio.timeouts` for Python 3.14 compatibility

### Docker / GOD Agents
- **DB must start first**: Always `docker compose up -d db`, wait 5s, then `docker compose restart app`
- **Duplicate key errors**: If you see "duplicate key value violates unique constraint", the agent/task already exists — query first, don't re-create
- **Port 5433**: GOD agents postgres is on 5433 (not default 5432) to avoid conflicts

### Web UI / API
- **CSRF tokens**: The web UI requires CSRF tokens. Get one from `GET /csrf_token` before POST requests from browser
- **Port 9009**: Default server port is 9009 (not 3000). Configured via `WEB_UI_PORT` env var
- **Module loading**: `index.js` orchestrates component loading. Careful with `?v=` cache-busting parameters

### Extensions
- **Numbering matters**: Extensions run in order by filename number. Don't reuse numbers
- **`extras_persistent` vs `extras_temporary`**: Persistent survives across iterations; temporary is cleared each loop
- **Agent 0 only**: Some extensions (supervisor, identity, CLI monitor) only run for agent 0 (`self.agent.number != 0: return`)
