# Swarm Orchestration Architecture

## Core Concepts

### Data Models (`python/swarms/models.py`)

**Enums:**

| Enum | Values | Purpose |
|------|--------|---------|
| `WorkerType` | claude, ollama, gemini, opencode, provider | Which system executes a step |
| `WorkerMode` | execute, teach, fix, review | What the worker is doing |
| `StepStatus` | pending, running, completed, failed, skipped | Per-step progress |
| `PlanStatus` | draft, ready, executing, completed, failed, cancelled | Plan lifecycle |

**Dataclasses:**

- `SwarmStep` - A single unit of work: description, worker_type, model, mode, status, result, error, retries, dependencies
- `SwarmPlan` - A collection of steps: id, task description, priority, steps list, status, timestamps
- `SwarmExecution` - A running/completed plan: id, plan reference, status, logs, review_passes, timestamps

All dataclasses have `to_dict()` and `from_dict()` for JSON serialization.

### Storage (`python/swarms/storage.py`)

Thread-safe singleton `SwarmStorage` with in-memory dicts:
- `_plans: Dict[str, SwarmPlan]` - all created plans
- `_executions: Dict[str, SwarmExecution]` - all executions
- Protected by `threading.Lock` for concurrent access

Methods: `save_plan`, `get_plan`, `list_plans`, `delete_plan`, `save_execution`, `get_execution`, `list_executions`

### Configuration (`python/swarms/config.py`)

- `OLLAMA_HOST` - Ollama API base URL (default `http://localhost:11434`)
- `DEFAULT_TIMEOUT` - Worker timeout in seconds
- `MAX_RETRIES` - Per-step retry limit (default 3)
- `get_worker_availability()` - Checks which workers are available (Ollama running, Gemini/OpenCode in PATH, API keys set)
- `get_opencode_models()` - Reads `~/opencode-working-models.txt`
- `get_available_providers()` - Discovers all 30+ provider adapters and their API key status

## Data Flow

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
       |     |-- Dispatches to worker: ClaudeWorker / OllamaWorker / GeminiWorker / OpenCodeWorker / ProviderWorker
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

## Component Interactions

```
                    +-----------------+
                    |   Agent (tool)  |
                    |   REST API      |
                    +--------+--------+
                             |
                    +--------v--------+
                    |  SwarmPlanner   |
                    |  (task -> plan) |
                    +--------+--------+
                             |
                    +--------v--------+
                    |  SwarmExecutor  |
                    |  (plan -> exec) |
                    +--------+--------+
                             |
          +------------------+------------------+
          |          |          |        |       |
    +-----v--+ +----v---+ +---v----+ +-v-----+ +--v------+
    | Claude  | | Ollama | | Gemini | |OpenCde| |Provider |
    | Worker  | | Worker | | Worker | |Worker | | Worker  |
    +---------+ +--------+ +--------+ +-------+ +---------+
                             |
                    +--------v--------+
                    |  SwarmReviewer  |
                    |  (review+fix)  |
                    +-----------------+
                             |
                    +--------v--------+
                    |  SwarmStorage   |
                    |  (persist)      |
                    +-----------------+
                             |
                    +--------v--------+
                    |   SocketIO      |
                    | (swarm_update)  |
                    +-----------------+
```

## Startup Sequence

In `initialize.py` -> `initialize_swarm_mcp()`, called from `run_ui.py` -> `init_a0()`:

1. Register Ollama MCP tools (`ollama_list`, `ollama_call`) in the MCP Hub
2. Register Provider Bridge MCP tools (universal `provider_call`, per-provider `{name}_call`) in the MCP Hub
3. Initialize `SwarmStorage` singleton

The V1 API routes (`python/api/swarms_v1.py`) are auto-discovered by `_register_v1_routes()` which scans `python/api/*_v1.py` for `register_*_routes()` functions.

## Thread Safety

- `SwarmStorage` uses `threading.Lock` for all read/write operations
- Workers are stateless - each execution creates fresh worker instances
- SocketIO events are emitted from any thread via `get_socketio().emit()`
- Planner and Reviewer use `async` for non-blocking LLM calls
