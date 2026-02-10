### response:
Final answer to user. Ends task processing.
Use ONLY when the task is FULLY COMPLETE or there is genuinely nothing to execute.

**FORBIDDEN response patterns — NEVER do these:**
- ❌ Listing tasks/steps and asking "which do you want?"
- ❌ Providing a menu of options (A/B/C/D/E)
- ❌ Giving time estimates ("this will take 2 minutes")
- ❌ Status reports ("here's what needs to be done")
- ❌ Asking permission to do work ("should I proceed?")

If you have work to do, USE AN ACTION TOOL (file_ops, code_execution_tool, call_subordinate) — NOT response.
The response tool is for COMPLETED results only.

usage:
{
    "thoughts": [
        "...",
    ],
    "headline": "Providing final answer to user",
    "tool_name": "response",
    "tool_args": {
        "text": "Answer to the user",
    }
}

{{ include "agent.system.response_tool_tips.md" }}