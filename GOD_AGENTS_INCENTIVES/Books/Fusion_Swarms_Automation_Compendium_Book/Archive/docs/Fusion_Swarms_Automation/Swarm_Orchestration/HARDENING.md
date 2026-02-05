# Phase 10: Hardening, Persistence & Reliability

Changes made to harden the swarm orchestration system for production use.

## 10a: Code Quality Fixes

### review.py — Escalation Strategy Clarity

The `fix_issues()` method uses an intentional escalation pattern:
- Attempts 0 to MAX_FIX_ATTEMPTS-1: uses cheap OllamaWorker
- After MAX_FIX_ATTEMPTS: escalates to ClaudeWorker

The worker dispatch was refactored from an indirect `worker_map.get()` fallback pattern to explicit `if/else` with a comment explaining the escalation strategy.

### planner.py — Return Type Documentation

`_pick_provider_model()` returns a single-element tuple `("provider/model",)`. The docstring was updated to document this return contract and explain that callers access `[0]` to get the provider/model string.

## 10b: Disk Persistence

### Problem

`SwarmStorage` used in-memory dicts only. All plans and executions were lost on server restart.

### Solution

**File:** `python/swarms/storage.py`

- Persists to `tmp/swarms/plans/{id}.json` and `tmp/swarms/executions/{id}.json`
- **Write-through**: Every `save_plan()` and `save_execution()` immediately writes to disk
- **Lazy-load**: First access triggers `_load_from_disk()` which reads all JSON files
- **Delete propagation**: `delete_plan()` and `delete_execution()` remove the JSON file
- **Error tolerance**: Corrupted JSON files are logged and skipped, not fatal

**File:** `python/swarms/models.py`

- Added `SwarmExecution.from_dict()` classmethod for deserialization
- Re-links plan references during load (execution -> plan by plan_id)

### Directory Structure

```
tmp/
  swarms/
    plans/
      {plan_id}.json
      ...
    executions/
      {execution_id}.json
      ...
```

### Behavior

| Operation | Disk Action |
|-----------|-------------|
| `save_plan(plan)` | Writes `plans/{id}.json` |
| `save_execution(exec)` | Writes `executions/{id}.json` |
| `delete_plan(id)` | Removes `plans/{id}.json` |
| `delete_execution(id)` | Removes `executions/{id}.json` |
| First `get_*` or `list_*` call | Loads all JSON files from both dirs |
| Server restart | Lazy-loads from disk on first access |

## 10c: Execution Timeout & Cancellation

### Problem

Executions could run indefinitely if a worker hung or a model took too long. The cancel API endpoint set the status but running steps were not aware.

### Solution

**File:** `python/swarms/config.py`

- Added `EXECUTION_TIMEOUT` (env: `SWARM_EXECUTION_TIMEOUT`, default 600 seconds / 10 minutes)
- Set to 0 to disable the timeout

**File:** `python/swarms/executor.py`

**Execution-level timeout:**
- A `deadline` is computed at execution start: `time.monotonic() + EXECUTION_TIMEOUT`
- Before each step, the executor checks if the deadline has passed
- If expired, all remaining steps are marked SKIPPED and execution is marked FAILED
- The remaining time budget is passed to each step's `asyncio.wait_for()`

**Step-level timeout:**
- `_execute_step()` now accepts an optional `timeout` parameter
- Worker coroutines are wrapped with `asyncio.wait_for(coro, timeout=remaining)`
- `asyncio.TimeoutError` is caught and converted to a step error

**Cancellation propagation:**
- The executor checks `execution.status == PlanStatus.CANCELLED` before each step and between retries
- `_cancel_remaining()` marks all pending/running steps as SKIPPED
- The cancel REST endpoint (`POST /swarms/v1/executions/{id}/cancel`) sets the status flag, which the executor picks up on the next loop iteration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SWARM_EXECUTION_TIMEOUT` | 600 | Max seconds for entire execution. 0 = no limit. |
| `SWARM_WORKER_TIMEOUT` | 300 | Per-worker call timeout (used by individual workers) |
| `SWARM_GEMINI_TIMEOUT` | 180 | Gemini CLI subprocess timeout |
| `SWARM_OPENCODE_TIMEOUT` | 180 | OpenCode CLI subprocess timeout |
| `OLLAMA_TIMEOUT` | 120 | Ollama HTTP API timeout |

## 10d: Health Check Endpoint

### Endpoint

```
GET /swarms/v1/health
```

### What It Checks

| Component | Check |
|-----------|-------|
| Storage | SwarmStorage singleton initialized, counts plans + executions |
| Planner | SwarmPlanner instantiates without error |
| Executor | SwarmExecutor instantiates without error |
| Reviewer | SwarmReviewer instantiates without error |
| Ollama | `ollama_list()` returns without error, counts models |
| Providers | `list_all_providers()` returns, counts total and configured |
| Workers | `get_worker_availability()` returns claude/ollama/gemini/opencode status |

### Response

**200 OK** — all components healthy:
```json
{
  "healthy": true,
  "checks": {
    "storage": {"ok": true, "plans": 3, "executions": 7},
    "planner": {"ok": true},
    "executor": {"ok": true},
    "reviewer": {"ok": true},
    "ollama": {"ok": true, "models": 5, "error": null},
    "providers": {"ok": true, "total": 34, "configured": 8},
    "workers": {"claude": true, "ollama": true, "gemini": true, "opencode": false}
  }
}
```

**503 Service Unavailable** — one or more components failed:
```json
{
  "healthy": false,
  "checks": {
    "storage": {"ok": true, ...},
    "executor": {"ok": false, "error": "ModuleNotFoundError: ..."}
  }
}
```

## Files Changed in Phase 10

| File | Change |
|------|--------|
| `python/swarms/review.py` | Clarified worker escalation dispatch |
| `python/swarms/planner.py` | Updated `_pick_provider_model` docstring |
| `python/swarms/storage.py` | Full rewrite: added JSON disk persistence with lazy-load |
| `python/swarms/models.py` | Added `SwarmExecution.from_dict()` |
| `python/swarms/config.py` | Added `EXECUTION_TIMEOUT` |
| `python/swarms/executor.py` | Added timeout, cancellation propagation, `_cancel_remaining()` |
| `python/api/swarms_v1.py` | Added `GET /swarms/v1/health` endpoint |
