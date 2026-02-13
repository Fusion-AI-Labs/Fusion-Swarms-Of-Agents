# HANDOFF: Agent Numbering, Auto-Recovery, & Duplicate Message Fix

**Type:** Handoff
**Agent:** Claude Code (Opus 4.6) — Assistant Supervisor
**Date Created:** 2026-02-13
**Version:** 1.0
**Status:** Complete
**Priority:** CRITICAL
**Related Documents:** HANDOFF_20260213_DIRECTIVE_SANDBOX_DEDUP.md, 00_MASTER_DIRECTIVE_FORCEABLE.md
**Volume:** Master_Directive
**Chapter:** Handoffs
**Previous Session Context:** Cuade_Histroy_Message.docx (Desktop), HANDOFF_20260213_DIRECTIVE_SANDBOX_DEDUP.md

---

## 0. SESSION CONTEXT

This session continues from `HANDOFF_20260213_DIRECTIVE_SANDBOX_DEDUP.md` which was cut off mid-action. The previous session implemented:
- Prompt directive injection (Phase 1)
- Project sandbox enforcement (Phase 2)
- Identity & extension fixes (Phase 3)
- Hardcoded model removal (Phase 4)
- Duplicate message root cause identification (Phase 5)
- Reasoning engine + tool reinforcement extensions (Phase 6)
- Anthropic API key configuration (Phase 7)

This session resolves the three outstanding issues that remained:
1. Agent numbering still showed "Agent 0" (0-based)
2. "Message misformat, 'tool_name' field missing" errors persisting
3. Duplicate fw.msg_misformat.md injection causing chat noise

---

## 1. CHANGES IMPLEMENTED

### Phase 8: Agent Numbering — 0-Based to 1-Based Display (COMPLETED)

**Problem:** Agents displayed as "Agent 0: Fusion Swarms" in the UI chat output. The user wanted "Fusion Swarms Agent 1" and sequential numbering for subordinates (Agent 2, Agent 3, etc.) with no upper limit.

**Solution:** Internal `self.number` stays 0-based (all logic checks like `!= 0` still work). Only display-facing names changed to 1-based.

**Files Modified:**

| File | Line(s) | Change |
|:-----|:--------|:-------|
| `agent.py` | 385 | `self.agent_name = "Fusion Swarms"` → `self.agent_name = f"Fusion Swarms Agent {number + 1}"` |
| `python/extensions/message_loop_prompts_after/_72_identity_context.py` | 11-26 | Hardcoded "Agent 0 — Fusion Swarms Supervisor" → dynamic template: `Fusion Swarms Agent {display_number} — {role}`. Now injects for ALL agents (supervisor gets R4 Overseer, workers get R1 Worker). |
| `python/extensions/message_loop_prompts_after/_70_include_agent_info.py` | 10 | `number=self.agent.number` → `number=self.agent.number + 1` |
| `prompts/agent.extras.agent_info.md` | 2 | `Agent Number: {{number}}` → `Fusion Swarms Agent {{number}}` |
| `python/extensions/monologue_start/_15_agents_network_init.py` | 47 | `FusionSwarm{number}` → `FusionSwarmAgent{number + 1}` |
| `python/extensions/monologue_end/_60_document_task_completion.py` | 40 | Fallback `Agent {number}` → `Fusion Swarms Agent {number + 1}` |

**Display Mapping:**

| Internal Number | Display Name | Role |
|:----------------|:-------------|:-----|
| 0 | Fusion Swarms Agent 1 | Supervisor (R4 Overseer) |
| 1 | Fusion Swarms Agent 2 | Worker (R1 Worker) |
| 2 | Fusion Swarms Agent 3 | Worker (R1 Worker) |
| N | Fusion Swarms Agent N+1 | Worker (R1 Worker) |

**No upper limit** — agents are numbered sequentially as spawned.

---

### Phase 9: "tool_name field missing" Error — Aggressive Auto-Recovery (COMPLETED)

**Problem:** The error "Fusion Swarms: Message misformat, 'tool_name' field missing" appeared frequently in chat, especially with smaller/local models (e.g., ollama/qwen3-coder). The auto-recovery system required at least 1 failed retry before kicking in, meaning the first failure always produced a visible error.

