# Agent Tools for Swarm Orchestration

The agent becomes aware of swarm tools through the prompt system. Two tools are available:

## How It Works

### Discovery Chain

```
python/tools/swarm_orchestrate.py        <-- Tool class (auto-loaded by name)
python/tools/swarm_status.py             <-- Tool class (auto-loaded by name)
        |
prompts/agent.system.tool.swarm_orchestrate.md   <-- Description shown to agent
prompts/agent.system.tool.swarm_status.md        <-- Description shown to agent
        |
prompts/agent.system.tools.py            <-- Lists these in essential_tools[]
        |
python/extensions/system_prompt/_10_system_prompt.py  <-- Builds system prompt
        |
Agent receives system prompt with tool descriptions and usage examples
```

### Key File: `prompts/agent.system.tools.py`

The `BuidToolsPrompt` plugin reads `agent.system.tool.*.md` files but filters to only **essential** tools. The swarm tools are included in this list:

```python
essential_tools = [
    "agent.system.tool.response.md",
    "agent.system.tool.code_exe.md",
    "agent.system.tool.swarm_orchestrate.md",
    "agent.system.tool.swarm_status.md",
]
```

### Key File: `prompts/agent.system.tool.swarm_orchestrate.md`

Describes the tool to the agent:
- What it does (delegates complex multi-step tasks to swarm)
- When to use it (multi-file code gen, research + implementation, refactoring)
- How priority affects model selection
- JSON usage examples

### Key File: `prompts/agent.system.tool.swarm_status.md`

Describes the status query tool:
- List recent executions (no args)
- Get detailed execution by ID
- JSON usage examples

## Tool: swarm_orchestrate

**Class:** `SwarmOrchestrate` in `python/tools/swarm_orchestrate.py`
**Inherits:** `Tool` base class from `python/helpers/tool.py`

### Arguments

| Arg | Type | Required | Description |
|-----|------|----------|-------------|
| task | string | yes | Description of the task to orchestrate |
| priority | string | no | "low", "medium" (default), "high", "critical" |

### What It Does

1. Creates a `SwarmPlan` via `SwarmPlanner.create_plan()`
2. Saves plan to `SwarmStorage`
3. Executes plan via `SwarmExecutor.execute_plan()`
4. Reviews execution via `SwarmReviewer.review_execution()`
5. If review fails, attempts `SwarmReviewer.fix_issues()` then re-reviews
6. Returns formatted result with step-by-step status and final output

### Response Format

```
Swarm Execution: completed
Plan ID: plan_abc123
Execution ID: exec_xyz789
Steps: 3

  [OK] Implement merge sort function (ollama:codellama:13b)
  [OK] Write unit tests (opencode:openai/codex-mini-latest)
  [OK] Review implementation (claude:default)

Review: PASSED

--- Result ---
<last completed step's output, truncated to 3000 chars>
```

### Agent Usage Example

```json
{
    "thoughts": [
        "This task requires multiple implementation steps...",
        "I'll delegate to the swarm orchestrator..."
    ],
    "headline": "Delegating task to swarm orchestrator",
    "tool_name": "swarm_orchestrate",
    "tool_args": {
        "task": "Create a caching layer for the API with TTL support and cache invalidation",
        "priority": "medium"
    }
}
```

## Tool: swarm_status

**Class:** `SwarmStatus` in `python/tools/swarm_status.py`
**Inherits:** `Tool` base class from `python/helpers/tool.py`

### Arguments

| Arg | Type | Required | Description |
|-----|------|----------|-------------|
| execution_id | string | no | Specific execution ID. If omitted, lists recent executions. |

### Response Format (list mode)

```
Recent executions (5 total):

  exec_001 | completed  | Create a REST API for user management
  exec_002 | failed     | Refactor authentication system
  exec_003 | executing  | Build caching layer
```

### Response Format (detail mode)

```
Execution: exec_001
Plan: plan_abc123
Status: completed
Started: 2026-02-02T12:00:00
Finished: 2026-02-02T12:01:30
Review passes: 1

  [OK] Implement core logic (ollama)
  [OK] Add error handling (opencode)
  [OK] Review code (claude)

Recent logs:
  [info] Starting step step_001
  [info] Step step_001 completed
  [info] All steps completed
```

## Adding New Agent Tools

To add a new tool that the agent can use:

1. **Create the tool class** in `python/tools/{tool_name}.py`:
   ```python
   from python.helpers.tool import Tool, Response

   class MyTool(Tool):
       async def execute(self, **kwargs) -> Response:
           # ... implementation
           return Response(message="result", break_loop=False)
   ```

2. **Create the prompt description** in `prompts/agent.system.tool.{tool_name}.md`:
   - Describe what the tool does
   - List arguments
   - Include JSON usage examples matching the `tool_name` / `tool_args` format

3. **Add to essential tools list** in `prompts/agent.system.tools.py`:
   ```python
   essential_tools = [
       ...,
       "agent.system.tool.{tool_name}.md",
   ]
   ```

The tool class is auto-discovered by filename when the agent invokes it. The prompt file is what makes the agent *aware* it exists.
