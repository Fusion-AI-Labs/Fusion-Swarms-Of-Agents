# BOOK 4: Setup & Configuration Guide
## Installation, Configuration & Deployment for Fusion Swarms Of Agents

**Compiled:** 2026-02-04
**Source System:** Fusion Swarms Of Agents (master branch)

---

### Table of Contents

- [Chapter 1: Prerequisites](#chapter-1-prerequisites)
  - [1.1 System Requirements](#11-system-requirements)
  - [1.2 Python Environment](#12-python-environment)
  - [1.3 Docker Requirements](#13-docker-requirements)
  - [1.4 Additional Toolchain](#14-additional-toolchain)
  - [1.5 GPU Support](#15-gpu-support)
- [Chapter 2: Installation](#chapter-2-installation)
  - [2.1 Docker-Based Installation (Recommended)](#21-docker-based-installation-recommended)
  - [2.2 Local Python Installation (Legacy)](#22-local-python-installation-legacy)
  - [2.3 Python Dependencies](#23-python-dependencies)
  - [2.4 Post-Installation Verification](#24-post-installation-verification)
- [Chapter 3: Environment Configuration](#chapter-3-environment-configuration)
  - [3.1 The .env File](#31-the-env-file)
  - [3.2 Settings System and FS_SET_ Prefix](#32-settings-system-and-fs_set_-prefix)
  - [3.3 API Keys Configuration](#33-api-keys-configuration)
  - [3.4 Model Configuration](#34-model-configuration)
  - [3.5 Memory Configuration](#35-memory-configuration)
  - [3.6 MCP Server Configuration](#36-mcp-server-configuration)
  - [3.7 LiteLLM Global Configuration](#37-litellm-global-configuration)
- [Chapter 4: Docker Setup](#chapter-4-docker-setup)
  - [4.1 Main Application Docker Compose](#41-main-application-docker-compose)
  - [4.2 Dockerfile Structure](#42-dockerfile-structure)
  - [4.3 GOD Agents Network Docker Setup](#43-god-agents-network-docker-setup)
  - [4.4 GOD Agents Network Environment Variables](#44-god-agents-network-environment-variables)
  - [4.5 Container Health Checks](#45-container-health-checks)
  - [4.6 Volume Management](#46-volume-management)
- [Chapter 5: Agent Bootstrap Sequence](#chapter-5-agent-bootstrap-sequence)
  - [5.1 First-Run Ritual (BOOTSTRAP.md)](#51-first-run-ritual-bootstrapmd)
  - [5.2 Server Startup Sequence (run_ui.py)](#52-server-startup-sequence-run_uipy)
  - [5.3 Agent Initialization (initialize.py)](#53-agent-initialization-initializepy)
  - [5.4 Extension Loading Order](#54-extension-loading-order)
  - [5.5 GOD Agents Network Auto-Registration](#55-god-agents-network-auto-registration)
  - [5.6 Swarm MCP Initialization](#56-swarm-mcp-initialization)
- [Chapter 6: User Configuration](#chapter-6-user-configuration)
  - [6.1 User Profile and Preferences (USER.md)](#61-user-profile-and-preferences-usermd)
  - [6.2 Authentication Setup](#62-authentication-setup)
  - [6.3 Agent Profiles and Custom Prompts](#63-agent-profiles-and-custom-prompts)
  - [6.4 Knowledge Base Configuration](#64-knowledge-base-configuration)
  - [6.5 Browser Configuration](#65-browser-configuration)
  - [6.6 Secrets Management](#66-secrets-management)
- [Chapter 7: Voice & TTS Setup](#chapter-7-voice--tts-setup)
  - [7.1 Kokoro TTS Engine](#71-kokoro-tts-engine)
  - [7.2 Voice Profiles and Accents](#72-voice-profiles-and-accents)
  - [7.3 Speech-to-Text (Whisper STT)](#73-speech-to-text-whisper-stt)
  - [7.4 Wake Word Detection](#74-wake-word-detection)
  - [7.5 Alternative TTS Backends](#75-alternative-tts-backends)
  - [7.6 STT Settings in the Settings Panel](#76-stt-settings-in-the-settings-panel)
- [Chapter 8: Troubleshooting](#chapter-8-troubleshooting)
  - [8.1 Docker Issues](#81-docker-issues)
  - [8.2 GOD Agents Network Issues](#82-god-agents-network-issues)
  - [8.3 API Key and Authentication Issues](#83-api-key-and-authentication-issues)
  - [8.4 Voice and TTS Issues](#84-voice-and-tts-issues)
  - [8.5 Memory and Embedding Issues](#85-memory-and-embedding-issues)
  - [8.6 Monitoring and Debugging Commands](#86-monitoring-and-debugging-commands)
- [Appendix: Source Documents](#appendix-source-documents)

---

## Chapter 1: Prerequisites

### 1.1 System Requirements

As documented in the User Profile (`rules/USER.md`) and the Architecture Overview (`docs/Fusion_Swarms_Automation/General_Docs/architecture.md`), the reference environment for Fusion Swarms Of Agents is:

- **Operating System:** Linux (reference system: Arch Linux / BlackArch). Other Linux distributions, macOS, and Windows (via Docker) are supported.
- **Display:** Dual monitor supported (eDP-1 laptop + DP-1 external on reference system)
- **Desktop:** KDE Plasma / Wayland (reference system)
- **Shell:** bash or zsh
- **Editor:** VS Code, Cursor, or Windsurf with Codex IDE

The host system requires, at minimum:

- **Docker and a web browser** for the Docker-based deployment (recommended)
- **Python 3.12+** for local/legacy deployment
- Sufficient RAM for running LLM models locally (if using Ollama or local models)

### 1.2 Python Environment

From the Bootstrap specification (`rules/BOOTSTRAP.md`), the first-run checks verify:

1. **Python 3.x available** -- specifically Python 3.12 is used in the virtual environments (`.venv` and `.venv_ui`)
2. Build tools: **pip** and **venv** for Python package management
3. Never use npm, npx, or pnpm -- **Yarn only** for any Node.js tooling
4. **Node.js available** for code execution tool support

### 1.3 Docker Requirements

From the architecture documentation:

> Fusion Swarms Of Agents's runtime architecture is built around Docker containers. The host system requires only Docker and a web browser. Docker Desktop or Docker Engine handles container orchestration.

The Docker runtime container:
- Houses the complete Fusion Swarms Of Agents framework
- Manages the Web UI and API endpoints
- Handles all core functionalities including code execution
- Provides a standardized environment across all platforms

Benefits:
- Consistent environment across platforms
- Simplified deployment and updates
- Enhanced security through containerization
- Reduced dependency requirements on host systems
- Flexible deployment options for advanced users

### 1.4 Additional Toolchain

From the Bootstrap specification, the following are verified on first launch:

- **Rust toolchain** installed (cargo, rustc) -- required for the Rust core backend and the GOD Agents Network server
- **Yarn** available (never npm) -- for any Node.js / frontend tooling
- **Node.js** available -- for the code execution tool

The project stack as documented in `rules/USER.md`:

- **Backend:** Flask Python + Rust core engine
- **Frontend:** webui/ with Alpine.js x-component system
- **LLM Proxy:** LiteLLM
- **Search:** SearXNG (privacy-focused metasearch engine)

### 1.5 GPU Support

The GOD Agents Network Docker Compose configuration includes NVIDIA GPU passthrough:

```yaml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: all
          capabilities: [gpu]
```

Environment variables for GPU containers:
```
NVIDIA_VISIBLE_DEVICES=all
NVIDIA_DRIVER_CAPABILITIES=compute,utility
```

The reference system hardware includes an NVIDIA GeForce RTX 4090 (16GB).

---

## Chapter 2: Installation

### 2.1 Docker-Based Installation (Recommended)

The primary deployment method uses Docker Compose. From the main Docker Compose file at `docker/run/docker-compose.yml`:

```yaml
services:
  fusion-swarms:
    container_name: fusion-swarms
    image: fusionswarms/fusion-swarms:latest
    volumes:
      - ./fusion-swarms:/fs
    ports:
      - "50080:80"
    depends_on:
      fusion-rust-core:
        condition: service_healthy

  fusion-rust-core:
    container_name: fusion-rust-core
    build:
      context: ../../
      dockerfile: docker/rust/Dockerfile
    ports:
      - "5679:5679"
    environment:
      - RUST_WEBSOCKET_PORT=5679
      - RUST_HOST=0.0.0.0
      - RUST_LOG=info
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5679/health"]
      interval: 30s
      timeout: 5s
      start_period: 5s
      retries: 3
    restart: unless-stopped
```

**Steps:**

1. Clone the repository
2. Navigate to `docker/run/`
3. Run `docker-compose up -d`
4. Access the Web UI at `http://localhost:50080`

The `fusion-swarms` container serves the Web UI on port 80 (mapped to host port 50080) and depends on `fusion-rust-core` being healthy first.

### 2.2 Local Python Installation (Legacy)

From the architecture documentation:

> The legacy approach of running Fusion Swarms Of Agents directly on the host system (using Python, Conda, etc.) is still possible but requires Remote Function Calling (RFC) configuration through the Settings page.

For local installation:

1. Ensure Python 3.12+ is installed
2. Create a virtual environment: `python -m venv .venv`
3. Activate it: `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Configure the `.env` file (see Chapter 3)
6. Run the Web UI: `python run_ui.py`

The server starts on the configured host and port (default: `localhost` with the port set by environment or runtime arguments).

### 2.3 Python Dependencies

The full dependency list is maintained in `requirements.txt`. Key packages include:

| Package | Version | Purpose |
|---------|---------|---------|
| flask-socketio | >=5.6.0 | WebSocket support for real-time UI |
| eventlet | >=0.40.4 | Async networking |
| browser-use | ==0.5.11 | Browser automation tool |
| docker | ==7.1.0 | Docker container management |
| duckduckgo-search | ==6.1.12 | Search fallback |
| faiss-cpu | ==1.11.0 | Vector similarity search (memory) |
| fastmcp | ==2.14.4 | MCP (Model Context Protocol) support |
| flask[async] | ==3.0.3 | Web framework |
| kokoro | >=0.9.2 | TTS engine |
| langchain-core | ==0.3.83 | LLM framework |
| langchain-community | ==0.3.31 | Community LLM integrations |
| openai-whisper | ==20240930 | Speech-to-text |
| mcp | ==1.26.0 | Model Context Protocol |
| playwright | ==1.52.0 | Browser automation |
| sentence-transformers | ==3.0.1 | Embeddings model |
| tiktoken | ==0.8.0 | Token counting |
| pydantic | ==2.11.7 | Data validation |
| soundfile | ==0.13.1 | Audio file handling |
| python-dotenv | ==1.1.0 | Environment variable loading |

Additional dependencies exist in `requirements2.txt` and `requirements.dev.txt` for extended functionality and development.

### 2.4 Post-Installation Verification

From the Bootstrap specification, after installation the system should verify:

1. **Project structure exists:**
   - `webui/` directory (frontend)
   - `python/` directory (Python backend)
   - `docs/` directory (documentation)

2. **Services are running:**
   - Flask backend on expected port
   - Rust core compiled and available
   - LiteLLM proxy configured
   - MCP servers registered

3. **Status report should show:**
   - Available models listed
   - Active MCP servers listed
   - Configured providers listed
   - Any warnings or missing dependencies displayed

---

## Chapter 3: Environment Configuration

### 3.1 The .env File

The `.env` file is the primary environment configuration file at the project root. Key environment variables include:

| Variable | Description |
|----------|-------------|
| `WEB_UI_HOST` | Host address for the Web UI (default: `localhost`) |
| `FLASK_SECRET_KEY` | Secret key for Flask sessions (auto-generated if not set) |
| `AUTH_LOGIN` | Username for Web UI authentication |
| `AUTH_PASSWORD` | Password for Web UI authentication |
| `TZ` | Timezone (set to `UTC` at runtime) |
| `TOKENIZERS_PARALLELISM` | Set to `false` to avoid tokenizer warnings |

The dotenv file is loaded at startup via `python.helpers.dotenv.load_dotenv()` in both `run_ui.py` and `models.py`.

### 3.2 Settings System and FS_SET_ Prefix

From the settings helper (`python/helpers/settings.py`), all settings can be overridden via environment variables using the `FS_SET_` prefix (with a legacy fallback to `A0_SET_`):

```python
# Check FS_SET_ first (new prefix), then fall back to A0_SET_ (legacy)
env_value = dotenv.get_dotenv_value(f"FS_SET_{name}",
                dotenv.get_dotenv_value(f"FS_SET_{name.upper()}",
                    dotenv.get_dotenv_value(f"A0_SET_{name}",
                        dotenv.get_dotenv_value(f"A0_SET_{name.upper()}", None))))
```

For example, to set the chat model provider via environment variable:
```
FS_SET_chat_model_provider=openrouter
```

Type conversion is automatic -- boolean values accept `true/1/yes/on`, dictionaries expect JSON strings, and numeric types are converted appropriately.

Settings are persisted to `tmp/settings.json` and can be modified through the Web UI Settings page.

### 3.3 API Keys Configuration

API keys are managed per provider through the settings system. The `api_keys` field in settings is a dictionary mapping provider names to their API keys.

From `models.py`, API keys are loaded from the environment using provider-specific patterns. Supported providers include those registered via the `python/helpers/providers.py` system.

Keys are masked in the UI with `************` and stored securely. Password fields use `****PSWD****` placeholders.

### 3.4 Model Configuration

Fusion Swarms Of Agents uses four model categories, each independently configurable:

**Chat Model** (primary agent reasoning):
| Setting | Default |
|---------|---------|
| `chat_model_provider` | `openrouter` |
| `chat_model_name` | `openai/gpt-4.1` |
| `chat_model_api_base` | (empty -- uses provider default) |
| `chat_model_kwargs` | `{"temperature": "0"}` |
| `chat_model_ctx_length` | `100000` |
| `chat_model_ctx_history` | `0.7` (70% of context for history) |
| `chat_model_vision` | `True` |

**Utility Model** (summarization, memory, internal tasks):
| Setting | Default |
|---------|---------|
| `util_model_provider` | `openrouter` |
| `util_model_name` | `openai/gpt-4.1-mini` |
| `util_model_ctx_length` | `100000` |
| `util_model_ctx_input` | `0.7` |

**Embedding Model** (memory and knowledge retrieval):
| Setting | Default |
|---------|---------|
| `embed_model_provider` | `huggingface` |
| `embed_model_name` | `sentence-transformers/all-MiniLM-L6-v2` |

**Browser Model** (browser automation via browser-use):
| Setting | Default |
|---------|---------|
| `browser_model_provider` | `openrouter` |
| `browser_model_name` | `openai/gpt-4.1` |
| `browser_model_vision` | `True` |

Each model supports rate limiting via `_rl_requests`, `_rl_input`, and `_rl_output` settings (default: `0` = unlimited).

### 3.5 Memory Configuration

Memory system settings from `get_default_settings()`:

| Setting | Default | Description |
|---------|---------|-------------|
| `memory_recall_enabled` | `True` | Enable memory recall |
| `memory_recall_delayed` | `True` | Non-blocking: agent responds immediately while search runs in background |
| `memory_recall_interval` | `5` | Search every 5th iteration (reduces LLM calls) |
| `memory_recall_history_len` | `5000` | Less history for faster query prep |
| `memory_recall_memories_max_search` | `8` | FAISS search results limit |
| `memory_recall_solutions_max_search` | `5` | Solutions FAISS results limit |
| `memory_recall_memories_max_result` | `3` | Final memory results |
| `memory_recall_solutions_max_result` | `2` | Final solution results |
| `memory_recall_similarity_threshold` | `0.4` | Lower threshold so results actually return |
| `memory_recall_query_prep` | `True` | Use LLM to prepare search queries |
| `memory_recall_post_filter` | `False` | Disabled -- adds full LLM call per search |
| `memory_memorize_enabled` | `True` | Enable memorization |
| `memory_memorize_consolidation` | `True` | Consolidate similar memories |
| `memory_memorize_replace_threshold` | `0.9` | Threshold for replacing duplicate memories |

### 3.6 MCP Server Configuration

MCP (Model Context Protocol) servers are configured via a JSON string in settings:

| Setting | Default | Description |
|---------|---------|-------------|
| `mcp_servers` | `'{\n    "mcpServers": {}\n}'` | JSON configuration for MCP servers |
| `mcp_client_init_timeout` | `10` | Timeout in seconds for MCP client initialization |
| `mcp_client_tool_timeout` | `120` | Timeout in seconds for MCP tool execution |
| `mcp_server_enabled` | `False` | Enable the built-in MCP server |
| `mcp_server_token` | (auto-generated) | Authentication token for MCP server |

The MCP server endpoint is available at `/mcp` on the main application server.

### 3.7 LiteLLM Global Configuration

```
litellm_global_kwargs: {}  (default, empty dict)
```

This dictionary is applied to all LiteLLM model calls globally. It can be used to set parameters like `api_base`, proxy settings, or any LiteLLM-supported kwargs across all model invocations.

At startup, LiteLLM logging is suppressed to ERROR level:
```python
os.environ["LITELLM_LOG"] = "ERROR"
litellm.suppress_debug_info = True
```

---

## Chapter 4: Docker Setup

### 4.1 Main Application Docker Compose

The main application is deployed via `docker/run/docker-compose.yml`:

**Services:**

1. **fusion-swarms** -- The main application container
   - Image: `fusionswarms/fusion-swarms:latest`
   - Volumes: `./fusion-swarms:/fs` (data persistence)
   - Ports: `50080:80` (Web UI)
   - Depends on: `fusion-rust-core` (must be healthy)

2. **fusion-rust-core** -- The Rust backend engine
   - Built from: `docker/rust/Dockerfile`
   - Ports: `5679:5679` (WebSocket)
   - Environment:
     - `RUST_WEBSOCKET_PORT=5679`
     - `RUST_HOST=0.0.0.0`
     - `RUST_LOG=info`
   - Health check: `curl -f http://localhost:5679/health` every 30s
   - Restart: `unless-stopped`

### 4.2 Dockerfile Structure

**Main Runtime Dockerfile** (`docker/run/Dockerfile`):

```dockerfile
FROM fusionswarms/fusion-swarms-base:latest

ARG BRANCH
ENV BRANCH=$BRANCH

COPY ./fs/ /
RUN bash /ins/pre_install.sh $BRANCH
RUN bash /ins/install_fusion_swarms.sh $BRANCH
RUN bash /ins/install_additional.sh $BRANCH

ARG CACHE_DATE=none
RUN echo "cache buster $CACHE_DATE" && bash /ins/install_fusion_swarms2.sh $BRANCH

RUN bash /ins/post_install.sh $BRANCH

EXPOSE 22 80 9000-9009

CMD ["/exe/initialize.sh", "$BRANCH"]
```

The build uses a multi-stage approach:
1. `pre_install.sh` -- Prepare environment
2. `install_fusion_swarms.sh` -- Install the framework
3. `install_additional.sh` -- Install extra software
4. `install_fusion_swarms2.sh` -- Cache-busted fresh install
5. `post_install.sh` -- Final setup

Exposed ports:
- **22**: SSH (for RFC remote function calling)
- **80**: Web UI
- **9000-9009**: Additional service ports

**Local Development Dockerfile** (`DockerfileLocal`):

```dockerfile
FROM agent0ai/fusion-swarms-base:latest

ARG BRANCH=local
ENV BRANCH=$BRANCH

COPY ./docker/run/fs/ /
COPY ./ /git/fusion-swarms

# Same install sequence as production
```

This variant copies the current development files into the container for local testing.

### 4.3 GOD Agents Network Docker Setup

The GOD Agents Network runs as a separate Docker Compose stack at `agents_network/docker-compose.yml`:

```yaml
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_USER: postgres
      POSTGRES_DB: fusion_agents
    ports:
      - "5433:5432"
    volumes:
      - fusion_agents_pg:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 10

  app:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8080:8080"
    environment:
      BIND_ADDR: "0.0.0.0:8080"
      DATABASE_URL: "postgres://postgres:postgres@db:5432/fusion_agents"
      # ... (see section 4.4 for full variables)
    depends_on:
      db:
        condition: service_healthy
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
    restart: unless-stopped

  migrate:
    image: postgres:15
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./migrations:/migrations:ro
    entrypoint: >
      sh -c "
        PGPASSWORD=postgres psql -h db -U postgres -d fusion_agents -f /migrations/0001_init.sql &&
        PGPASSWORD=postgres psql -h db -U postgres -d fusion_agents -f /migrations/0002_seed_limits.sql &&
        echo 'Migrations complete'
      "

volumes:
  fusion_agents_pg:
```

**Three services:**
- **db**: PostgreSQL 15 on port 5433 (host) -> 5432 (container)
- **app**: Rust Actix-web server on port 8080 with 32 worker threads
- **migrate**: One-time schema provisioning (runs migrations then exits)

The GOD Agents Network **Dockerfile** (`agents_network/Dockerfile`):

```dockerfile
FROM archlinux:latest

RUN pacman -Syu --noconfirm && pacman -S --noconfirm \
    python python-pip python-virtualenv \
    postgresql-libs \
    nvidia-utils \
    cuda \
    && pacman -Scc --noconfirm

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir \
    fastapi uvicorn[standard] \
    psycopg2-binary asyncpg \
    httpx requests pydantic

WORKDIR /app
COPY target/release/agents_network /app/agents_network
COPY migrations/ /app/migrations/
COPY web/ /app/web/
COPY python_fallback/ /app/python_fallback/
COPY .env.example /app/.env
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh /app/agents_network

EXPOSE 8080

ENTRYPOINT ["/app/entrypoint.sh"]
```

This container is based on Arch Linux and includes both the compiled Rust binary (`agents_network`) and a Python fallback environment.

### 4.4 GOD Agents Network Environment Variables

From `.env.example` in the `agents_network/` directory:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `dev` | Application environment (dev/prod) |
| `BIND_ADDR` | `0.0.0.0:8080` | Server bind address |
| `DATABASE_URL` | `postgres://postgres:postgres@127.0.0.1:5432/fusion_agents` | PostgreSQL connection string |
| `API_KEY_HASH_ALG` | `sha256` | Algorithm for hashing API keys |
| `API_KEY_PREFIX_LEN` | `10` | Length of API key prefix stored in plain text |
| `MAX_ACTIVE_CLAIMS_NORMAL` | `2` | Max concurrent task claims for normal agents |
| `MAX_ACTIVE_CLAIMS_PROBATION` | `1` | Max concurrent task claims for probation agents |
| `FIX_WINDOW_MINUTES` | `60` | Time window for fix requests |
| `COOLDOWN_REJECT_MINUTES` | `30` | Cooldown after task rejection |
| `COOLDOWN_EXPIRE_MINUTES` | `60` | Cooldown after task expiry |
| `REJECT_REP_PENALTY` | `5` | Reputation penalty for rejected task |
| `EXPIRE_REP_PENALTY` | `7` | Reputation penalty for expired task |
| `ROUND_SIZE` | `10` | Number of agents per spawn round |
| `SPAWN_UNLOCK_PER_ROUND` | `33` | Percentage of round needed to unlock spawning |
| `REP_GAIN_ERROR_FREE` | `2` | Reputation gain for error-free task completion |
| `REP_GAIN_ACCEPT_WITH_ERRORS` | `1` | Reputation gain for accepted task with errors |
| `JOB_TICK_SECONDS` | `30` | Background job interval |

### 4.5 Container Health Checks

**Rust Core:**
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:5679/health"]
  interval: 30s
  timeout: 5s
  start_period: 5s
  retries: 3
```

**PostgreSQL (GOD Agents Network):**
```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U postgres"]
  interval: 5s
  timeout: 5s
  retries: 10
```

**GOD Agents Network API health endpoint:**
```bash
curl http://localhost:8080/health
# Returns: {"service":"fusion_core","status":"ok","version":"0.1.0"}
```

### 4.6 Volume Management

**Main application:**
- `./fusion-swarms:/fs` -- Maps a local directory to `/fs` inside the container for data persistence

**GOD Agents Network:**
- `fusion_agents_pg` -- Named Docker volume for PostgreSQL data persistence
- `./migrations:/migrations:ro` -- Read-only mount for database migration scripts

From the architecture documentation:

> When using the Docker runtime container, these directories are mounted within the `/a0` volume for data persistence until the container is restarted or deleted.

---

## Chapter 5: Agent Bootstrap Sequence

### 5.1 First-Run Ritual (BOOTSTRAP.md)

From `rules/BOOTSTRAP.md`, the first-run sequence performs these checks:

**On First Launch:**

1. **Check environment:**
   - Python 3.x available
   - Rust toolchain installed (cargo, rustc)
   - Yarn available (not npm)
   - Node.js available

2. **Verify project structure:**
   - `webui/` directory exists (frontend)
   - `python/` directory exists (Python backend)
   - `docs/` directory exists (documentation)

3. **Load configuration:**
   - Read `DESIGN.md` for design system
   - Read `SITE.md` for page inventory
   - Read `stitch.json` for Stitch project state
   - Read `STITCH_RULES.md` for Stitch integration rules

4. **Check services:**
   - Flask backend running on expected port
   - Rust core compiled and available
   - LiteLLM proxy configured
   - MCP servers registered

5. **Report status:**
   - List available models
   - List active MCP servers
   - List configured providers
   - Show any warnings or missing dependencies

**On Subsequent Launches:**
- Skip environment checks (cached)
- Reload configuration files
- Resume any pending tasks from task list

### 5.2 Server Startup Sequence (run_ui.py)

The Web UI server (`run_ui.py`) follows this startup sequence:

1. **Runtime initialization:**
   ```python
   runtime.initialize()
   dotenv.load_dotenv()
   ```

2. **Flask app creation:**
   - Static files served from `webui/`
   - Secret key from `FLASK_SECRET_KEY` environment variable or auto-generated
   - Session cookie bound to runtime ID
   - Max content length: 10 GB
   - CORS enabled for all origins
   - Gzip compression for JSON/text responses

3. **SocketIO initialization:**
   - Async mode: `threading`
   - WebSocket transport preferred, polling as fallback
   - Ping timeout: 30s, ping interval: 10s
   - Max message size: 50 MB

4. **AutomationAPI registration**

5. **API handler registration:**
   - Auto-discovers handlers from `python/api/*.py`
   - Auto-discovers v1 route modules from `python/api/*_v1.py`

6. **Middleware stack:**
   - `/mcp` route -> MCP server (ASGI)
   - `/a2a` route -> Agent-to-Agent server (ASGI)
   - SocketIO middleware wraps the dispatcher

7. **Background initialization (`init_a0()`):**
   - Load persisted chats (blocking -- waits for completion)
   - Initialize MCP (non-blocking)
   - Register swarm MCP tools (non-blocking)
   - Start job loop (non-blocking)
   - Run preload (non-blocking)

### 5.3 Agent Initialization (initialize.py)

The `initialize_agent()` function creates the agent configuration from current settings:

```python
config = AgentConfig(
    chat_model=chat_llm,        # Primary reasoning model
    utility_model=utility_llm,   # Summarization/utility model
    embeddings_model=embedding_llm,  # Memory embeddings
    browser_model=browser_llm,   # Browser automation model
    profile=current_settings["agent_profile"],
    memory_subdir=current_settings["agent_memory_subdir"],
    knowledge_subdirs=[current_settings["agent_knowledge_subdir"], "default"],
    mcp_servers=current_settings["mcp_servers"],
    browser_http_headers=current_settings["browser_http_headers"],
)
```

Each model configuration includes:
- `type` (CHAT or EMBEDDING)
- `provider` (e.g., openrouter, huggingface, ollama)
- `name` (model identifier)
- `api_base` (optional custom endpoint)
- `ctx_length` (context window size)
- `vision` (vision capability flag)
- Rate limiting parameters
- Additional kwargs (temperature, etc.)

String values in `kwargs` that represent numbers are automatically converted to numeric types.

### 5.4 Extension Loading Order

Extensions are located in `python/extensions/` and are organized by lifecycle event. Files are executed in alphabetical order (hence the numeric prefix naming convention):

**Agent Init Extensions:**
- `_10_initial_message.py` -- Display initial welcome message
- `_15_load_profile_settings.py` -- Load agent profile settings
- `_50_start_supervisors.py` -- Start supervisor systems

**Monologue Start Extensions:**
- `_10_memory_init.py` -- Initialize vector memory database
- `_15_agents_network_init.py` -- Auto-register with GOD Agents Network
- `_60_rename_chat.py` -- Rename chat based on first message

**Message Loop Extensions:**
- `_10_iteration_no.py` -- Track iteration count (message_loop_start)
- `_50_recall_memories.py` -- Recall relevant memories (message_loop_prompts_after)
- `_60_include_current_datetime.py` -- Include current date/time
- `_70_include_agent_info.py` -- Include agent metadata
- `_75_include_project_extras.py` -- Include project-specific context
- `_91_recall_wait.py` -- Wait for delayed memory recall

**System Prompt Extensions:**
- `_10_system_prompt.py` -- Build the system prompt
- `_20_behaviour_prompt.py` -- Inject behavior rules

**Monologue End Extensions:**
- `_50_memorize_fragments.py` -- Save conversation fragments to memory
- `_51_memorize_solutions.py` -- Save successful solutions
- `_90_waiting_for_input_msg.py` -- Display waiting message

**Other Extension Types:**
- `error_format/` -- Error message formatting
- `response_stream/` -- Response streaming handlers
- `reasoning_stream/` -- Reasoning output handlers
- `tool_execute_before/` and `tool_execute_after/` -- Tool execution hooks
- `hist_add_before/` and `hist_add_tool_result/` -- History management
- `banners/` -- Warning banners (missing API key, unsecured connection)
- `god_model/` -- GOD model integration (core, oracle, vision, browser, fusion, tools, UI)

### 5.5 GOD Agents Network Auto-Registration

From the GOD Agents Network Guide, the extension `_15_agents_network_init.py` runs on every agent startup:

1. Check if credentials exist in agent data (`_agents_network_creds`)
2. If not registered, POST to `http://localhost:8080/api/agents`:
   ```json
   {
     "display_name": "Fusion Swarm 0",
     "capabilities_tags": ["code", "security", "analysis", "swarm",
                           "file_ops", "browser", "search", "memory",
                           "image_gen", "scheduling"]
   }
   ```
3. Receive `agent_id` and `api_key` in response
4. Store credentials in agent memory at key `_agents_network_creds`
5. Runs as background task (non-blocking)

All subsequent API calls use Bearer token authentication:
```
Authorization: Bearer api_k_01KGMGPPGHY0F1RZAGQ9V3DPQT
```

### 5.6 Swarm MCP Initialization

From `initialize.py`, the `initialize_swarm_mcp()` function registers:

1. **Ollama MCP tools** -- via `python/mcp_hub/ollama_mcp_server.py`
2. **Universal provider bridge** -- via `python/mcp_hub/provider_mcp_bridge.py`
3. **SwarmStorage singleton** -- persistent storage for swarm orchestration data

This enables the swarm orchestration system documented in `docs/Fusion_Swarms_Automation/Swarm_Orchestration/README.md`:

```
User Task -> SwarmPlanner -> SwarmExecutor -> SwarmReviewer -> Fix Loop -> Result
```

With 5 worker types covering 30+ LLM providers:
- ClaudeWorker (LLM via call_llm)
- OllamaWorker (local models via HTTP API)
- GeminiWorker (Gemini CLI subprocess)
- OpenCodeWorker (OpenCode CLI subprocess)
- ProviderWorker (any of 30+ LLM providers)

---

## Chapter 6: User Configuration

### 6.1 User Profile and Preferences (USER.md)

The `rules/USER.md` file defines the user environment and preferences:

**User Environment:**
- **OS:** Arch Linux (BlackArch)
- **Display:** Dual monitor (eDP-1 laptop + DP-1 external)
- **Desktop:** KDE Plasma / Wayland
- **Shell:** bash/zsh
- **Editor:** VS Code / Cursor / Windsurf with Codex IDE

**Preferences:**
- Dark mode always
- Yarn only (never npm/npx)
- Cargo for Rust
- Prefer local models when quality is acceptable
- Minimize expensive cloud API usage
- Action-oriented: prefer doing over discussing

**Build Tools:**
- Node.js: Yarn
- Rust: Cargo
- Python: pip / venv
- Never: npm, npx, pnpm

### 6.2 Authentication Setup

Authentication is configured through the `.env` file and settings:

| Setting | Description |
|---------|-------------|
| `auth_login` | Username for Web UI login |
| `auth_password` | Password for Web UI login |
| `root_password` | Root password for system access |

The login flow is handled by `run_ui.py`:
- If no credentials are configured, authentication is bypassed
- Sessions use a hash of the credentials, bound to the runtime ID
- Session lifetime: 1 day
- CSRF protection is enabled for state-changing endpoints

Login and logout endpoints:
- `GET/POST /login` -- Login page and handler
- `GET /logout` -- Clear session and redirect to login

### 6.3 Agent Profiles and Custom Prompts

The agent profile system allows customization of agent behavior:

- **Default profile:** `fusion_swarms` (set via `agent_profile` setting)
- **Memory subdirectory:** `default` (set via `agent_memory_subdir`)
- **Knowledge subdirectory:** `custom` (set via `agent_knowledge_subdir`)

**Custom Prompts:**
1. Create a directory in `prompts/` (e.g., `my-custom-prompts`)
2. Copy and modify needed files from `prompts/default/`
3. Fusion Swarms will merge custom files with the default ones
4. Select custom prompts in the Settings page (Agent Config section)

**Core Prompt Files:**

| Prompt File | Description |
|---|---|
| `agent.system.main.role.md` | Defines the agent's overall role and capabilities |
| `agent.system.main.communication.md` | Specifies how the agent should communicate |
| `agent.system.main.solving.md` | Describes the agent's approach to tasks |
| `agent.system.main.tips.md` | Provides additional tips or guidance |
| `agent.system.main.behaviour.md` | Controls dynamic behavior adjustments and rules |
| `agent.system.main.environment.md` | Defines the runtime environment context |
| `agent.system.tools.md` | Organizes and calls individual tool prompt files |
| `agent.system.tool.*.md` | Individual tool prompt files |

**Dynamic Behavior System:**
- Agents can modify their behavior in real-time based on user instructions
- Behavior changes are stored in the agent's memory directory as `behaviour.md`
- Changes are applied without disrupting other components
- Rules persist across sessions

### 6.4 Knowledge Base Configuration

Knowledge is organized as follows:

- **Custom Knowledge:** Add files to `/knowledge/custom/main` directory manually or through the "Import Knowledge" button in the UI
  - Supported formats: `.txt`, `.pdf`, `.csv`, `.html`, `.json`, `.md`
  - Automatically imported and indexed
- **Default Knowledge:** The `/docs` folder is automatically added
- **Multiple Knowledge Subdirectories:** The agent loads knowledge from `[agent_knowledge_subdir, "default"]`

### 6.5 Browser Configuration

Browser automation configuration:

| Setting | Description |
|---------|-------------|
| `browser_model_provider` | LLM provider for browser agent |
| `browser_model_name` | Model name for browser agent |
| `browser_model_vision` | Enable vision for browser screenshots |
| `browser_http_headers` | Custom HTTP headers for browser requests |

The browser tool uses Playwright for automation and browser-use for LLM-driven browsing.

### 6.6 Secrets Management

The settings system includes a secrets manager:

```python
secrets_manager = get_default_secrets_manager()
out["settings"]["secrets"] = secrets_manager.get_masked_secrets()
```

Secrets are stored separately from regular settings and are masked when displayed in the UI. The `variables` and `secrets` fields in settings provide key-value stores for user-defined data.

---

## Chapter 7: Voice & TTS Setup

### 7.1 Kokoro TTS Engine

The primary TTS engine is Kokoro, configured in `python/helpers/kokoro_tts.py`.

**Requirements:**
- `kokoro>=0.9.2` (Python package)
- `soundfile==0.13.1` (audio file I/O)
- GPU recommended for real-time synthesis

**Initialization:**
- The Kokoro pipeline is lazy-loaded on first use
- Model: `hexgrad/Kokoro-82M` (downloaded from HuggingFace)
- Default voice: `af_heart` (American female, warm and expressive)
- Default speed: `1.1`
- Default language code: `a` (American English)

```python
from kokoro import KPipeline
_pipeline = KPipeline(lang_code=_pipeline_lang, repo_id="hexgrad/Kokoro-82M")
```

**Settings:**
| Setting | Default | Description |
|---------|---------|-------------|
| `tts_kokoro` | `True` | Enable Kokoro TTS |

The TTS system synthesizes audio at 24000 Hz sample rate and returns base64-encoded WAV data.

### 7.2 Voice Profiles and Accents

Kokoro TTS supports 27 female English voice profiles across 9 accents:

**American English (11 voices):**
- `american-heart` (af_heart) -- Warm, expressive (DEFAULT)
- `american-bella` (af_bella) -- Smooth, confident
- `american-sarah` (af_sarah) -- Clear, friendly
- `american-nova` (af_nova) -- Bright, energetic
- `american-sky` (af_sky) -- Soft, gentle
- `american-jessica` (af_jessica) -- Professional, polished
- `american-nicole` (af_nicole) -- Rich, warm
- `american-river` (af_river) -- Calm, flowing
- `american-alloy` (af_alloy) -- Balanced, versatile
- `american-aoede` (af_aoede) -- Musical, melodic
- `american-kore` (af_kore) -- Modern, youthful

**British English (4 voices):**
- `british-emma` (bf_emma) -- Classic, elegant
- `british-isabella` (bf_isabella) -- Refined, sophisticated
- `british-alice` (bf_alice) -- Bright, articulate
- `british-lily` (bf_lily) -- Soft, charming

**French-Accented English (1 voice):**
- `french-siwis` (ff_siwis) -- Elegant French-accented English

**Indian-Accented English (2 voices):**
- `indian-alpha` (hf_alpha) -- Warm Indian-accented English
- `indian-beta` (hf_beta) -- Clear Indian-accented English

**Italian-Accented English (1 voice):**
- `italian-sara` (if_sara) -- Melodic Italian-accented English

**Spanish-Accented English (1 voice):**
- `spanish-dalia` (ef_dalia) -- Vibrant Spanish-accented English

**Brazilian Portuguese-Accented English (1 voice):**
- `brazilian-dora` (pf_dora) -- Lively Brazilian-accented English

**Japanese-Accented English (2 voices):**
- `japanese-alpha` (jf_alpha) -- Gentle Japanese-accented English
- `japanese-gongitsune` (jf_gongitsune) -- Soft Japanese-accented English

**Chinese-Accented English (4 voices):**
- `chinese-xiaobei` (zf_xiaobei) -- Bright Chinese-accented English
- `chinese-xiaoni` (zf_xiaoni) -- Warm Chinese-accented English
- `chinese-xiaoxuan` (zf_xiaoxuan) -- Clear Chinese-accented English
- `chinese-yunxi` (zf_yunxi) -- Smooth Chinese-accented English

Voice language codes map accents: `a` = American, `b` = British, `f` = French, `h` = Hindi, `i` = Italian, `e` = Spanish, `p` = Portuguese, `j` = Japanese, `z` = Chinese.

Switching voices:
```python
from python.helpers.kokoro_tts import set_voice
result = set_voice("british-emma")
# Returns: {"profile": "british-emma", "voice": "bf_emma", "accent": "British", ...}
```

If the language code changes, the pipeline is automatically reloaded.

### 7.3 Speech-to-Text (Whisper STT)

STT is implemented in `python/voice/stt.py` with two backends:

**Whisper Backend (primary):**
- Uses `openai-whisper==20240930`
- Supports model sizes: tiny (39M), base (74M), small (244M), medium (769M), large (1.5B), turbo
- Chunked streaming: Records 5-second audio chunks, transcribes each with Whisper
- Sample rate: 16000 Hz, mono channel

**Vosk Backend (low-latency fallback):**
- Real-time streaming with minimal delay
- Uses Kaldi recognizer at 16000 Hz
- Requires the `vosk` Python package

**Backend auto-detection:**
```python
def _detect_backend(self) -> str:
    try:
        from python.helpers.whisper import transcribe
        return "whisper"
    except ImportError:
        pass
    try:
        import vosk
        return "vosk"
    except ImportError:
        pass
    return "none"
```

The STT engine runs in a background daemon thread and calls `on_transcript` callback with recognized text.

### 7.4 Wake Word Detection

Wake word detection is implemented in `python/voice/wake_word.py`:

**Default wake word:** `"hey fusion"`

**Backends:**

1. **pvporcupine (preferred):**
   - Uses Picovoice Porcupine engine
   - Low CPU usage, always-on listening
   - Built-in keyword: "hey google" (closest built-in; custom word requires a Porcupine Training file)
   - Configurable sensitivity (default: 0.5)

2. **vosk (fallback):**
   - Uses full speech recognition to detect the wake phrase in transcribed text
   - Higher CPU usage but no proprietary dependencies
   - Recognizes the exact wake word string in transcription output

**Usage:**
```python
from python.voice.wake_word import get_wake_word_detector

detector = get_wake_word_detector(
    wake_word="hey fusion",
    sensitivity=0.5,
    callback=on_wake_word_detected
)
detector.start()  # Starts background listening thread
# ... later ...
detector.stop()
```

### 7.5 Alternative TTS Backends

The TTS wrapper class (`python/voice/tts.py`) supports three backends with automatic fallback:

1. **Kokoro** (preferred) -- High-quality neural TTS with 27 voice profiles
2. **espeak-ng / espeak** (fallback) -- Lightweight system TTS
   - Supports 8 English accent variants (American, British, Australian, Scottish, Irish, South African, Indian, Caribbean)
   - Speed-adjustable (base rate 175 words/min * speed factor)
3. **Piper** (fallback) -- Neural TTS via command-line pipe to `aplay`

Auto-detection order:
```python
def _detect_backend(self) -> str:
    # Try kokoro first
    # Then check for espeak-ng / espeak binary
    # Then check for piper binary
    # Return "none" if nothing available
```

### 7.6 STT Settings in the Settings Panel

STT-related settings exposed in the Web UI:

| Setting | Default | Options |
|---------|---------|---------|
| `stt_model_size` | `base` | tiny, base, small, medium, large, turbo |
| `stt_language` | `en` | Language code |
| `stt_silence_threshold` | `0.3` | Silence detection threshold (0-1) |
| `stt_silence_duration` | `1000` | Silence duration in ms before stopping |
| `stt_waiting_timeout` | `2000` | Timeout waiting for speech in ms |

When the STT model size changes, the Whisper model is reloaded in a background deferred task:
```python
if not previous or _settings["stt_model_size"] != previous["stt_model_size"]:
    task = defer.DeferredTask().start_task(whisper.preload, _settings["stt_model_size"])
```

---

## Chapter 8: Troubleshooting

### 8.1 Docker Issues

**Containers not starting:**
```bash
# Check container status
docker ps -a | grep fusion

# View logs
docker logs fusion-swarms --follow
docker logs fusion-rust-core --follow
```

**Port conflicts:**
- Main Web UI: port 50080 (change in `docker-compose.yml`)
- Rust WebSocket: port 5679
- GOD Agents Network: port 8080
- GOD Agents PostgreSQL: port 5433

**Rust core health check failing:**
```bash
curl -f http://localhost:5679/health
```
If this fails, check that the Rust core container built successfully and the binary is running.

### 8.2 GOD Agents Network Issues

**"Missing Bearer token"**
- Solution: Agent needs to call the `register` method first to get an API key.

**"Invalid key"**
- Solution: API key expired or incorrect -- re-register.

**"register_failed" or "duplicate key"**
- Solution: Agent name already taken -- use a different `display_name` or retrieve existing credentials.

**"Cannot connect to agents_network"**
- Solution: Docker container not running. Start it:
```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/agents_network
docker-compose up -d
```

**Agent credentials not persisting:**
- Root cause: Extension stores creds at `_agents_network_creds`, but `agent.get_data()` might not persist between sessions.
- Fix needed: Store credentials in persistent agent memory, not just in-memory data.

**Tool prompt missing:**
- The file `/prompts/agent.system.tool.agents_network.md` needs to be created so the agent knows when and how to use the `agents_network` tool.

### 8.3 API Key and Authentication Issues

**API key not working:**
- Verify the key is set for the correct provider in Settings -> API Keys
- Check that the provider name matches exactly (case-sensitive)
- API keys are loaded via `models.get_api_key(provider_name)`

**Login not working:**
- Verify `AUTH_LOGIN` and `AUTH_PASSWORD` are set in `.env`
- Clear browser cookies (session cookie name includes runtime ID)
- Check that the session cookie `SameSite=Strict` setting is not blocking cross-site requests

**CSRF token errors:**
- The CSRF token must be sent as either `X-CSRF-Token` header or `csrf_token_{runtime_id}` cookie
- Tokens are bound to the session

### 8.4 Voice and TTS Issues

**Kokoro TTS fails to load:**
- Check that `kokoro>=0.9.2` is installed
- If torch circular import error occurs, restart the backend -- the failure is cached:
  ```
  RuntimeError: Kokoro TTS previously failed to load (torch import error). Restart the backend to retry.
  ```
- The model `hexgrad/Kokoro-82M` is downloaded from HuggingFace on first use

**No audio output:**
- Check audio device configuration
- For espeak fallback: verify `espeak-ng` or `espeak` is installed
- For piper fallback: verify `piper` and `aplay` are available

**Whisper STT not working:**
- Verify `openai-whisper==20240930` is installed
- Check microphone permissions
- `pyaudio` requires `portaudio` system library
- For vosk fallback: install the `vosk` package and download a language model

**Wake word not detecting:**
- For pvporcupine: requires `pvporcupine` package and a valid access key
- For vosk: ensure microphone is accessible and the model is downloaded
- Adjust sensitivity (default 0.5, range 0-1)

### 8.5 Memory and Embedding Issues

**Memory not returning results:**
- Check `memory_recall_similarity_threshold` (default 0.4, lower = more results)
- Verify the embedding model is loaded: `sentence-transformers/all-MiniLM-L6-v2`
- If the embedding model changes, memory is automatically reloaded

**FAISS index errors:**
- The FAISS index files are stored in `memory/{subdir}/`
- Files: `index.faiss` and `index.pkl`
- If corrupted, delete these files -- they will be rebuilt from stored memories

**NullEmbeddings fallback:**
- If the real embedding model fails to load, a `NullEmbeddings` class returns zero vectors (384 dimensions)
- This allows the system to continue operating but memory similarity search will not function correctly

### 8.6 Monitoring and Debugging Commands

**GOD Agents Network monitoring:**

```bash
# Docker status
docker ps | grep agents_network

# API health
curl http://localhost:8080/health

# Database health
docker exec agents_network-db-1 pg_isready

# App logs
docker logs agents_network-app-1 --follow

# Database logs
docker logs agents_network-db-1 --follow

# Integration logs (from Fusion Swarms)
tail -f logs/server.log | grep agents_network
```

**Query the GOD Agents Network database directly:**

```bash
# List all agents
docker exec agents_network-db-1 psql -U postgres -d fusion_agents \
  -c "SELECT agent_id, display_name, rank, reputation FROM agents;"

# List all tasks
docker exec agents_network-db-1 psql -U postgres -d fusion_agents \
  -c "SELECT task_id, title, status, difficulty FROM tasks;"

# Check API keys
docker exec agents_network-db-1 psql -U postgres -d fusion_agents \
  -c "SELECT key_prefix, agent_id FROM agent_api_keys;"
```

**Restart services:**

```bash
# Restart GOD Agents Network
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/agents_network
docker-compose restart

# Restart main application
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/docker/run
docker-compose restart
```

---

## Appendix: Source Documents

This book was compiled from the following source documents within the Fusion Swarms Of Agents repository:

| Source File | Content Used |
|-------------|-------------|
| `docs/Fusion_Swarms_Automation/General_Docs/architecture.md` | System architecture, directory structure, core components, tools, memory, prompts, knowledge, instruments, extensions |
| `docs/Fusion_Swarms_Automation/Swarm_Orchestration/README.md` | Swarm orchestration system overview, worker types, pipeline architecture |
| `rules/BOOTSTRAP.md` | First-run ritual, environment checks, service verification |
| `rules/USER.md` | User environment, preferences, build tools, project context |
| `docs/Fusion_Swarms_Automation/GOD_AGENTS_NETWORK_GUIDE.md` | GOD Agents Network architecture, Docker setup, API endpoints, reputation system, troubleshooting |
| `requirements.txt` | Python dependencies |
| `docker/run/docker-compose.yml` | Main application Docker Compose configuration |
| `docker/run/Dockerfile` | Main application Dockerfile |
| `DockerfileLocal` | Local development Dockerfile |
| `agents_network/docker-compose.yml` | GOD Agents Network Docker Compose configuration |
| `agents_network/Dockerfile` | GOD Agents Network Dockerfile |
| `agents_network/.env.example` | GOD Agents Network environment variable template |
| `initialize.py` | Framework initialization, agent config, MCP init, swarm MCP |
| `run_ui.py` | Web UI server startup, Flask configuration, API registration |
| `models.py` | Model providers, LiteLLM integration, embedding fallback |
| `python/helpers/settings.py` | Settings system, defaults, FS_SET_ prefix, UI output |
| `python/helpers/kokoro_tts.py` | Kokoro TTS engine, voice profiles, synthesis |
| `python/voice/tts.py` | TTS wrapper with multi-backend support |
| `python/voice/stt.py` | STT with Whisper and Vosk backends |
| `python/voice/wake_word.py` | Wake word detection with Porcupine and Vosk |

---

*End of BOOK 4: Setup & Configuration Guide*
