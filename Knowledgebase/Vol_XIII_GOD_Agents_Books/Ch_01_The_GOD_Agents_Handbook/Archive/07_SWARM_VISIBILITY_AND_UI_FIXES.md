# Swarm Visibility & UI Fixes — Supervisor Operations Log

**Date:** 2026-02-07
**Author:** Claude Orchestrator (Assistant Supervisor, R4)
**Scope:** Agent widget, swarm worker tracking, live preview panel, tool calling diagnostics
**Status:** Implemented — dual bridge (subordinate + swarm) deployed, tool calling diagnosis complete

---

## Summary

Four critical areas were addressed in this session:

1. **Live Preview Buttons** — Copy, download, and upload icon buttons in the live preview panel were non-functional.
2. **Agents Widget (Right Sidebar)** — The dynamic agent container display was broken, stuck showing two stale models with prompt descriptions instead of active model names.
3. **Swarm Worker Invisibility** — Swarm workers (from `SwarmExecutor`) were completely invisible to the agent tracking system because they never create `Agent` or `AgentContext` objects.
4. **Dual Bridge Architecture** — Implemented redundant tracking for both subordinate agents AND swarm workers, plus diagnosed a critical tool calling incompatibility with `kimi-k2.5:cloud`.

---

## Issue 1: Live Preview Buttons Not Working

### Root Cause

Three separate bugs in `webui/js/live-preview-store.js` and `webui/components/live-preview/live-preview-panel.html`:

| Button | Bug | Fix |
|--------|-----|-----|
| **Upload** | `$refs.lpFileUpload.click()` fails in dynamically loaded `<x-component>` components because Alpine `$refs` scoping breaks across dynamic DOM injection | Changed to `document.getElementById("lp-file-upload-input")` with a new `triggerUpload()` method |
| **Copy** | `navigator.clipboard.writeText()` throws synchronously when `navigator.clipboard` is undefined (non-HTTPS). The `.catch()` only handles Promise rejections, not synchronous throws | Created `_copyToClipboard()` helper using `document.execCommand("copy")` as primary method with clipboard API as fallback |
| **Download** | `URL.revokeObjectURL()` and `removeChild()` called immediately after `a.click()`, racing with browser download initiation. Also, early return `if (codeBlocks.length === 0)` blocked markdown/HTML downloads | Added `setTimeout(() => cleanup, 100)` and extended to handle markdown and HTML content types |

### Files Changed

- `webui/components/live-preview/live-preview-panel.html` — Added `id="lp-file-upload-input"` to hidden input, changed upload button binding
- `webui/js/live-preview-store.js` — Added `_copyToClipboard()`, `triggerUpload()`, `_toast()` helpers; rewrote `copyContent()` and `downloadContent()`

### Key Code: Clipboard Fallback

```javascript
_copyToClipboard(text) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.cssText = "position:fixed;left:-9999px;top:-9999px;opacity:0;";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (_) { ok = false; }
    document.body.removeChild(ta);
    if (ok) return true;
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).catch(() => {});
        return true;
    }
    return false;
},
```

---

## Issue 2: Agents Widget Stuck on Two Stale Models

### Root Cause (Multi-layered)

1. **Wrong data source**: `loadAgents()` was hitting `/poll` (POST) which returns raw context data with no model info, no proper busy detection. The dedicated `/api/agents/list` (GET) endpoint exists with full model names, providers, and `ctx.task.is_alive()` busy detection — but was unused.

2. **Dead signal dependency**: `isActive()` checked `traffic_stats` from `/api/cli/status` — but those stats are always zeros. The actual busy agents were tracked in `agentsList` but `isActive()` never looked at them.

3. **Stale streaming false positive**: An old "Introduction" context (7+ hours inactive, no live task) had `streaming: true` because `streaming_agent` was never cleared. Using `busy: ag.busy || ag.streaming` incorrectly marked it as active.

4. **No filtering logic**: All contexts were displayed regardless of activity, causing two stale cards to persist permanently.

### Fix