**Root Cause:** Three auto-recovery paths in `agent.py` had a `misformat_retries >= 1` threshold, meaning:
1. First attempt: Model outputs bad format → error shown to user, retry
2. Second attempt: Auto-recovery tries to salvage the response
3. If still failing: Loop continues with more errors

**Solution:** Made auto-recovery immediate (no retry threshold) across all paths.

**Files Modified:**

| File | Line(s) | Change |
|:-----|:--------|:-------|
| `agent.py` | 923-957 | **Plain text auto-wrap**: Removed `misformat_retries >= 1` check. If model outputs plain text > 20 chars with no JSON, immediately wrap as `{"tool_name": "response", "tool_args": {"text": ...}}`. |
| `agent.py` | 937-957 | **JSON without tool_name**: Removed `misformat_retries >= 1` check. If JSON is parsed but has no `tool_name`, immediately extract text from `text/content/message/response/answer/output/result` keys and wrap as response. Added `output` and `result` as additional extraction keys. |
| `agent.py` | 978-1009 | **tool_name still empty after Cortex**: Added fallback text extraction from the parsed dict before erroring. Tries `text/content/message/response/answer/output/result` keys. Only errors if no text content found at all. |
| `agent.py` | 1142-1184 | **No valid JSON else-branch**: Added auto-recovery after first retry — if `misformat_retries >= 1` and any text exists, wraps as response using the `response` tool directly. Only the first failure now injects `fw.msg_misformat.md`; subsequent failures auto-recover. |
| `python/helpers/extract_tools.py` | 51-57 (new step 2c) | **Last-resort text extraction**: Before returning a bare dict with no `tool_name` (step 3 fallback), added step 2c that checks ALL parsed dicts for text-like fields (`text/content/message/response/answer/output/result/reply`) and wraps as response if found. Prevents dicts without `tool_name` from ever reaching agent.py. |

**Auto-Recovery Flow (After Fix):**

```
Model Output
    │
    ▼
json_parse_dirty() ─── Has tool_name? ──YES──► Execute tool normally
    │                       │
    │                       NO
    │                       ▼
    │               extract_tools.py fallbacks:
    │                 1. Alternative key names (tool/name/function/action/command/type)
    │                 2. thoughts + text → response
    │                 3. NEW: any text-like field → response
    │                 4. Return dict as-is (rare)
    │
    ▼
tool_request is None?
    │
    YES ──► msg > 20 chars? ──YES──► IMMEDIATE auto-wrap as response
    │                          │
    │                          NO ──► First failure: warn model, retry
    │                                 Second failure: auto-wrap any text
    │
    NO (dict exists but no tool_name)
    │
    ▼
Cortex translator attempt (if enabled)
    │
    ▼
Still no tool_name?
    │
    ▼
NEW: Extract text/content/message/etc from dict
    │
    Found text? ──YES──► Wrap as response, continue
    │
    NO ──► Increment misformat_retries
           5 failures → abort task with error
```

**Key Improvement:** The "Message misformat, 'tool_name' field missing" error should now only appear when a model outputs JSON with NO recognizable text content at all — a rare edge case.

---

### Phase 10: Duplicate Message Injection Reduction (COMPLETED)

**Problem:** The `fw.msg_misformat.md` warning prompt was injected into chat history in two separate code paths (line 985-986 and line 1141-1142), and the `misformat_retries` counter was managed inconsistently across 4-5 code paths with different thresholds (some >= 1, some >= 5).

**Solution:**

| Change | Detail |
|:-------|:-------|
| Reduced error noise | Changed log type from `"error"` to `"warning"` for first misformat attempts (less alarming in UI) |
| Truncated debug dumps | Raw message debug prints now truncated to 300 chars instead of full message (prevents console/log flood) |
| Auto-recovery before error | The else-branch (no valid JSON) now auto-recovers after 1 retry instead of repeatedly injecting `fw.msg_misformat.md` |
| Better fallback chain | `extract_tools.py` step 2c catches more cases before they reach agent.py error paths |

**Counter Management (After Fix):**

