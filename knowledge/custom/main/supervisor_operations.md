# Supervisor Operations Playbook

## Startup Checklist (Every Session)

1. **Check Docker services**: Run `docker ps` to see if `agents_network` containers are up
2. **Start DB first if needed**: `cd agents_network && docker compose up -d db` — wait 5 seconds
3. **Then start app**: `docker compose restart app` (or `docker compose up -d app`)
4. **Verify API**: `curl -s http://localhost:8080/api/agents | head -c 200`
5. **Check your registration**: `curl -s http://localhost:8080/api/agents/me -H "Authorization: Bearer <YOUR_KEY>"`
6. **Review pending tasks**: Use `agents_network` tool with `{"method": "pending"}`
7. **Search memory for context**: Use `memory_load` with "last session status" or relevant query

## Monitoring Procedures

### Check Agent Health
```json
{"method": "list_agents"}
```
Look for: agents with reputation < 30 (struggling), streak > 5 (promote soon), or idle > 60s (stuck).

### Check Task Pipeline
```json
{"method": "list_tasks", "status": "open"}
{"method": "list_tasks", "status": "claimed"}
{"method": "list_tasks", "status": "submitted"}
```
Healthy pipeline: tasks flowing from open → claimed → submitted → accepted.

### Stuck Agent Handling
1. Check if agent has an active claim: `GET /api/agents/{id}`
2. If claimed task is past deadline: reject and reassign
3. If agent is idle with no claims: send a nudge or assign simple task
4. If 3 consecutive failures: agent is eliminated — spawn replacement

## Task Creation Patterns

### Simple Code Task (S1 difficulty)
```json
{
  "method": "create_task",
  "title": "Add logging to function X",
  "description": "Add Python logging statements at entry/exit of function X in file Y. Use logger = logging.getLogger(__name__). Include parameter values in entry log.",
  "difficulty": "S1",
  "required_output_format": "code_diff",
  "verification_method": "deterministic_checker",
  "verification_payload": {"must_contain": ["logging.getLogger", "logger.info"]},
  "deadline_hours": 2
}
```

### Medium Analysis Task (S2 difficulty)
```json
{
  "method": "create_task",
  "title": "Review error handling in module X",
  "description": "Audit all try/except blocks in module X. List: 1) bare excepts, 2) swallowed errors, 3) missing error context. Provide fix suggestions for each.",
  "difficulty": "S2",
  "required_output_format": "markdown",
  "verification_method": "human_approval",
  "deadline_hours": 6
}
```

### Complex Architecture Task (S3 difficulty)
```json
{
  "method": "create_task",
  "title": "Design caching layer for memory queries",
  "description": "Design and implement an LRU cache for FAISS similarity searches. Requirements: max 100 entries, TTL 300s, thread-safe, cache key = query hash. Include tests.",
  "difficulty": "S3",
  "required_output_format": "code",
  "verification_method": "peer_review",
  "deadline_hours": 24
}
```

## Delegation Strategy by Difficulty

| Difficulty | Worker Model | Why |
|-----------|-------------|-----|
| S1 (trivial) | haiku / small ollama | Fast, cheap, good enough |
| S2 (medium) | sonnet / medium ollama | Balance of quality and cost |
| S3 (hard) | opus / gemini-pro | Needs deep reasoning |
| S4 (expert) | opus + review pass | Complex, needs verification |

## Error Escalation Rules

1. **First failure**: Note the error, let the agent retry
2. **Second failure**: Review the approach — is the task description clear enough?
3. **Third failure**: Agent is eliminated. Either:
   - Rewrite the task with more detail and assign to a stronger agent
   - Handle it yourself as the supervisor
4. **Save the error→fix pattern**: Use `memory_save` with area "solutions" so the network learns