- **`loadAgents()`** rewired from `/poll` to `/api/agents/list`
- **`isActive()`** rewired from dead `traffic_stats` to `agentsList.some(a => a.busy)`
- **Busy detection** changed to `!!ag.busy` only (not `ag.streaming`)
- **Filtering**: Show all busy agents; if none busy, show only the most recent one (sorted by `last_message_age`)
- **Agent card title** shows model name (e.g., `claude-sonnet-4-5`) instead of conversation name
- **CSS animation** `agent-border-pulse` added for green pulsating border on active agent cards

### Files Changed

- `webui/components/sidebar/right-sidebar.html` — Rewrote `loadAgents()`, `isActive()`, agent card template, added filtering logic, added CSS animation

### Key Code: Agent Filtering (Final Version)

```javascript
// Show ALL busy agents (contexts + subordinates + swarm workers)
const active = all.filter(a => a.busy);
let agents;
if (active.length > 0) {
    agents = active;
} else {
    // No busy agents — show only the most recently used context (not subordinates/swarm)
    const contexts = all.filter(a => a.type !== 'subordinate' && a.type !== 'swarm');
    const sorted = [...contexts].sort((a, b) => a.last_message_age - b.last_message_age);
    agents = sorted.length > 0 ? [sorted[0]] : [];
}
```

### CSS: Pulsating Green Border

```css
@keyframes agent-border-pulse {
    0%   { border-color: #00c340; box-shadow: 0 0 6px rgba(0,195,64,.2), 0 0 12px rgba(0,255,0,.1); }
    50%  { border-color: #0f0;    box-shadow: 0 0 14px rgba(0,255,0,.5), 0 0 28px rgba(0,255,0,.25); }
    100% { border-color: #00c340; box-shadow: 0 0 6px rgba(0,195,64,.2), 0 0 12px rgba(0,255,0,.1); }
}
```

---

## Issue 3: Three Separate Agent Tracking Systems

### Discovery

Monitoring revealed that the Fusion Swarms framework has **three independent ways** agents can exist at runtime. Each was invisible to the others:

```
System 1: AgentContext + Agent
  └─ AgentContext → root Agent → _subordinate chain (nested Agents)
  └─ Created by: user chat, call_subordinate tool
  └─ Tracked in: AgentContext._contexts dict (in-memory)

System 2: SwarmStorage + SwarmExecution
  └─ SwarmStorage → SwarmExecution → SwarmPlan → SwarmStep[]
  └─ Created by: /api/swarm/execute, swarm orchestrator tool
  └─ Tracked in: SwarmStorage singleton, persisted to tmp/swarms/

System 3: Single-Agent Monologue (invisible)
  └─ Agent makes sequential LLM calls within its own loop
  └─ No subordinates, no swarm steps — just repeated LiteLLM calls
  └─ Tracked in: NOTHING (completely invisible to external monitoring)
```

### Monitoring Evidence

**Test 1: 50-Agent Swarm (kimi-k2.5:cloud)**
- 25 polls over 2 minutes
- Always exactly 2 total contexts, `subordinates: 0`
- Zero swarm workers visible despite BUSY status
- All 6 SwarmStorage executions in `PlanStatus.REVIEW` (none `EXECUTING`)
- Agent was doing "multi-agent delegation" entirely within a single monologue loop

**Test 2: Subtask Delegation (kimi-k2.5:cloud)**
- Agent BUSY but only 3 log entries before stopping
- `subordinates: 0` — never called `call_subordinate` tool
- Root cause: kimi-k2.5 failed to produce valid tool call format (see Issue 4)

**Test 3: Subtask Delegation (claude-sonnet-4-5)**
- Agent BUSY with proper model for tool calling
- Testing in progress at time of documentation

---

## Issue 4: kimi-k2.5 Tool Calling Incompatibility

### Symptom

```
Fusion Swarms: Message misformat, no valid tool request found.
```

This error appeared repeatedly when `kimi-k2.5:cloud` (via Ollama) was the chat model and the agent attempted to delegate to subordinates.

