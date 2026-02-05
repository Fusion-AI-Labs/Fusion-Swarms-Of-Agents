### swarm_orchestrate

delegate complex multi-step tasks to the swarm orchestrator
swarm decomposes task into steps, selects best workers (claude, ollama, gemini, opencode, provider models)
each step is executed by the optimal worker, then reviewed; failures are auto-retried
use for: multi-file code generation, research + implementation, refactoring, testing pipelines, any task benefiting from multi-model collaboration
priority affects model selection: "low"/"medium" use cheaper local models, "high"/"critical" use strongest cloud models
swarm handles worker dispatch, retry logic, and multi-pass review automatically
after execution, you receive step-by-step results with pass/fail status

usage:

1 orchestrate a coding task
~~~json
{
    "thoughts": [
        "This task requires multiple steps...",
        "I'll delegate to the swarm orchestrator to use the best workers for each step..."
    ],
    "headline": "Delegating multi-step task to swarm orchestrator",
    "tool_name": "swarm_orchestrate",
    "tool_args": {
        "task": "Create a REST API endpoint that fetches weather data, caches results in Redis, and returns JSON with error handling",
        "priority": "medium"
    }
}
~~~

2 orchestrate a high-priority complex task
~~~json
{
    "thoughts": [
        "This is a critical task requiring strong models...",
        "Setting priority to high for best quality..."
    ],
    "headline": "Running high-priority swarm orchestration",
    "tool_name": "swarm_orchestrate",
    "tool_args": {
        "task": "Refactor the authentication system to use JWT tokens with refresh token rotation and secure cookie storage",
        "priority": "high"
    }
}
~~~
