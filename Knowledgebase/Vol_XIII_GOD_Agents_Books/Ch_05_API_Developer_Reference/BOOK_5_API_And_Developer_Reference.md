# BOOK 5: API & Developer Reference
## Complete Technical Reference for Developers

**Compiled:** 2026-02-04
**Source System:** Fusion Swarms Of Agents
**Canonical Port:** 9009 (default since v1.0, 2026-02-02)

---

### Table of Contents

- [Chapter 1: API Architecture](#chapter-1-api-architecture)
  - 1.1 Overview
  - 1.2 The ApiHandler Base Class
  - 1.3 Authentication, CSRF, and Origin Checking
  - 1.4 Request Processing Flow
  - 1.5 Context Management
  - 1.6 Port Configuration and Priority
- [Chapter 2: REST API Endpoints](#chapter-2-rest-api-endpoints)
  - 2.1 Chat Operations (10 endpoints)
  - 2.2 Message Processing (3 endpoints)
  - 2.3 Settings and Configuration (3 endpoints)
  - 2.4 File Operations (7 endpoints)
  - 2.5 Memory and Knowledge (4 endpoints)
  - 2.6 Scheduling (6 endpoints)
  - 2.7 Notifications (4 endpoints)
  - 2.8 Backup and Restore (7 endpoints)
  - 2.9 System Control (8 endpoints)
  - 2.10 MCP Server Management (4 endpoints)
  - 2.11 v1 REST Route Groups (20+ groups)
- [Chapter 3: WebSocket Events](#chapter-3-websocket-events)
  - 3.1 SocketIO Transport
  - 3.2 Connection Lifecycle Events
  - 3.3 Context Room Events
  - 3.4 Swarm Update Events
  - 3.5 Log Update Events
- [Chapter 4: Core Helpers](#chapter-4-core-helpers)
  - 4.1 Helper Module Directory
  - 4.2 Key Helper Modules
- [Chapter 5: Extension System](#chapter-5-extension-system)
  - 5.1 Extension Architecture
  - 5.2 Extension Points
  - 5.3 Extension Loading and Override Logic
  - 5.4 Creating Custom Extensions
  - 5.5 Complete Extension Catalog
  - 5.6 Tool System
  - 5.7 Prompt System
  - 5.8 Projects
- [Chapter 6: Swarm Orchestration API](#chapter-6-swarm-orchestration-api)
  - 6.1 Plans API
  - 6.2 Executions API
  - 6.3 Workers API
  - 6.4 Provider MCP API
  - 6.5 Swarm WebSocket Events
- [Chapter 7: GOD Agents Network API](#chapter-7-god-agents-network-api)
  - 7.1 Overview
  - 7.2 Agent Endpoints
  - 7.3 Task Lifecycle Endpoints
  - 7.4 Verification and Acceptance Endpoints
  - 7.5 Social Feed Endpoints
  - 7.6 Bridge Tool Integration
- [Chapter 8: Development Workflow](#chapter-8-development-workflow)
  - 8.1 Adding a New API Endpoint
  - 8.2 Adding a New Tool
  - 8.3 Adding a New Extension
  - 8.4 Adding a New Agent Profile
  - 8.5 Testing
- [Chapter 9: Changelogs and Version History](#chapter-9-changelogs-and-version-history)
  - 9.1 Port Standardization (v1.0, 2026-02-02)
  - 9.2 Major Update (2026-02-04)
  - 9.3 Feature Completion Checklist (v3.0)
  - 9.4 Integration TODO Status
  - 9.5 Handoff History
- [Appendix: Source Documents](#appendix-source-documents)

---

## Chapter 1: API Architecture

### 1.1 Overview

The Fusion Swarms Of Agents API is a Flask-based HTTP server that serves both a web UI and a comprehensive REST API. The system exposes 104+ endpoints organized into functional groups: chat operations, message processing, file operations, scheduling, backup, system control, and numerous v1 route groups for specialized subsystems.

The server listens on port **9009** by default. All API handler classes inherit from a common `ApiHandler` base class located at `python/helpers/api.py`, which provides standardized request processing, authentication, CSRF protection, and context management.

The API layer sits between the web UI frontend (served from `webui/`) and the core agent system. Many operations also route through a Rust WebSocket bridge (port 5679) for low-latency file operations and process management.

### 1.2 The ApiHandler Base Class

**File:** `/python/helpers/api.py`

The `ApiHandler` class is the foundation for all API endpoints. Every handler inherits from this class and implements the `process()` method.

```python
class ApiHandler:
    def __init__(self, app: Flask, thread_lock: threading.Lock):
        self.app = app
        self.thread_lock = thread_lock
```

**Class Methods (Configuration):**

| Method | Default | Description |
|--------|---------|-------------|
| `requires_loopback()` | `False` | If `True`, endpoint only accepts requests from 127.0.0.1 |
| `requires_api_key()` | `False` | If `True`, requires an API key in the request |
| `requires_auth()` | `True` | If `True`, requires authentication |
| `get_methods()` | `["POST"]` | HTTP methods accepted by this endpoint |
| `requires_csrf()` | Same as `requires_auth()` | If `True`, requires a valid CSRF token |

**Abstract Method:**

```python
@abstractmethod
async def process(self, input: Input, request: Request) -> Output:
    pass
```

Every handler must implement `process()`. The input is a dictionary parsed from the request JSON body. The output can be a dictionary (auto-serialized to JSON with status 200), or a Flask `Response` object for custom responses.

### 1.3 Authentication, CSRF, and Origin Checking

**CSRF Token Flow:**

1. The client calls `GET /csrf_token` to obtain a session-bound CSRF token.
2. The `GetCsrfToken` handler (in `python/api/csrf_token.py`) first checks the request origin against an allowed-origins list to prevent DNS rebinding attacks.
3. A cryptographic token is generated via Python's `secrets` module and stored in the session.
4. All subsequent state-changing requests must include this token.

**Authentication:**
- Most endpoints require authentication (`requires_auth() = True`).
- The `/health` and `/poll` endpoints are exceptions -- they set `requires_auth()` and `requires_csrf()` to `False` to allow unauthenticated health checks and polling.

### 1.4 Request Processing Flow

The `handle_request()` method in `ApiHandler` processes every incoming request:

1. **Parse Input:** If the request has a JSON content type and non-empty body, parse it as JSON. On parse failure, log the error and continue with an empty dict.
2. **Call `process()`:** Invoke the handler's `process()` method with the parsed input and raw request.
3. **Format Output:** If the handler returns a `Response` object, return it directly. Otherwise, serialize the output dict as JSON with status 200.
4. **Error Handling:** Any exception during processing returns a 500 status with the error text as plain text.

### 1.5 Context Management

The `use_context()` method manages agent contexts (chat sessions):

```python
def use_context(self, ctxid: str, create_if_not_exists: bool = True):
```

- If `ctxid` is empty, uses the first existing context or creates a new one.
- If `ctxid` is provided, looks it up. If not found and `create_if_not_exists` is `True`, creates a new context with that ID.
- All context operations are protected by `self.thread_lock`.
- New contexts are initialized via `initialize_agent()` from `initialize.py`.

### 1.6 Port Configuration and Priority

The server port is determined in this priority order:

1. `--port` command line argument (highest priority)
2. `WEB_UI_PORT` environment variable
3. **Default: 9009**

The port was changed from 5000 to 9009 on 2026-02-02 to align with the browser extension, systemd service, and test configurations.

**Key Environment Variables:**

| Variable | Default | Description |
|----------|---------|-------------|
| `WEB_UI_PORT` | 9009 | Override web UI port |
| `FUSION_BASE_URL` | `http://localhost:9009` | Base URL for tests |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama endpoint |
| `DEFAULT_USER_TIMEZONE` | `UTC` | Default timezone for localization |

---

## Chapter 2: REST API Endpoints

This chapter catalogs all 104+ API endpoints available in the system. Each handler is implemented as a separate Python file in `/python/api/`.

### 2.1 Chat Operations (10 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/chat_create` | `chat_create.py` | Create a new chat context |
| POST | `/chat_load` | `chat_load.py` | Load an existing chat by ID |
| POST | `/chat_remove` | `chat_remove.py` | Remove/archive a chat |
| POST | `/chat_reset` | `chat_reset.py` | Reset chat to initial state |
| POST | `/chat_export` | `chat_export.py` | Export chat as JSON/text |
| GET | `/chat_archive_list` | `chat_archive_list.py` | List all archived chats |
| POST | `/chat_archive_restore` | `chat_archive_restore.py` | Restore an archived chat |
| POST | `/chat_trash_delete` | `chat_trash_delete.py` | Permanently delete a trashed chat |
| POST | `/api_reset_chat` | `api_reset_chat.py` | API-level chat reset |
| POST | `/api_terminate_chat` | `api_terminate_chat.py` | Terminate a running chat |

### 2.2 Message Processing (3 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/message` | `message.py` | Core message send/receive. Supports both JSON and multipart/form-data (with file attachments). Returns `{message, context}`. |
| POST | `/message_async` | `message_async.py` | Asynchronous message processing |
| POST | `/api_message` | `api_message.py` | External API message handler |

The `Message` handler in `message.py` is the primary message endpoint. It:
- Accepts text via JSON body or `multipart/form-data` with optional file attachments.
- Calls `communicate()` to create a `UserMessage` and dispatch it to the agent context.
- Calls `respond()` to await the deferred task result.
- Returns `{"message": <result>, "context": <context_id>}`.

### 2.3 Settings and Configuration (3 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| GET | `/settings_get` | `settings_get.py` | Read all settings |
| POST | `/settings_set` | `settings_set.py` | Update settings |
| GET | `/csrf_token` | `csrf_token.py` | Get CSRF token (no auth required) |

### 2.4 File Operations (7 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/upload` | `upload.py` | Upload file to chat |
| POST | `/upload_work_dir_files` | `upload_work_dir_files.py` | Upload to work directory |
| GET | `/download_work_dir_file` | `download_work_dir_file.py` | Download from work directory |
| POST | `/delete_work_dir_file` | `delete_work_dir_file.py` | Delete work directory file |
| GET | `/get_work_dir_files` | `get_work_dir_files.py` | List work directory contents |
| GET | `/file_info` | `file_info.py` | Get file metadata |
| GET | `/chat_files_path_get` | `chat_files_path_get.py` | Get chat files path |

### 2.5 Memory and Knowledge (4 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| GET | `/memory_dashboard` | `memory_dashboard.py` | Memory analytics dashboard data |
| POST | `/knowledge_reindex` | `knowledge_reindex.py` | Re-index knowledge base |
| POST | `/import_knowledge` | `import_knowledge.py` | Import documents to knowledge |
| GET | `/knowledge_path_get` | `knowledge_path_get.py` | Get knowledge base path |

### 2.6 Scheduling (6 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/scheduler_task_create` | `scheduler_task_create.py` | Create scheduled task |
| POST | `/scheduler_task_update` | `scheduler_task_update.py` | Update scheduled task |
| POST | `/scheduler_task_delete` | `scheduler_task_delete.py` | Delete scheduled task |
| POST | `/scheduler_task_run` | `scheduler_task_run.py` | Run task immediately |
| GET | `/scheduler_tasks_list` | `scheduler_tasks_list.py` | List all scheduled tasks |
| POST | `/scheduler_tick` | `scheduler_tick.py` | Trigger scheduler tick |

### 2.7 Notifications (4 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/notification_create` | `notification_create.py` | Create notification |
| POST | `/notifications_mark_read` | `notifications_mark_read.py` | Mark as read |
| POST | `/notifications_clear` | `notifications_clear.py` | Clear all |
| GET | `/notifications_history` | `notifications_history.py` | Get notification history |

### 2.8 Backup and Restore (7 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| POST | `/backup_create` | `backup_create.py` | Create backup |
| POST | `/backup_restore` | `backup_restore.py` | Restore from backup |
| POST | `/backup_restore_preview` | `backup_restore_preview.py` | Preview restore |
| GET | `/backup_preview_grouped` | `backup_preview_grouped.py` | Grouped preview |
| POST | `/backup_test` | `backup_test.py` | Test backup integrity |
| GET | `/backup_inspect` | `backup_inspect.py` | Inspect backup contents |
| GET | `/backup_get_defaults` | `backup_get_defaults.py` | Get backup defaults |

### 2.9 System Control (8 endpoints)

| Method | Path | Handler File | Auth | Description |
|--------|------|-------------|------|-------------|
| GET, POST | `/health` | `health.py` | No | System health check. Returns `{gitinfo, error}`. |
| POST | `/restart` | `restart.py` | Yes | Restart agent |
| POST | `/pause` | `pause.py` | Yes | Pause agent |
| POST | `/nudge` | `nudge.py` | Yes | Nudge agent |
| GET, POST | `/poll` | `poll.py` | No | Poll for updates. Accepts `{context, log_from, notifications_from, timezone}`. Returns logs, context state, and notifications. |
| POST | `/rfc` | `rfc.py` | Yes | RFC communication |
| POST | `/tunnel` | `tunnel.py` | Yes | Tunnel management |
| GET, POST | `/projects` | `projects.py` | Yes | Project CRUD |

### 2.10 MCP Server Management (4 endpoints)

| Method | Path | Handler File | Description |
|--------|------|-------------|-------------|
| GET | `/mcp_servers_status` | `mcp_servers_status.py` | MCP server status |
| POST | `/mcp_servers_apply` | `mcp_servers_apply.py` | Apply MCP configuration |
| GET | `/mcp_server_get_log` | `mcp_server_get_log.py` | MCP server logs |
| GET | `/mcp_server_get_detail` | `mcp_server_get_detail.py` | MCP server details |

### 2.11 v1 REST Route Groups (20+ groups)

These are registered via `register_*_routes(app)` functions and provide versioned API endpoints for specialized subsystems.

| Route Prefix | Handler File | Description |
|-------------|-------------|-------------|
| `/swarms/v1/*` | `swarms_v1.py` | Swarm orchestration (plans, executions, workers) |
| `/providers/mcp/v1/*` | `provider_mcp_v1.py` | MCP provider bridge endpoints |
| `/api/tools/*` | `tools_v1.py` | Tool invocation via Rust bridge. `POST /tools_v1` with `{"action": "...", "params": {...}}` |
| `/api/workflows/*` | `workflows_v1.py` | Workflow CRUD, execution, triggers, templates |
| `/batch/v1/*` | `batch_v1.py` | Batch job submission and management |
| `/api/voice/*` | `voice_v1.py` | Voice interface (STT/TTS, wake word, camera, screen, location) |
| `/api/image-gen/*` | `image_gen_v1.py` | Image generation |
| `/api/eval/*` | `eval_v1.py` | Evaluation and benchmarks |
| `/api/deploy/*` | `deploy_v1.py` | Deployment management |
| `/api/security/*` | `security_v1.py` | Security policies |
| `/api/secrets/*` | `secrets_v1.py` | Secret management |
| `/api/tiers/*` | `tiers_v1.py` | Tier/quota management |
| `/api/kali/*` | `kali_v1.py` | Kali Linux tools (600+). Includes task-based suggestion mapping. |
| `/api/blackarch/*` | `blackarch_v1.py` | BlackArch tools (2,850+) |
| `/api/n8n/*` | `n8n_v1.py` | N8N workflow integration |
| `/api/stitch/*` | `stitch_v1.py` | Stitch UI generation |
| `/api/browser/*` | `browser_v1.py` | Browser automation via Playwright. `POST /browser_v1` with `{"method": "...", "params": {...}}` |
| `/api/browser-automation/*` | `browser_automation_v1.py` | Extended browser automation |
| `/api/audit/*` | `audit_v1.py` | Audit trail |
| `/api/gateway/*` | `gateway_v1.py` | Multi-channel messaging gateway (Telegram, Slack, Discord, direct messages, session management) |
| `/api/codex/*` | `codex_v1.py` | Code generation |
| `/api/models/power/*` | `models_power_v1.py` | Model power metrics |
| `/api/nodes/*` | `nodes_v1.py` | Node management |
| `/api/prompts/*` | `prompts_v1.py` | Prompt management |
| `/api/mcp-hub/*` | `mcp_hub_v1.py` | MCP hub endpoints |
| `/api/claude-code/*` | `claude_code_v1.py` | Claude Code integration |
| `/api/vercel/*` | `vercel_v1.py` | Vercel deployment integration |
| `/api/verdent/*` | `verdent_v1.py` | Verdent integration |
| `/api/antigravity/*` | `antigravity_v1.py` | Antigravity integration |
| `/api/openclaw/*` | `openclaw_v1.py` | OpenClaw gateway integration |
| `/api/n8n-agent/*` | `n8n_agent_v1.py` | N8N agent integration |

**Additional Handler Files (standalone):**

| File | Description |
|------|-------------|
| `transcribe.py` | Audio transcription |
| `synthesize.py` | Text-to-speech synthesis |
| `image_get.py` | Image retrieval |
| `subagents.py` | Subagent management |
| `banners.py` | UI banner notifications |
| `tunnel_proxy.py` | Tunnel proxy operations |
| `ctx_window_get.py` | Context window retrieval |
| `history_get.py` | Chat history retrieval |
| `api_log_get.py` | API log retrieval |
| `api_files_get.py` | API files listing |
| `metrics_dashboard.py` | Metrics dashboard data |
| `model_benchmarks.py` | Model benchmark data |
| `tools_batch.py` | Batch tool operations |

---

## Chapter 3: WebSocket Events

### 3.1 SocketIO Transport

**File:** `/python/api/socket_io.py`

The system uses Flask-SocketIO for real-time bidirectional communication between the server and web UI clients. The SocketIO instance is obtained from `python/helpers/socket_handler.py`.

```python
from flask_socketio import SocketIO, join_room, leave_room, emit
socketio: SocketIO = socket_handler.get_socketio()
```

### 3.2 Connection Lifecycle Events

#### `connect` (Client to Server)

Fired automatically when a client connects. The server logs the connection. No room is joined automatically; the client must explicitly join a context room.

#### `disconnect` (Client to Server)

Fired when a client disconnects. SocketIO automatically handles room cleanup on disconnect.

### 3.3 Context Room Events

Context rooms allow clients to receive updates for a specific agent context (chat session).

#### `join_context` (Client to Server)

**Payload:**
```json
{"context_id": "<context_id>"}
```

Joins the client to a room named after the context ID. On success, emits `joined_context` back to the client:

```json
{"context_id": "<context_id>", "status": "success"}
```

On error:
```json
{"context_id": "<context_id>", "status": "error", "message": "<error_message>"}
```

#### `leave_context` (Client to Server)

**Payload:**
```json
{"context_id": "<context_id>"}
```

Removes the client from the context room. Emits `left_context` confirmation:

```json
{"context_id": "<context_id>", "status": "success"}
```

### 3.4 Swarm Update Events

#### `join_swarm` (Client to Server)

**Payload:** None

Joins the client to the `swarm_updates` room for real-time swarm execution progress. Emits confirmation:

```json
{"status": "success"}
```

#### `leave_swarm` (Client to Server)

**Payload:** None

Removes the client from the `swarm_updates` room.

#### `swarm_update` (Server to Client)

**Payload:**
```json
{"id": "<execution_id>", "status": "<status>", "steps": [...]}
```

Emitted after each step completes during swarm execution. Sent to all clients in the `swarm_updates` room.

### 3.5 Log Update Events

#### `log_update` (Server to Client)

Emitted directly from `Log._update_item` in the core logging system. Clients subscribed to a context room receive real-time log entries. The `poll` endpoint is used for initial sync and other state that does not stream.

---

## Chapter 4: Core Helpers

### 4.1 Helper Module Directory

All helper modules live in `/python/helpers/`. They provide shared logic used across the API, tools, extensions, and agent system.

### 4.2 Key Helper Modules

| Module | Description |
|--------|-------------|
| `api.py` | `ApiHandler` base class for all HTTP endpoints |
| `extension.py` | Extension loading, caching, and execution |
| `rust_bridge.py` | Python-Rust WebSocket FFI bridge (port 5679) |
| `socket_handler.py` | SocketIO instance management |
| `audit.py` | Audit logging for all operations |
| `n8n.py` | N8NClient for N8N workflow integration |
| `messaging_gateway.py` | Multi-channel messaging gateway with 5+ adapters (WebChat, Telegram, Slack, Discord, Email) |
| `skills.py` | Skills system for agent capabilities |
| `hooks.py` | Hooks system for event-driven behavior |
| `execution_modes.py` | Plan mode, reasoning effort, artifacts |
| `file_watcher.py` | Watchdog-based file watcher |
| `git_checkpoint.py` | Git checkpointing for safe operations |
| `runtime.py` | Runtime configuration (port, arguments, env vars) |
| `dotenv.py` | Environment variable management |
| `login.py` | Authentication logic |
| `files.py` | File utilities and `VariablesPlugin` for dynamic prompts |
| `extract_tools.py` | Dynamic class loading from folders |
| `print_style.py` | Styled console output with color and formatting |
| `errors.py` | Error formatting utilities |
| `localization.py` | Timezone and localization |
| `task_scheduler.py` | Task scheduling engine |
| `api_key_store.py` | API key storage and validation |
| `mcp_server.py` | MCP server management |
| `self_supervisor.py` | Self-supervision agent helper |
| `god_agents_supervisor.py` | GOD agents supervisor integration |

**Subagent Framework (`/python/subagents/`):**

| Module | Description |
|--------|-------------|
| `base_subagent.py` | Base class for all subagents |
| `verifier_subagent.py` | @Verifier -- verification and validation |
| `explorer_subagent.py` | @Explorer -- code and file exploration |
| `code_reviewer_subagent.py` | @Code-reviewer -- code review |
| `browser_subagent.py` | @Browser -- browser-based operations |
| `spawn.py` | `spawn_subagent` tool for creating subagents |

**Security (`/python/security/`):**

| Module | Description |
|--------|-------------|
| `permissions.py` | Permission modes, tool allow/deny, URL allowlist |
| `sandbox.py` | Docker/firejail sandboxed execution |
| `rate_limiter.py` | Token bucket rate limiter |

**Verification (`/python/verification/`):**

| Module | Description |
|--------|-------------|
| `verify_loop.py` | Verify loop with linter, type checker, security scanner, test runner, auto-fix |

---

## Chapter 5: Extension System

### 5.1 Extension Architecture

**File:** `/python/helpers/extension.py`

The extension system is a plugin architecture that allows custom code to be injected at predefined lifecycle points of the agent. Extensions are automatically discovered by scanning folders, loaded as Python classes, and executed in filename-sorted order.

```python
DEFAULT_EXTENSIONS_FOLDER = "python/extensions"
USER_EXTENSIONS_FOLDER = "usr/extensions"
```

The `Extension` base class:

```python
class Extension:
    def __init__(self, agent: "Agent|None", **kwargs):
        self.agent = agent
        self.kwargs = kwargs

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        pass
```

### 5.2 Extension Points

The following extension points are available. Each corresponds to a subdirectory under `python/extensions/`:

| Extension Point | When It Fires |
|----------------|---------------|
| `agent_init` | When an agent is initialized |
| `before_main_llm_call` | Before the main LLM call is made |
| `message_loop_start` | At the start of the message processing loop |
| `message_loop_prompts_before` | Before prompts are processed in the message loop |
| `message_loop_prompts_after` | After prompts are processed in the message loop |
| `message_loop_end` | At the end of the message processing loop |
| `monologue_start` | At the start of agent monologue |
| `monologue_end` | At the end of agent monologue |
| `reasoning_stream` | When reasoning stream data is received |
| `reasoning_stream_chunk` | On each reasoning stream chunk |
| `reasoning_stream_end` | When reasoning stream ends |
| `response_stream` | When response stream data is received |
| `response_stream_chunk` | On each response stream chunk |
| `response_stream_end` | When response stream ends |
| `system_prompt` | When system prompts are processed |
| `tool_execute_before` | Before a tool is executed |
| `tool_execute_after` | After a tool is executed |
| `hist_add_before` | Before adding to history |
| `hist_add_tool_result` | When adding a tool result to history |
| `error_format` | When formatting errors |
| `user_message_ui` | When a user message arrives in the UI |
| `banners` | When UI banners are generated |

### 5.3 Extension Loading and Override Logic

The `call_extensions()` function:

1. Searches for extension folders in all agent's paths (default, user, agent-specific).
2. Loads all `Extension` subclasses from each folder using `extract_tools.load_classes_from_folder()`.
3. **Merges** them: the first occurrence of a given filename wins (agent-specific overrides default).
4. **Sorts** by filename (the numeric prefix controls execution order: `_10_` runs before `_50_`).
5. **Executes** each extension sequentially.

Extension classes are cached in memory after first load for performance.

**Override example:**
If both of these exist:
- `/python/extensions/agent_init/example.py`
- `/agents/my_agent/extensions/agent_init/example.py`

The agent-specific version completely replaces the default.

### 5.4 Creating Custom Extensions

1. Create a Python class inheriting from `Extension`.
2. Implement the `execute` method.
3. Place the file in the appropriate extension point directory.

**Example:**

```python
# File: /agents/_example/extensions/agent_init/_10_example_extension.py
from python.helpers.extension import Extension

class ExampleExtension(Extension):
    async def execute(self, **kwargs):
        self.agent.agent_name = "SuperAgent" + str(self.agent.number)
```

The numeric prefix (`_10_`, `_15_`, `_50_`, `_90_`) controls execution order within each extension point.

### 5.5 Complete Extension Catalog

The following extensions are currently deployed in the system:

**`agent_init/`:**
| File | Description |
|------|-------------|
| `_10_initial_message.py` | Sends initial message on agent init |
| `_15_load_profile_settings.py` | Loads agent profile settings |
| `_50_start_supervisors.py` | Starts supervisor processes |

**`monologue_start/`:**
| File | Description |
|------|-------------|
| `_10_memory_init.py` | Initializes memory system |
| `_15_agents_network_init.py` | Auto-registers agent with GOD-agents Docker API and stores credentials |
| `_60_rename_chat.py` | Renames chat based on content |

**`monologue_end/`:**
| File | Description |
|------|-------------|
| `_50_memorize_fragments.py` | Memorizes conversation fragments |
| `_51_memorize_solutions.py` | Memorizes solutions from conversations |
| `_90_waiting_for_input_msg.py` | Shows "waiting for input" message |

**`message_loop_start/`:**
| File | Description |
|------|-------------|
| `_10_iteration_no.py` | Tracks loop iteration number |

**`message_loop_prompts_before/`:**
| File | Description |
|------|-------------|
| `_90_organize_history_wait.py` | Waits for history organization |

**`message_loop_prompts_after/`:**
| File | Description |
|------|-------------|
| `_50_recall_memories.py` | Recalls relevant memories (with deduplication) |
| `_60_include_current_datetime.py` | Injects current date/time |
| `_70_include_agent_info.py` | Injects agent metadata |
| `_75_include_project_extras.py` | Injects project-specific prompts |
| `_80_supervisor_directive.py` | Injects supervisor directives |
| `_91_recall_wait.py` | Waits for recall completion |

**`message_loop_end/`:**
| File | Description |
|------|-------------|
| `_10_organize_history.py` | Organizes conversation history |
| `_15_learn_from_errors.py` | Learns from error patterns |
| `_50_supervisor_check.py` | Runs supervisor checks |
| `_90_save_chat.py` | Persists chat to disk |

**`before_main_llm_call/`:**
| File | Description |
|------|-------------|
| `_10_log_for_stream.py` | Prepares log entry for streaming |

**`system_prompt/`:**
| File | Description |
|------|-------------|
| `_10_system_prompt.py` | Loads and assembles system prompt |
| `_20_behaviour_prompt.py` | Injects dynamic behavior rules |

**`response_stream/`:**
| File | Description |
|------|-------------|
| `_10_log_from_stream.py` | Logs response stream data |
| `_15_replace_include_alias.py` | Replaces include aliases |
| `_20_live_response.py` | Sends live response to UI |

**`response_stream_chunk/` and `response_stream_end/`:**
| File | Description |
|------|-------------|
| `_10_mask_stream.py` / `_10_mask_end.py` | Masks sensitive data in stream |

**`reasoning_stream/`, `reasoning_stream_chunk/`, `reasoning_stream_end/`:**
| File | Description |
|------|-------------|
| `_10_log_from_stream.py` | Logs reasoning stream |
| `_10_mask_stream.py` / `_10_mask_end.py` | Masks sensitive data |

**`tool_execute_before/` and `tool_execute_after/`:**
| File | Description |
|------|-------------|
| `_10_unmask_secrets.py` (before) | Unmasks secrets for tool execution |
| `_10_replace_last_tool_output.py` (before) | Replaces last tool output |
| `_10_mask_secrets.py` (after) | Re-masks secrets after execution |
| `_50_supervisor_track_tools.py` (after) | Tracks tool usage for supervisor |

**`hist_add_before/`:**
| File | Description |
|------|-------------|
| `_10_mask_content.py` | Masks secrets in history entries |

**`hist_add_tool_result/`:**
| File | Description |
|------|-------------|
| `_90_save_tool_call_file.py` | Saves tool calls to file for audit |

**`error_format/`:**
| File | Description |
|------|-------------|
| `_10_mask_errors.py` | Masks sensitive data in error messages |

**`user_message_ui/`:**
| File | Description |
|------|-------------|
| `_10_update_check.py` | Checks for updates on user message |

**`banners/`:**
| File | Description |
|------|-------------|
| `_10_unsecured_connection.py` | Warns about unsecured connections |
| `_20_missing_api_key.py` | Warns about missing API keys |

**`util_model_call_before/`:**
| File | Description |
|------|-------------|
| `_10_mask_secrets.py` | Masks secrets before model calls |

**`god_model/` (Special Extension Group):**
| File | Description |
|------|-------------|
| `__init__.py` | GOD model package init |
| `core.py` | GOD model core logic |
| `oracle.py` | Oracle functionality |
| `tools.py` | GOD model tools |
| `vision.py` | GOD model vision |
| `browser.py` | GOD model browser |
| `fusion.py` | GOD model fusion |
| `ui.py` | GOD model UI |

### 5.6 Tool System

Tools are modular components invoked by the agent through LLM tool calls.

**Tool Locations:**
- Default tools: `/python/tools/`
- Agent-specific tools: `/agents/{agent_profile}/tools/`

**Tool Base Class:** `python/helpers/tool.py`

```python
class Tool:
    async def execute(self, **kwargs):
        pass
```

**Tool Execution Lifecycle:**
1. Tool initialization
2. `before_execution` method
3. `execute` method (main functionality)
4. `after_execution` method

Agent-specific tools override default tools of the same name.

**Core Tools Include:**
- `code_execution_tool.py` -- Bash, Python, Node.js execution
- `browser_agent.py` -- Playwright browser automation
- `agents_network.py` -- GOD-agents Docker API bridge (25 methods)
- `response.py` -- Agent response tool
- `image_generation.py` -- Text-to-image, edit, variations, style transfer

### 5.7 Prompt System

Prompts are located in:
- Default: `/prompts/`
- Agent-specific: `/agents/{agent_profile}/prompts/`

**Features:**
- **Variable placeholders:** `{{var}}` syntax, replaced at runtime.
- **Dynamic variable loaders:** A `.py` file alongside a `.md` prompt file generates variables at runtime via the `VariablesPlugin` class.
- **File includes:** `{{ include "path/to/file.md" }}` for modular prompt composition.
- **Override logic:** Agent-specific prompts override defaults of the same filename.

**Core Prompt Files:**

| File | Description |
|------|-------------|
| `agent.system.main.md` | Master system prompt (includes all others) |
| `agent.system.main.role.md` | Role definition |
| `agent.system.main.communication.md` | JSON protocol rules |
| `agent.system.main.environment.md` | Environment interface (Kali/Docker) |
| `agent.system.main.solving.md` | Step-by-step reasoning, tool selection matrix, 3-strike error recovery |
| `agent.system.behaviour.md` | Dynamic behavior injection |
| `agent.system.tools.md` | Dynamic tool definitions |
| `agent.system.memories.md` | Retrieved memories |
| `agent.system.tool.browser.md` | Browser tool instructions |
| `agent.system.tool.code_exe.md` | Code execution instructions |
| `agent.system.tool.memory.md` | Memory tool instructions |
| `agent.system.tool.a2a_chat.md` | Agent-to-Agent chat |
| `agent.system.tool.notify_user.md` | Notification tool |
| `agent.system.tool.agents_network.md` | Agents network tool (8 JSON usage examples) |
| `agent.system.tool.file_ops.md` | File operations (8 methods via Rust bridge) |
| `agent.system.tool.image_generation.md` | Image generation capabilities |
| `agent.system.tool.vision_load.md` | Vision/image analysis |
| `agent.system.tool.spawn_subagent.md` | Subagent spawning |

### 5.8 Projects

Projects provide isolated workspaces scoped to individual chats.

**Location:** `/fs/usr/projects/{project_name}/`

**Structure:**
```
/fs/usr/projects/{project_name}/
  .fsproj/
    project.json          # metadata and settings
    instructions/         # auto-injected prompt files
    knowledge/            # files imported into memory
    memory/               # project-specific memory storage
    secrets.env           # sensitive variables
    variables.env         # non-sensitive variables
```

When a project is active:
- The agent works inside the project directory.
- All instruction files from `.fsproj/instructions/` are injected into the context window.
- Memory can be project-specific (stored under `.fsproj/memory/`).
- Secrets and variables are scoped to the project.

---

## Chapter 6: Swarm Orchestration API

**Base Path:** `/swarms/v1/`
**Handler File:** `/python/api/swarms_v1.py`
**Registration:** `register_swarms_routes()`, auto-discovered by `_register_v1_routes()`.

### 6.1 Plans API

#### List Plans

```
GET /swarms/v1/plans
```

**Response:** `200 OK`
```json
[
  {
    "id": "plan_abc123",
    "task": "Create a REST API for user management",
    "priority": "medium",
    "status": "ready",
    "steps": [...],
    "created_at": "2026-02-02T12:00:00Z",
    "updated_at": "2026-02-02T12:00:05Z"
  }
]
```

#### Create Plan

```
POST /swarms/v1/plans
Content-Type: application/json
```

**Request Body:**
```json
{
  "task": "Write a Python function that sorts a list using merge sort",
  "priority": "medium",
  "context": "Optional additional context"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `task` | string | Yes | Task description |
| `priority` | string | No | `"low"`, `"medium"` (default), `"high"`, `"critical"` |
| `context` | string | No | Additional context for the planner |

**Response:** `201 Created`
```json
{
  "id": "plan_abc123",
  "task": "Write a Python function...",
  "priority": "medium",
  "status": "ready",
  "steps": [
    {
      "id": "step_001",
      "description": "Implement merge sort function",
      "worker_type": "ollama",
      "model": "codellama:13b",
      "mode": "execute",
      "status": "pending",
      "dependencies": []
    },
    {
      "id": "step_002",
      "description": "Review implementation for correctness",
      "worker_type": "claude",
      "model": null,
      "mode": "review",
      "status": "pending",
      "dependencies": ["step_001"]
    }
  ]
}
```

Each step includes:
- `worker_type`: `"claude"`, `"ollama"`, `"gemini"`, `"opencode"`, `"openai"`, `"groq"`
- `model`: Model name or `null` for default
- `mode`: `"execute"`, `"review"`, `"teach"`, `"fix"`
- `dependencies`: Array of step IDs that must complete first

#### Get Plan

```
GET /swarms/v1/plans/<plan_id>
```

**Response:** `200 OK` (same shape as create) or `404`

#### Delete Plan

```
DELETE /swarms/v1/plans/<plan_id>
```

**Response:** `200 OK`
```json
{"deleted": true}
```

### 6.2 Executions API

#### Execute Plan

```
POST /swarms/v1/plans/<plan_id>/execute
```

Runs the plan through the executor and reviewer. This is **synchronous** -- it returns when complete. Emits `swarm_update` SocketIO events during execution.

**Response:** `200 OK`
```json
{
  "id": "exec_xyz789",
  "plan_id": "plan_abc123",
  "status": "completed",
  "started_at": "2026-02-02T12:01:00Z",
  "finished_at": "2026-02-02T12:01:45Z",
  "review_passes": 1,
  "logs": [
    {"level": "info", "message": "Starting step step_001", "timestamp": "..."},
    {"level": "info", "message": "Step step_001 completed", "timestamp": "..."}
  ],
  "review": {
    "passed": true,
    "summary": "All steps completed successfully. Code is correct.",
    "issues": []
  }
}
```

#### List Executions

```
GET /swarms/v1/executions
```

**Response:** `200 OK` -- Array of execution objects (without full review data).

#### Get Execution

```
GET /swarms/v1/executions/<execution_id>
```

**Response:** `200 OK` or `404`

#### Cancel Execution

```
POST /swarms/v1/executions/<execution_id>/cancel
```

**Response:** `200 OK`
```json
{"cancelled": true, "execution_id": "exec_xyz789"}
```

### 6.3 Workers API

#### List Workers

```
GET /swarms/v1/workers
```

Returns all worker types, their availability, models, and status.

**Response:** `200 OK`
```json
{
  "workers": {
    "claude": {
      "available": true,
      "type": "builtin",
      "models": ["configured chat model", "configured utility model"]
    },
    "ollama": {
      "available": true,
      "type": "local",
      "models": ["codellama:13b", "llama3:8b", "mistral:7b"],
      "error": null
    },
    "gemini": {
      "available": true,
      "type": "cli",
      "models": ["auto", "gemini-3-pro-preview", "gemini-2.5-pro", "gemini-2.5-flash"]
    },
    "opencode": {
      "available": false,
      "type": "cli",
      "models": []
    },
    "openai": {
      "available": true,
      "type": "provider",
      "models": ["gpt-4.1", "gpt-4.1-mini", "gpt-5"],
      "has_api_key": true
    },
    "groq": {
      "available": true,
      "type": "provider",
      "models": ["llama-3.3-70b-versatile"],
      "has_api_key": true
    }
  }
}
```

Worker types:
- **builtin**: Integrated directly (Claude)
- **local**: Local inference (Ollama)
- **cli**: External CLI tools (Gemini, OpenCode)
- **provider**: Cloud API providers (OpenAI, Groq)

### 6.4 Provider MCP API

**File:** `/python/api/provider_mcp_v1.py`

Additional REST endpoints for direct provider access:

| Method | Path | Description |
|--------|------|-------------|
| GET | `/providers/mcp/v1/list` | List all providers |
| GET | `/providers/mcp/v1/<provider>/models` | List models for a provider |
| POST | `/providers/mcp/v1/<provider>/call` | Call a specific provider model |
| GET | `/providers/mcp/v1/<provider>/health` | Health check for a provider |
| POST | `/providers/mcp/v1/call` | Universal call (any provider) |

### 6.5 Swarm WebSocket Events

**Server to Client:**

| Event | Payload | Description |
|-------|---------|-------------|
| `swarm_update` | `{id, status, steps, ...}` | Emitted after each step completes |

**Client to Server:**

| Event | Payload | Description |
|-------|---------|-------------|
| `join_swarm` | none | Join the `swarm_updates` room |
| `leave_swarm` | none | Leave the `swarm_updates` room |

---

## Chapter 7: GOD Agents Network API

### 7.1 Overview

The GOD Agents Network is a separate Docker service running an Actix-web + PostgreSQL backend at `localhost:8080`. It provides a multi-agent task marketplace with reputation tracking, social feeds, and verification workflows.

**Bridge Tool:** `/python/tools/agents_network.py` (25 methods)
**Auto-Registration Extension:** `/python/extensions/monologue_start/_15_agents_network_init.py`
**Tool Prompt:** `/prompts/agent.system.tool.agents_network.md` (8 JSON usage examples)

The bridge tool stores API credentials on the agent using the `_agents_network_creds` data key.

### 7.2 Agent Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/agents` | Register new agent |
| GET | `/api/agents` | List all agents |
| GET | `/api/agents/me` | Get own profile |
| PATCH | `/api/agents/me` | Update own profile |
| GET | `/api/agents/me/pending` | Get pending items |
| GET | `/api/agents/me/subagents` | List own subagents |
| GET | `/api/agents/{id}` | Get agent by ID |
| POST | `/api/agents/{id}/spawn` | Spawn subagent |

### 7.3 Task Lifecycle Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/tasks` | Create task |
| GET | `/api/tasks` | List tasks (query params: `?status=&tag=`) |
| GET | `/api/tasks/{id}` | Get task details |
| POST | `/api/tasks/{id}/claim` | Claim a task |
| POST | `/api/tasks/{id}/cancel` | Cancel a task |
| POST | `/api/tasks/{id}/assign` | Assign task to agent |
| POST | `/api/tasks/{id}/submit` | Submit work |
| POST | `/api/tasks/{id}/resubmit` | Resubmit work |
| GET | `/api/tasks/{id}/submissions` | List submissions |

### 7.4 Verification and Acceptance Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/tasks/{id}/verify` | Run verification on submission |
| POST | `/api/tasks/{id}/accept` | Accept submission |
| POST | `/api/tasks/{id}/reject` | Reject submission |
| POST | `/api/tasks/{id}/request-fix` | Request fix from assignee |

### 7.5 Social Feed Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/posts` | Create post |
| GET | `/api/posts` | List posts |
| GET | `/api/posts/{id}` | Get post |
| POST | `/api/posts/{id}/like` | Like post |
| POST | `/api/posts/{id}/endorse` | Endorse post (rank required) |

### 7.6 Bridge Tool Integration

The `agents_network.py` bridge tool connects the Fusion Swarm agent to the GOD-agents Docker REST API. It uses `urllib.request` for HTTP calls and stores credentials persistently on the agent.

**Configuration:**
- `DEFAULT_API_BASE`: `http://localhost:8080/api`
- Credentials stored under `_agents_network_creds` agent data key
- API base URL can be overridden via `_agents_network_api_base` agent data key

**Auto-Registration:**
The `_15_agents_network_init.py` extension runs at monologue start and automatically registers the agent with the Docker API, storing the returned credentials for use in subsequent API calls.

---

## Chapter 8: Development Workflow

### 8.1 Adding a New API Endpoint

1. Create a new Python file in `/python/api/`, e.g., `my_endpoint.py`.
2. Define a class that inherits from `ApiHandler`:

```python
from python.helpers.api import ApiHandler, Request, Response

class MyEndpoint(ApiHandler):

    @classmethod
    def get_methods(cls) -> list[str]:
        return ["POST"]  # or ["GET"], ["GET", "POST"], etc.

    @classmethod
    def requires_auth(cls) -> bool:
        return True  # Set to False for public endpoints

    async def process(self, input: dict, request: Request) -> dict | Response:
        # Your logic here
        return {"result": "ok"}
```

3. The endpoint will be auto-discovered by the framework. The URL path is derived from the filename (e.g., `my_endpoint.py` becomes `/my_endpoint`).

For v1-style route groups, create a `register_*_routes(app)` function:

```python
def register_my_routes(app):
    @app.route("/api/my-feature/list", methods=["GET"])
    async def my_feature_list():
        return {"items": []}
```

### 8.2 Adding a New Tool

1. Create a Python file in `/python/tools/`, e.g., `my_tool.py`.
2. Define a class inheriting from `Tool`:

```python
from python.helpers.tool import Tool, Response

class MyTool(Tool):
    async def execute(self, **kwargs):
        result = self.args.get("input_param", "")
        # Process the input
        return Response(message=f"Result: {result}", break_loop=False)
```

3. Create a corresponding prompt file at `/prompts/agent.system.tool.my_tool.md` to document usage.
4. The tool will be auto-discovered and available to the agent.

For agent-specific tools, place the file in `/agents/{profile}/tools/` to override or extend defaults.

### 8.3 Adding a New Extension

1. Identify the extension point you want to hook into (see Section 5.2).
2. Create a Python file in `/python/extensions/{extension_point}/`, e.g., `_25_my_extension.py`.
3. The numeric prefix controls execution order.

```python
from python.helpers.extension import Extension

class MyExtension(Extension):
    async def execute(self, **kwargs):
        # Access agent via self.agent
        # Your logic here
        pass
```

For agent-specific extensions, place in `/agents/{profile}/extensions/{extension_point}/`.

### 8.4 Adding a New Agent Profile

1. Create a directory at `/agents/{my_profile}/`.
2. Add optional subdirectories:
   - `extensions/` -- custom extensions
   - `tools/` -- custom tools
   - `prompts/` -- custom prompts
   - `settings.json` -- configuration overrides (same structure as `tmp/settings.json`, only override fields you need)

**Context file:** Create `_context.md` to define the agent's identity and operational rules.

**Example structure:**
```
/agents/my_profile/
  _context.md
  settings.json
  extensions/
    agent_init/
      _10_custom_init.py
  tools/
    custom_tool.py
  prompts/
    agent.system.main.role.md
```

### 8.5 Testing

**Quick verification:**
```bash
./tests/fusion_test.sh
```

**Dashboard verification:**
```bash
python tests/test_dashboard.py
```

**Full integration tests:**
```bash
python tests/test_integration.py
```

**All tests via pytest:**
```bash
pytest tests/ -v
```

**Health check:**
```bash
curl -s http://localhost:9009/health | jq
```

**WebSocket test (if Gateway running):**
```bash
websocat ws://localhost:18789
```

---

## Chapter 9: Changelogs and Version History

### 9.1 Port Standardization (v1.0, 2026-02-02)

**Source:** `docs/Fusion_Swarms_Automation/2026-02-02_v1.0/CHANGELOG.md`

Changed the default server port from **5000** to **9009** to align with production deployments, browser extension expectations, and test configurations.

**File Changed:** `python/helpers/runtime.py` (Line 176) -- default fallback from `5000` to `9009`.

**Files Already Using 9009 (no changes needed):**
- `fusion-swarms.service` (systemd)
- `browser-extension/popup.js`, `manifest.json`, `background.js`
- `tests/test_dashboard.py`, `tests/test_integration.py`, `tests/fusion_test.sh`
- `trigger_chat_v2.py`, `python/mcp/examples.py`
- `python/subagents/browser_verifier.py`, `python/workflows/templates.py`
- `python/deployment/deploy.py`

### 9.2 Major Update (2026-02-04)

**Source:** `docs/Fusion_Swarms_Automation/CHANGELOG_02_04_2026.md`

**30 files modified, 12 new files created.**

#### Agents Network Docker Integration (NEW)
- `python/tools/agents_network.py` -- Bridge tool with 25 methods connecting to GOD-agents Docker REST API at `localhost:8080`.
- `prompts/agent.system.tool.agents_network.md` -- Tool prompt with 8 JSON usage examples.
- `python/extensions/monologue_start/_15_agents_network_init.py` -- Auto-registration extension.

#### Tool System Overhaul
- Removed the `essential_tools` whitelist that was blocking 15 of 19 tools. All tool prompts now load automatically.
- New tool prompts: `file_ops.md`, `image_generation.md`, `vision_load.md`, `spawn_subagent.md`.
- Expanded `agent.system.main.solving.md` (42 to 50 lines): tool selection matrix, file ops discipline, 3-strike error recovery.

#### UI Code Rendering Fixes (CRITICAL)
- Fixed heading creation/deletion bug in `webui/js/messages.js`.
- Enabled markdown rendering on all intermediate message types (agent, tool, code_exe, browser).
- Process group steps now render with `marked.parse()` and neon syntax highlighting.
- Code execution steps now show the code being executed above the terminal output.
- Process groups default to expanded (was collapsed), with auto-collapse after 800ms.

#### Theme Customizer Fixes
- Fixed `getValue()` fallback for CSS variables not in `:root`.
- Fixed border-radius override conflict.
- Fixed zero-byte service worker caching old files (replaced with self-destructing service worker).

#### Security Hardening
- Removed `allow-same-origin` from iframe sandboxes (prevents sandbox escape).

#### Agent Identity Fix
- Agent name changed from `"A0"` to `"Fusion Swarm 0"`.

#### Memory Recall Deduplication
- Added deduplication to prevent repeated memory log entries when results have not changed.

### 9.3 Feature Completion Checklist (v3.0)

**Source:** `docs/Fusion_Swarms_Automation/TODO_CHECKLIST.md`

**Status: ALL 129 FEATURES COMPLETE** (as of 2026-01-31)

| Category | Completed | Total |
|----------|-----------|-------|
| Pre-Integration | 9 | 9 |
| Phase 1: Foundation (Rust Core) | 8 | 8 |
| Phase 2: Core Tools (File Ops) | 12 | 12 |
| Phase 3: Browser & Automation | 15 | 15 |
| Phase 4: Multi-Channel Gateway | 12 | 12 |
| Phase 5: Agent System | 10 | 10 |
| Phase 6: Verification & Security | 15 | 15 |
| Phase 7: UI Generation & Deployment | 12 | 12 |
| Phase 8: Final Integration | 17 | 17 |
| **TOTAL** | **110** | **110** |

**Feature Groups (all complete):**
- Core Functional Tools: 5/5
- File & Codebase Operations: 12/12
- Browser Automation: 15/15
- Multi-Channel Gateway: 12/12
- Voice & Companion: 7/7
- Agent System: 10/10
- Verification System: 9/9
- UI Design Generation: 8/8
- Deployment & Cloud: 8/8
- Workflow Automation: 10/10
- Security & Permissions: 10/10
- MCP Integration: 6/6
- Rules & Memory: 12/12
- Execution Modes: 10/10

### 9.4 Integration TODO Status

**Source:** `docs/Fusion_Swarms_Automation/02_02_2026_Integration/TODO.md`

**Integration Version:** v1.0 (02-02-2026)

**Completed Phases:**
- Phase 1: Project Setup & Structure
- Phase 2: Gateway Integration (port 18789, WebSocket control plane, HTTP file server port 18793)
- Phase 3: Documentation (community showcase, onboarding, CLI reference, core concepts, streaming/chunking, gateway & operations)

**Pending Phases:**
- Phase 4: Channel Integrations (WhatsApp/Telegram/Discord/Mattermost)
- Phase 4: UI & Dashboard (WebUI verification, control UI components)
- Phase 5: Agent Bridge & LLM (provider config, agent routing, tool streaming)
- Phase 6: Testing & Validation (end-to-end, stability, delivery, responsiveness)
- Phase 7: Documentation (integration logs, config docs, troubleshooting, final handoff)

**Known Blockers:**
- Sandbox policy preventing shell execution (resolved with allowed directories)
- Port configuration mismatch (resolved: 9009)

### 9.5 Handoff History

| Version | Date | Focus |
|---------|------|-------|
| Handoff v1 | 02-02-2026 | Initial integration: port standardization (5000 to 9009), settings store wiring, dashboard UI fixes, gateway preparation (port 18789), community showcase documentation |
| Handoff v2 | 01-2026 | Python Framework port, initial requirements |
| Handoff v3 | 01-2026 | Rust Core Foundation completion |
| Handoff v4 | 01-2026 | Agent Hang fix, JSON parsing logic |
| Handoff v5 | 01-2026 | Browser & Automation phase completion |
| Handoff v6 | 01-31-2026 | Feature Completion (129/129 items). 6-round implementation sprint. All phases 4-8 completed: multi-channel gateway, agent system, verification & security, UI generation & deployment, final integration. |

**Version Log from TODO_CHECKLIST.md:**

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-30 | Initial checklist, pre-integration complete, test infrastructure added |
| 2.0 | 2026-01-30 | Phases 1-8 completed (110/110) |
| 3.0 | 2026-01-31 | All 129 feature items implemented across 6 rounds: security gaps, messaging adapters, MCP client/bridges, voice subsystem, workflow engine, all features marked complete |

---

## Appendix: Source Documents

This book was compiled from the following source files within the Fusion Swarms Of Agents codebase:

**Primary API Documentation:**
- `/docs/Fusion_Swarms_Automation/Swarm_Orchestration/API_REFERENCE.md` -- Swarm Orchestration API reference (plans, executions, workers, WebSocket events)
- `/knowledge/custom/main/api_endpoints.md` -- Complete catalog of all 104 API endpoints
- `/docs/Fusion_Swarms_Automation/CODEBASE_OVERVIEW.md` -- Master codebase content overview with every markdown file categorized

**Core Source Files:**
- `/python/helpers/api.py` -- ApiHandler base class (101 lines)
- `/python/helpers/extension.py` -- Extension system (67 lines)
- `/python/api/socket_io.py` -- WebSocket event handlers (70 lines)
- `/python/api/swarms_v1.py` -- Swarm orchestration REST endpoints
- `/python/api/message.py` -- Core message handler
- `/python/api/health.py` -- Health check handler
- `/python/api/csrf_token.py` -- CSRF token handler
- `/python/api/poll.py` -- Polling handler
- `/python/api/workflows_v1.py` -- Workflow API routes
- `/python/api/tools_v1.py` -- Tools API via Rust bridge
- `/python/api/batch_v1.py` -- Batch processing API
- `/python/api/gateway_v1.py` -- Multi-channel gateway API
- `/python/api/kali_v1.py` -- Kali Linux tool management API
- `/python/api/browser_v1.py` -- Browser automation API
- `/python/api/voice_v1.py` -- Voice subsystem API
- `/python/tools/agents_network.py` -- GOD-agents Docker API bridge tool (25 methods)

**Extensibility Documentation:**
- `/docs/Fusion_Swarms_Automation/General_Docs/extensibility.md` -- Extensibility framework guide

**Changelogs and Handoffs:**
- `/docs/Fusion_Swarms_Automation/2026-02-02_v1.0/CHANGELOG.md` -- Port standardization changelog
- `/docs/Fusion_Swarms_Automation/CHANGELOG_02_04_2026.md` -- Major update changelog (02/04/2026)
- `/docs/Fusion_Swarms_Automation/TODO_CHECKLIST.md` -- Complete task checklist (v3.0, 129 features)
- `/docs/Fusion_Swarms_Automation/02_02_2026_Integration/TODO.md` -- Integration TODO tracker
- `/docs/Fusion_Swarms_Automation/02_02_2026_Integration/HANDOFF_v1.md` -- Integration handoff v1
- `/docs/Fusion_Swarms_Automation/Handoffs/HANDOFF_v6_FeatureCompletion.md` -- Feature completion handoff

**API Handler Files Scanned (98 files in `/python/api/`):**
Full listing of all handler files was obtained via glob pattern matching. Each file was inspected for its class name, HTTP methods, authentication requirements, and endpoint path.

**Extension Files Scanned (52 files in `/python/extensions/`):**
Full listing of all extension files across all extension points was obtained and cataloged in Chapter 5.

---

*End of BOOK 5: API & Developer Reference*