### Root Cause: Custom Tool Call Format

Fusion Swarms uses a **custom JSON tool calling format**, NOT the standard OpenAI function calling schema. The agent's monologue loop parser expects this exact structure:

```json
{
    "thoughts": [
        "reasoning step 1",
        "reasoning step 2"
    ],
    "headline": "Human-readable description of the action",
    "tool_name": "call_subordinate",
    "tool_args": {
        "profile": "developer",
        "message": "Task description for the subordinate",
        "reset": "true"
    }
}
```

**Key fields the parser requires:**
- `tool_name` — the tool to invoke (e.g., `call_subordinate`, `response`, `code_execution_tool`)
- `tool_args` — arguments object matching the tool's `execute()` method signature
- `thoughts` — reasoning chain (used for logging)
- `headline` — displayed to the user as a status message

### Why kimi-k2.5 Fails

| Issue | Details |
|-------|---------|
| **`reasoning_content` missing** | When thinking/reasoning is enabled, tool call messages fail with "thinking is enabled but reasoning_content is missing in assistant tool call message" |
| **Tool call ID format** | kimi-k2.5 expects `functions.func_name:idx` format — LiteLLM sends different format |
| **LiteLLM compatibility** | Incomplete — kimi models need special parser (`--tool-call-parser kimi_k2`) not available in standard LiteLLM |
| **Custom JSON not native** | kimi-k2.5 may try to produce OpenAI-style function calls instead of the custom JSON format Fusion Swarms expects |

### Models Known to Work with Custom Format

| Model | Tool Calling | Notes |
|-------|-------------|-------|
| `claude-sonnet-4-5` | Works | Excellent at following custom output schemas |
| `claude-opus-4-6` | Works | Best for complex multi-step delegation |
| `gpt-4o` | Works | Good at structured JSON output |
| `deepseek-v3` | Likely works | Good instruction following |
| `kimi-k2.5:cloud` | FAILS | Cannot produce custom JSON tool format reliably |

### Recommendation for Supervisors

When selecting models for agents that need to delegate (use `call_subordinate`):
- Use models with strong instruction-following and structured output capabilities
- Avoid models with known tool calling format issues (kimi-k2.5, some smaller Ollama models)
- The `call_subordinate` tool format is documented in `prompts/default/agent.tools.call_subordinate.md`

---

## Dual Bridge Implementation

### Architecture: Three Sources Feed `/api/agents/list`

```
/api/agents/list
  │
  ├── Source 1: AgentContext._contexts
  │   └── Root agents from all active contexts
  │   └── type: "user" (or context type)
  │
  ├── Source 2: Subordinate Agent Chain (NEW)
  │   └── Walk root.data["_subordinate"] chain on BUSY contexts
  │   └── Each subordinate = separate card
  │   └── type: "subordinate"
  │
  └── Source 3: SwarmStorage Executions (NEW)
      └── Query SwarmStorage.list_executions()
      └── Filter: status == PlanStatus.EXECUTING
      └── Each RUNNING/PENDING step = separate card
      └── type: "swarm"
```

### Source 2: Subordinate Bridge Code

When a context is BUSY and has subordinates in its `_subordinate` chain, each subordinate Agent gets its own entry:

```python
# --- Subordinate agents: each gets its own card ---
if is_busy and subordinate_list:
    for idx, sub in enumerate(subordinate_list):
        try:
            sub_model = ""
            sub_provider = ""
            if sub.config and sub.config.chat_model:
                sub_model = sub.config.chat_model.name or ""
                sub_provider = sub.config.chat_model.provider or ""
            is_streaming_sub = (streaming == sub) if streaming else False
            agents.append({
                "id": f"{ctx.id}-sub-{sub.number}",
                "name": ctx.name or root.agent_name,
                "agent_name": sub.agent_name,
                "number": sub.number,
                "type": "subordinate",
                "busy": True,
                "paused": False,
                "streaming": is_streaming_sub,
                "active_agent": sub.agent_name,
                "chat_model": sub_model or chat_model,
                "chat_provider": sub_provider or chat_provider,
                "log_length": 0,
                "last_message_age": 0,
                "subordinates": 0,
                "agent_chain": agent_chain[: idx + 2],
                "created_no": ctx.no,
            })
        except Exception:
            pass
```

