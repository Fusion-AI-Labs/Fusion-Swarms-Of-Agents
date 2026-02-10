# Swarm Orchestration API Reference

All endpoints are under `/swarms/v1/`. Registered via `register_swarms_routes()` in `python/api/swarms_v1.py`, auto-discovered by `_register_v1_routes()`.

## Plans

### List Plans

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

### Create Plan

```
POST /swarms/v1/plans
Content-Type: application/json
```

**Request body:**
```json
{
  "task": "Write a Python function that sorts a list using merge sort",
  "priority": "medium",
  "context": "Optional additional context"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| task | string | yes | Task description |
| priority | string | no | "low", "medium" (default), "high", "critical" |
| context | string | no | Additional context for the planner |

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

### Get Plan

```
GET /swarms/v1/plans/<plan_id>
```

**Response:** `200 OK` (same shape as create) or `404`

### Delete Plan

```
DELETE /swarms/v1/plans/<plan_id>
```

**Response:** `200 OK`
```json
{"deleted": true}
```

## Executions

### Execute Plan

```
POST /swarms/v1/plans/<plan_id>/execute
```

Runs the plan through the executor and reviewer. Returns when complete (synchronous). Emits `swarm_update` SocketIO events during execution.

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

### List Executions

```
GET /swarms/v1/executions
```

**Response:** `200 OK` - Array of execution objects (without full review data).

### Get Execution

```
GET /swarms/v1/executions/<execution_id>
```

**Response:** `200 OK` or `404`

### Cancel Execution

```
POST /swarms/v1/executions/<execution_id>/cancel
```

**Response:** `200 OK`
```json
{"cancelled": true, "execution_id": "exec_xyz789"}
```

## Workers

### List Workers

```
GET /swarms/v1/workers
```

Returns all worker types and their availability, models, and status.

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

## Provider MCP API (`python/api/provider_mcp_v1.py`)

Additional REST endpoints for direct provider access:

```
GET  /providers/mcp/v1/list                    # List all providers
GET  /providers/mcp/v1/<provider>/models        # List models for provider
POST /providers/mcp/v1/<provider>/call          # Call provider model
GET  /providers/mcp/v1/<provider>/health        # Health check
POST /providers/mcp/v1/call                     # Call any provider (universal)
```

## WebSocket Events

### Server -> Client

| Event | Payload | Description |
|-------|---------|-------------|
| `swarm_update` | `{id, status, steps, ...}` | Emitted after each step completes |

### Client -> Server

| Event | Payload | Description |
|-------|---------|-------------|
| `join_swarm` | none | Join the swarm_updates room |
| `leave_swarm` | none | Leave the swarm_updates room |