| Code Path | Threshold | Action |
|:-----------|:----------|:-------|
| Plain text, no JSON | Immediate | Auto-wrap as response, reset counter |
| JSON without tool_name (early) | Immediate | Extract text and wrap, reset counter |
| JSON without tool_name (late) | Immediate | Extract text from dict, reset counter |
| No text found in dict | >= 5 | Abort task after 5 attempts |
| No valid JSON at all (else) | >= 1 | Auto-wrap as response on 2nd attempt |
| No valid JSON (first failure) | 0 → 1 | Warn model once, let it retry |
| Any valid tool_name found | Any | Reset counter to 0 |

---

## 2. COMPLETE FILES MODIFIED (This Session)

| # | File | Type | Change Summary |
|:--|:-----|:-----|:---------------|
| 1 | `agent.py` | Core | agent_name 1-based, 3 auto-recovery paths made immediate, else-branch auto-recovery, reduced error noise |
| 2 | `python/helpers/extract_tools.py` | Core | Added step 2c last-resort text extraction before returning bare dicts |
| 3 | `python/extensions/message_loop_prompts_after/_72_identity_context.py` | Extension | Dynamic identity template for all agents (supervisor vs worker) |
| 4 | `python/extensions/message_loop_prompts_after/_70_include_agent_info.py` | Extension | 1-based agent number in prompt template |
| 5 | `prompts/agent.extras.agent_info.md` | Prompt | 1-based naming format |
| 6 | `python/extensions/monologue_start/_15_agents_network_init.py` | Extension | 1-based display name for network registration |
| 7 | `python/extensions/monologue_end/_60_document_task_completion.py` | Extension | 1-based fallback name |

---

## 3. CUMULATIVE ENFORCEMENT LAYERS (All Sessions Combined)

The agent system now has 7 enforcement layers built across sessions:

| Layer | File(s) | Purpose |
|:------|:--------|:--------|
| 1. Behaviour Prompt | `memory/default/behaviour.md` | Rules 0-11 injected at system prompt position 0 |
| 2. Reasoning Engine | `_15_reasoning_engine.py` | Hardcoded structured thinking for all models |
| 3. Tool Reinforcement | `_50_tool_reinforcement.py` | JSON format reminder every 3rd iteration |
| 4. Identity Context | `_72_identity_context.py` | Dynamic agent identity with 1-based numbering |
| 5. File Guard Sandbox | `file_guard.py` | Blocks file access outside project root |
| 6. Command Sandbox | `code_execution_tool.py` | Blocks terminal commands targeting system paths |
| 7. Auto-Recovery | `agent.py` + `extract_tools.py` | Prevents misformat error loops, wraps plain text as response |

---

## 4. VERIFICATION

All 7 modified files pass Python syntax validation:
```
agent.py: OK
python/helpers/extract_tools.py: OK
python/extensions/message_loop_prompts_after/_72_identity_context.py: OK
python/extensions/message_loop_prompts_after/_70_include_agent_info.py: OK
python/extensions/monologue_start/_15_agents_network_init.py: OK
python/extensions/monologue_end/_60_document_task_completion.py: OK
prompts/agent.extras.agent_info.md: OK (template)
```

---

## 5. NEXT STEPS (ACTION REQUIRED)

1. **Restart server** — `python run_ui.py` — to load all changes.
2. **Verify in UI** — Send a message and confirm the chat output shows "Fusion Swarms Agent 1" instead of "Agent 0: Fusion Swarms".
3. **Test with local model** — Send a task to the agent using ollama/qwen3-coder and confirm the "tool_name field missing" error no longer appears (auto-recovery should silently handle it).
4. **Spawn a subordinate** — Use `call_subordinate` tool and verify the subordinate shows as "Fusion Swarms Agent 2".
5. **End-to-end test** — Verify the full flow: user message → agent processes → no duplicate messages → clean single response.

---

## 6. OPEN ITEMS (Carried Forward)

| # | Item | Status | From Session |
|:--|:-----|:-------|:-------------|
| 1 | Anthropic API key verification | PENDING | Previous (key set in .env but not tested) |
| 2 | Full reasoning engine end-to-end test | PENDING | Previous |
| 3 | Docker dependency fast-fail (HANDOFF_CRITICAL_INFRA_LOOP.md) | UNRESOLVED | Feb 12 |
| 4 | Server failsafe syntax validation update | PENDING | — |

---

**Signed:** Claude Code (Opus 4.6) — Assistant Supervisor
**Date:** 2026-02-13
**Session Duration:** Active
**All syntax validated. Ready for server restart.**