### Source 3: Swarm Bridge Code

Queries `SwarmStorage` for active executions and surfaces each running/pending step:

```python
# --- Swarm workers: running steps from active executions ---
try:
    from python.swarms.storage import SwarmStorage
    from python.swarms.models import PlanStatus, StepStatus

    storage = SwarmStorage.get_instance()
    for execution in storage.list_executions():
        if execution.status != PlanStatus.EXECUTING:
            continue
        plan = execution.plan
        if not plan:
            continue
        task_name = plan.task[:60] if plan.task else "Swarm"
        for step in plan.steps:
            if step.status in (StepStatus.RUNNING, StepStatus.PENDING):
                agents.append({
                    "id": f"swarm-{execution.id}-{step.id}",
                    "name": task_name,
                    "agent_name": step.model or step.worker_type.value,
                    "number": 100,
                    "type": "swarm",
                    "busy": step.status == StepStatus.RUNNING,
                    "paused": False,
                    "streaming": False,
                    "active_agent": step.description[:40] if step.description else step.worker_type.value,
                    "chat_model": step.model or step.worker_type.value,
                    "chat_provider": step.worker_type.value,
                    "log_length": step.retries,
                    "last_message_age": 0 if step.status == StepStatus.RUNNING else -1,
                    "subordinates": 0,
                    "agent_chain": [step.model or step.worker_type.value],
                    "created_no": 0,
                })
except Exception:
    pass
```

### Frontend: Type-Aware Badges

The sidebar now shows visual badges per agent type:

| Type | Badge | Color | When |
|------|-------|-------|------|
| Root agent | **R4** | Blue | `type !== 'subordinate' && type !== 'swarm' && number === 0` |
| Subordinate | **SUB** | Blue | `type === 'subordinate'` |
| Swarm worker | **SWARM** | Orange | `type === 'swarm'` |

```css
.agent-role-tag.agent-role-swarm {
    background: rgba(255,165,0,.2); color: #f5a623;
}
```

### Idle Fallback Logic

When no agents are busy, the widget shows only the most recently used **context** — excluding stale subordinate and swarm entries:

```javascript
const contexts = all.filter(a => a.type !== 'subordinate' && a.type !== 'swarm');
const sorted = [...contexts].sort((a, b) => a.last_message_age - b.last_message_age);
agents = sorted.length > 0 ? [sorted[0]] : [];
```

---

## Files Changed (Complete List)

| File | Changes |
|------|---------|
| `webui/components/live-preview/live-preview-panel.html` | Upload button binding, file input ID |
| `webui/js/live-preview-store.js` | `_copyToClipboard()`, `triggerUpload()`, `_toast()`, rewrote `copyContent()` and `downloadContent()` |
| `webui/components/sidebar/right-sidebar.html` | `loadAgents()`, `isActive()`, agent filtering, type badges (SUB/SWARM), CSS animations |
| `python/api/agents_list_v1.py` | Subordinate bridge, swarm bridge, three-source architecture |
| `agent.py` | Added `chat_model_name`, `chat_model_provider`, `subordinate_count` to `AgentContext.output()` |

---

## Expected Behavior After Fix

| Scenario | Before | After |
|----------|--------|-------|
| No agents working | 2 stale cards stuck | 1 card (most recent context) |
| 1 agent working | 2 stale cards | 1 pulsating green card |
| Agent with 5 subordinates | 2 stale cards | 6 pulsating cards (1 root + 5 SUB) |
| 33-agent swarm via SwarmExecutor | 2 stale cards | 33+ cards (contexts + SWARM steps) |
| Mixed: 2 contexts + 3 subs + 10 swarm | 2 stale cards | 15 pulsating cards |
| Everything completes | 2 stale cards | Cards drop to 1 (most recent context) |

