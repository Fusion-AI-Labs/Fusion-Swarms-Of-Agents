# Codebase Key Files Map

## Core Files (DANGER — modify with extreme care)

| File | Purpose | Risk Level |
|------|---------|------------|
| `agent.py` | Main agent class, message loop, tool execution | HIGH — breaks everything |
| `models.py` | LLM provider routing, model loading, CUDA setup | HIGH — breaks all AI calls |
| `python/helpers/settings.py` | All configuration defaults and settings | MEDIUM — can break defaults |
| `python/helpers/memory.py` | FAISS memory database, embedding, search | HIGH — breaks memory system |
| `python/helpers/log.py` | Logging and UI streaming | MEDIUM — breaks UI output |
| `python/helpers/mcp_server.py` | MCP server management | MEDIUM — breaks MCP tools |
| `run_ui.py` | Web UI entry point | LOW — just startup |
| `webui/index.js` | Web UI backend (Express server) | MEDIUM — breaks web interface |

## Extension Pipeline Directories

Extensions run in numbered order (lower = earlier). Each directory is a hook point:

| Directory | When It Runs |
|-----------|-------------|
| `python/extensions/agent_init/` | Once when agent starts |
| `python/extensions/message_loop_start/` | Start of each message loop iteration |
| `python/extensions/message_loop_prompts_after/` | After system prompts assembled, before LLM call |
| `python/extensions/message_loop_end/` | After LLM response received |
| `python/extensions/monologue_start/` | When agent begins internal monologue |
| `python/extensions/tool_execute_after/` | After any tool execution |

## Key Extension Files

| File | Purpose |
|------|---------|
| `_50_recall_memories.py` | Starts async FAISS search for relevant memories |
| `_51_recall_solutions.py` | Searches solutions area (currently commented out in wait) |
| `_70_include_agent_info.py` | Adds agent number/profile to prompt |
| `_72_identity_context.py` | Always-on identity reminder (supervisor role, memory, rules) |
| `_75_include_project_extras.py` | Project-specific prompt extras |
| `_80_supervisor_directive.py` | GOD agents supervisor behavior rules |
| `_91_recall_wait.py` | Waits for async memory recall to complete |
| `_15_agents_network_init.py` | Initializes GOD agents network connection on startup |

## Memory System Files

| Path | Purpose |
|------|---------|
| `memory/default/index.faiss` | FAISS vector index (binary) |
| `memory/default/index.pkl` | FAISS metadata pickle |
| `memory/default/knowledge_import.json` | Tracks which knowledge files are imported (checksums) |
| `knowledge/custom/main/*.md` | General knowledge files — auto-imported to MAIN area |
| `knowledge/custom/solutions/*.md` | Error→fix patterns — auto-imported to SOLUTIONS area |
| `knowledge/custom/fragments/*.md` | Conversation fragments — auto-imported to FRAGMENTS area |
| `knowledge/custom/instruments/*.md` | Tool/instrument definitions |

## Known Gotchas

### Python Environment
- **Broken pip shebang**: The `.venv/` was created on a different mount path. Always use `.venv/bin/python -m pip` instead of `.venv/bin/pip`
- **numpy must be <2**: `unstructured 0.16.23` and `numba 0.63.1` both require `numpy<2`. Do NOT upgrade numpy
- **No faiss-gpu**: `faiss-gpu` / `faiss-gpu-cu12` requires `numpy>=2`, which conflicts. Keep `faiss-cpu`
- **CUDA works**: PyTorch 2.10.0+cu128 is installed and working. `models.py` auto-detects CUDA for sentence-transformers

### Docker / GOD Agents
- **DB must start first**: Always `docker compose up -d db`, wait 5s, then `docker compose restart app`
- **Duplicate key errors**: If you see "duplicate key value violates unique constraint", the agent/task already exists — query first, don't re-create
- **Port 5433**: GOD agents postgres is on 5433 (not default 5432) to avoid conflicts

### Web UI / API
- **CSRF tokens**: The web UI requires CSRF tokens. Get one from `GET /csrf_token` before POST requests from browser
- **No aiohttp**: Do not use aiohttp for HTTP requests. Use the built-in tools or `httpx`

### Extensions
- **Numbering matters**: Extensions run in order by filename number. Don't reuse numbers
- **`extras_persistent` vs `extras_temporary`**: Persistent survives across iterations; temporary is cleared each loop
- **Agent 0 only**: Some extensions (supervisor, identity) only run for agent 0 (`self.agent.number != 0: return`)
