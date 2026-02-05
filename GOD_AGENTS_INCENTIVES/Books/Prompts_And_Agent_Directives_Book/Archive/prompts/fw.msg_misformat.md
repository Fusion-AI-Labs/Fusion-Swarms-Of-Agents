SYSTEM ERROR: Your last message was NOT valid JSON with a tool call. You MUST respond with ONLY this format:

{"thoughts":["your reasoning here"],"headline":"what you are doing","tool_name":"TOOL_NAME_HERE","tool_args":{"arg1":"value1"}}

Available tools: response, code_execution_tool, file_ops, memory, call_subordinate, search_engine, browser, swarm_orchestrate, swarm_status, image_generation, vision_load, spawn_subagent, notify_user, document_query, scheduler, a2a_chat, wait, input, behaviour_adjustment

To answer the user, use: {"tool_name":"response","tool_args":{"text":"your answer here"}}

Do NOT output plain text. Do NOT explain. Output ONLY the JSON object.