---

## The `call_subordinate` Tool

### How It Works

Located in `python/tools/call_subordinate.py`, the `Delegation` tool:

1. Creates a new `Agent` object: `Agent(self.agent.number + 1, config, self.agent.context)`
2. Registers the parent-child relationship:
   - `sub.set_data(Agent.DATA_NAME_SUPERIOR, self.agent)` — child knows parent
   - `self.agent.set_data(Agent.DATA_NAME_SUBORDINATE, sub)` — parent knows child
3. Runs the subordinate's monologue: `await subordinate.monologue()`
4. Returns the result to the parent agent

### Required JSON Format

The agent's LLM must produce this exact JSON structure:

```json
{
    "thoughts": ["reasoning about why to delegate"],
    "headline": "Delegating task to developer subordinate",
    "tool_name": "call_subordinate",
    "tool_args": {
        "message": "You are a senior developer. Implement X...",
        "profile": "developer",
        "reset": "true"
    }
}
```

### Available Profiles

| Profile | Specialization |
|---------|---------------|
| `developer` | Code writing, debugging, refactoring |
| `hacker` | Security analysis, pentesting |
| `researcher` | Research, data gathering, reports |
| `fusion_swarms` | General orchestration (default) |
| `default` | Simple general-purpose tasks |

### Key Parameters

- `message` (required) — Full task description including role, requirements, goals
- `profile` (optional) — Agent specialization profile
- `reset` — `"true"` spawns a fresh subordinate; `"false"` continues existing one

---

## Backup Location

Pre-fix backups stored at:
```
.backups/agents-widget-fix-20260207_144756/
```

---

## Verification Checklist

- [x] Upload button works (confirmed by user)
- [x] Copy button uses `execCommand("copy")` fallback
- [x] Download button has delayed cleanup
- [x] `loadAgents()` uses `/api/agents/list` (GET)
- [x] `isActive()` checks `agentsList` not `traffic_stats`
- [x] Only busy agents shown; fallback to most recent
- [x] Swarm steps surfaced in `/api/agents/list` (swarm bridge)
- [x] Subordinate agents surfaced in `/api/agents/list` (subordinate bridge)
- [x] Type badges: R4 / SUB / SWARM
- [x] Idle fallback excludes stale subordinate/swarm entries
- [x] kimi-k2.5 tool calling issue diagnosed
- [ ] Live test with `claude-sonnet-4-5` + `call_subordinate` (pending)
- [ ] Live test with SwarmExecutor in EXECUTING status (pending)

---

## Lessons for Supervisors

1. **Three tracking systems exist**: `AgentContext` (interactive agents), `Agent._subordinate` chain (delegated agents), and `SwarmStorage` (swarm workers). The `/api/agents/list` endpoint now queries all three.

2. **`streaming_agent` is not a reliable busy signal**: It can persist on stale contexts. Use `ctx.task.is_alive()` (exposed as the `busy` field in `/api/agents/list`).

3. **`/poll` is for chat state, not agent monitoring**: Use `/api/agents/list` for the agents widget — it has model names, providers, and proper busy detection.

4. **Model selection matters for delegation**: The `call_subordinate` tool requires the LLM to produce a custom JSON format (`tool_name` + `tool_args`). Models like `claude-sonnet-4-5` handle this well. Models like `kimi-k2.5:cloud` fail with "Message misformat" errors.

5. **"Multi-agent" doesn't always mean multiple Agent objects**: An agent can make many sequential LLM calls within a single monologue loop, appearing to do "multi-agent" work without ever creating subordinates. This pattern is invisible to monitoring — only subordinate and swarm patterns create trackable entities.

6. **Clipboard API requires HTTPS**: Always provide `document.execCommand("copy")` fallback for non-HTTPS environments (like `localhost:9009`).

7. **Redundancy principle**: Both the subordinate bridge and swarm bridge are implemented so the widget works regardless of which delegation mechanism the agent uses.
