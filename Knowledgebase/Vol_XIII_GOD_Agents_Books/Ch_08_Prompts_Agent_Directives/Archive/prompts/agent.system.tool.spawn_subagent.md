## spawn_subagent — Spawn Specialized Subagents

Create independent subagents with specialized roles for parallel or focused work.

### Difference from call_subordinate
- `call_subordinate`: Creates a child agent in the current hierarchy. The child shares context and reports back.
- `spawn_subagent`: Creates an independent agent with its own context. Better for parallel tasks that don't need shared state.

### Available Subagent Types

| Type | Purpose |
|------|---------|
| `verifier` | Verify results, check assertions, validate outputs |
| `explorer` | Explore codebases, research topics, gather information |
| `code_reviewer` | Review code for bugs, style, security, performance |
| `browser` | Web browsing, form filling, scraping, automation |

### Usage

#### Spawn a verifier
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "verifier",
    "task": "Verify that the API endpoint /api/users returns valid JSON with 'id', 'name', 'email' fields"
  }
}
```

#### Spawn an explorer
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "explorer",
    "task": "Find all files in the project that handle authentication and list their purposes"
  }
}
```

#### Spawn a code reviewer
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "code_reviewer",
    "task": "Review /src/auth/login.py for security vulnerabilities and suggest fixes"
  }
}
```

#### Spawn a browser agent
```json
{
  "tool_name": "spawn_subagent",
  "tool_args": {
    "type": "browser",
    "task": "Navigate to https://example.com/docs and extract the API reference table"
  }
}
```

### When to Use
- Use `spawn_subagent` when you need **parallel** independent work on separate subtasks.
- Use `call_subordinate` when you need a child agent that **reports back** results to you directly.
- Prefer subagents for tasks that are self-contained and don't need your ongoing context.
- Each subagent type has optimized prompts and tool access for its specialty.
