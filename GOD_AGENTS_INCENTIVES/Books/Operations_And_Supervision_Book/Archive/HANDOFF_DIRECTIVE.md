# HANDOFF DIRECTIVE FOR NEXT CLAUDE AGENT

## CURRENT STATE (2026-02-04)

The Fusion Swarms agent is RUNNING on port 9009 (PID 3789512, `python run_ui.py`).
Chrome is connected. But the agent may be stuck or slow responding to messages.

## WHAT HAS BEEN FIXED

1. **mcp_server.py** - Fixed FastMCP 2.14.3 incompatibilities (auth params, SSE app creation, streamable HTTP app). Agent starts cleanly now.

2. **Python 3.14 compatibility patches in agent.py** (lines ~5-35) - Two monkey-patches:
   - `sniffio.current_async_library` patched to detect asyncio under nest_asyncio
   - `asyncio.timeouts.Timeout.__aenter__` patched to handle nest_asyncio non-Task contexts
   These are CRITICAL. Without them, litellm crashes on every LLM call.

3. **aiohttp replaced with urllib** in these files (Python 3.14 breaks aiohttp timeouts):
   - `python/tools/agents_network.py` - uses `urllib.request` + `asyncio.to_thread`
   - `python/helpers/god_agents_supervisor.py` - same replacement
   - `python/extensions/monologue_start/_15_agents_network_init.py` - same replacement

4. **Supervisor extensions created** (do NOT modify agent.py for these):
   - `python/extensions/agent_init/_50_start_supervisors.py`
   - `python/extensions/tool_execute_after/_50_supervisor_track_tools.py`
   - `python/extensions/message_loop_end/_50_supervisor_check.py`
   - `python/extensions/message_loop_prompts_after/_80_supervisor_directive.py`

5. **self_supervisor.py** - Fixed `self.agent.self_message()` (doesn't exist) to use `self.agent.intervention = UserMessage(...)`

6. **.env model config** - Updated from DeepSeek to Moonshot/Kimi:
   - chat: `moonshot` / `kimi-k2.5` / ctx 262144 / vision true
   - util: `moonshot` / `kimi-k2-turbo-preview` / ctx 131072
   - browser: `moonshot` / `kimi-k2.5` / vision true
   - MOONSHOT_API_KEY is at line 22 of .env

7. **moonshot_adapter.py** - Added `kimi-k2.5` and `kimi-k2-turbo-preview` to MODEL_CAPS.

## WHAT IS STILL BROKEN / TODO

### CRITICAL
- **Agent may be stuck/not responding to messages** - It accepted the message (`/message_async` returned 200) but may not be generating a response. Check if litellm is actually calling the Moonshot API. The model name `kimi-k2.5` may not be correct for litellm routing - verify at https://api.moonshot.ai/v1/models what model IDs are available.
- **GOD agents registration returns HTTP 400** - The `/api/agents` POST to localhost:8080 fails. May need different payload format or the Docker container needs restart.
- **Streaming/live preview in UI** - User reports chat streaming was broken for 8+ hours with previous agent. The streaming path is: LLM tokens -> stream_callback -> `_10_log_from_stream.py` extension -> `LogItem.update()` -> `socketio.emit('log_update')` -> browser JS `socket.on('log_update')` -> `setMessage()` DOM render. Check if tokens are actually being emitted.

### HIGH
- **Voice not working** - Not investigated yet
- **Live code fix preview** - User wants to see agent showing bad code -> good code like Claude does. Not implemented.
- **Auto model selection** - The model_router.py exists but may not be wired into the main agent flow
- **Restore 400+ abilities** - User claims previous agent deleted tools. Git history shows 25 tool files in `python/tools/` with NO deletions. The "400 abilities" likely means tools + instruments + knowledge + extensions + MCP tools combined. Need to audit what's actually missing.

### MEDIUM
- **GOD Agents Swarm Supervisor** - Extension starts it but registration with Docker API fails (400 error)
- **Self-Supervisor** - Extension starts it but effectiveness unknown

## KEY FILES

- `run_ui.py` - Main entry point, starts Flask+SocketIO on port 9009
- `agent.py` - Core agent class with Python 3.14 patches at top
- `models.py` - LiteLLM routing. `get_api_key()` at line 213, `_adjust_call_args()` at line 891 has moonshot-specific optimizations, `_merge_provider_defaults()` at line 916 loads from model_providers.yaml
- `conf/model_providers.yaml` - Provider configs. Moonshot is `litellm_provider: openai` with `api_base: https://api.moonshot.ai/v1`
- `.env` - All API keys and model settings (FS_SET_ prefix)
- `python/helpers/settings.py` - Reads FS_SET_ env vars
- `python/helpers/mcp_server.py` - MCP server proxy (fixed for FastMCP 2.14.3)
- `python/helpers/log.py` - Streaming emission at `_update_item()` around line 300
- `python/extensions/` - Extension system (agent_init, message_loop_*, response_stream, etc.)

## HOW TO SEND MESSAGES TO THE AGENT

Use `/message_async` (no auth needed):
```python
import urllib.request, json
data = json.dumps({'text': 'Your message here', 'context': 'default'}).encode()
req = urllib.request.Request('http://localhost:9009/message_async', data=data, headers={'Content-Type': 'application/json'})
resp = urllib.request.urlopen(req, timeout=10)
print(resp.read().decode())
```

Do NOT use `/message` (requires CSRF token + session auth, synchronous, can crash).

## HOW TO RESTART THE AGENT

```bash
# Kill current
kill $(lsof -t -i :9009)
# Wait
sleep 2
# Start fresh
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
python run_ui.py &
```

## IMPORTANT RULES
- Python 3.14 is in use - many libraries have compatibility issues
- Do NOT use aiohttp anywhere - use urllib.request + asyncio.to_thread instead
- Do NOT modify agent.py unless absolutely necessary - use the extension system
- The monkey-patches in agent.py lines 5-35 are CRITICAL - do not remove them
- Yarn only for JS, never npm/npx
- The user is frustrated with agents getting stuck in loops and cutting off - stay responsive
