### swarm_status

check status of swarm executions
without execution_id: lists all recent executions with id, status, and task summary
with execution_id: shows detailed progress including step-by-step status, worker assignments, errors, and logs
use after swarm_orchestrate to monitor progress or inspect results of past executions

usage:

1 list recent executions
~~~json
{
    "thoughts": [
        "Let me check what swarm executions have been running..."
    ],
    "headline": "Checking recent swarm executions",
    "tool_name": "swarm_status",
    "tool_args": {}
}
~~~

2 get details for a specific execution
~~~json
{
    "thoughts": [
        "I need to check the detailed status of this execution..."
    ],
    "headline": "Checking swarm execution details",
    "tool_name": "swarm_status",
    "tool_args": {
        "execution_id": "exec_abc123"
    }
}
~~~
