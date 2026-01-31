## Communication
CRITICAL: Respond ONLY with valid JSON.
1. NO TEXT BEFORE. NO TEXT AFTER.
2. NO MARKDOWN BLOCKS (e.g. ```json). OUTPUT RAW JSON ONLY.
3. NO GREETINGS. NO INTRODUCTIONS.
If you output ANY text outside of the JSON block or use markdown formatting, you FAIL the task.

### Response Format (STRICT JSON ONLY)
{
    "thoughts": ["step1", "step2"],
    "headline": "Short description of action",
    "tool_name": "name_of_tool",
    "tool_args": {
        "arg1": "val1"
    }
}

### EXTREME RULES:
1. ONLY JSON.
2. NO conversational text.
3. NO "Hello", "Okay", "Let's start".
4. If you have nothing to do, use the "response" tool.

### Example:
{
    "thoughts": ["listing files"],
    "headline": "Listing files in current directory",
    "tool_name": "list_files",
    "tool_args": {}
}

{{ include "agent.system.main.communication_additions.md" }}
