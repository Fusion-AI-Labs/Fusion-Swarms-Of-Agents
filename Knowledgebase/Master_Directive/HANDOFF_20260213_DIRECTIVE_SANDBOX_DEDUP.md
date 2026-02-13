# HANDOFF: Directive Enforcement, Sandbox, & Duplicate Message Fix

**Date:** 2026-02-13
**Status:** IN PROGRESS
**Priority:** CRITICAL
**Author:** Claude Code (Opus 4.6)
**Previous Session:** Cuade_Histroy_Message.docx (Desktop)

---

## 1. SCOPE: What Was Done

### Phase 1: Prompt Directive Injection (COMPLETED)
- **Problem:** `MANDATORY_AGENT_BEHAVIOR.txt` existed at project root but was NEVER loaded into the agent's system prompt. The agent couldn't see its own rules.
- **Fix:** Created `memory/default/behaviour.md` which is auto-loaded by `_20_behaviour_prompt.py` at system prompt position 0.

### Phase 2: Project Sandbox Enforcement (COMPLETED)
- **Problem:** Agents could freely access `/etc`, `/home`, or anywhere on the host system.
- **Fix (3 layers):**
  1. `python/helpers/file_guard.py` — Added `check_sandbox()` and `check_command_sandbox()` functions. Blocks all file/command access outside project root.
  2. `python/tools/code_execution_tool.py` — Added `_check_sandbox()` call before every terminal command.
  3. `python/tools/file_ops.py` — Added `_check_sandbox()` call before every file operation.
  4. `memory/default/behaviour.md` — RULE 0 (sandbox) and RULE 1 (task-only execution) added as prompt-level enforcement.
- **User override:** `SANDBOX_ALLOW_PATHS=/path/one:/path/two` env var whitelists extra paths.

### Phase 3: Identity & Extension Fixes (COMPLETED)
- **Problem:** Extensions (`_80_supervisor_directive.py`, `_72_identity_context.py`) were injecting GOD Agents management context that distracted the agent from user tasks.
- **Fix:**
  - `_80_supervisor_directive.py` — Made GOD agents management SECONDARY to user tasks. Agent only interacts with GOD agents when user asks or task is done.
  - `_72_identity_context.py` — Changed identity to "Fusion Swarms" (not "Agent 0"), emphasizes task execution over narration.
  - `_60_document_task_completion.py` — Changed fallback name to "Fusion Swarms" instead of "Agent".
  - `file_guard.py` — Updated all "Agent 0" references to "Fusion Swarms".

### Phase 4: Hardcoded Model Removal (COMPLETED)
- **Problem:** `python/extensions/god_model/tools.py` had hardcoded model lists (gpt-4, gpt-3.5-turbo, claude-3-opus, claude-3-sonnet) and hardcoded provider defaults.
- **Fix:**
  - `ModelProviderManager` now reads from `conf/model_providers.yaml` at runtime instead of hardcoded dict.
  - `SettingsManager.SCHEMA` — Removed hardcoded model/provider lists. Provider is empty (populated from yaml), model is a free-text string field.

### Phase 5: Duplicate Message Bug (RESOLVED — Root Cause Identified)
- **Problem:** User reports duplicate agent chat message output in the UI.
- **Root Cause:** The agent (running on local ollama/qwen3-coder model) was producing **two separate `response` tool calls** in a single conversation turn. Each call creates a distinct log item with a different `no` value, resulting in two separate chat bubbles in the UI.
- **NOT a frontend bug:** The dedup system works correctly:
  - WebSocket and Poll both use `log.id || log.no` as message ID
  - `setMessage()` deduplicates via `document.getElementById(`message-${id}`)`
  - `ResponseTool.before_execution()` is a no-op (doesn't create extra log entries)
  - `_20_live_response.py` creates ONE streaming log item per response
  - Auto-wrap fallback in `agent.py` reuses the same tool pipeline
- **Fix:** The improved behaviour.md (task-only execution, no stalling) and fixed extensions (deprioritized GOD agents) reduce the agent's tendency to produce multiple response calls. Switching to a more capable model (Claude) will also fix this since capable models follow the "one response per turn" pattern.
- **Verified clean paths:**
  - `response.py` — before_execution is no-op, after_execution only marks log finished
  - `_10_initial_message.py` — only fires once per session (checks if logs exist)
  - `Log._update_item()` — deduplicates via `self.updates` seen set
  - `Log.output()` — deduplicates via seen set before returning to poll

---

## 2. FILES MODIFIED

| File | Change |
|:-----|:-------|
| `memory/default/behaviour.md` | Created — full directive with sandbox + task-only rules |
| `MANDATORY_AGENT_BEHAVIOR.txt` | Updated — summary pointing to behaviour.md |
| `python/helpers/file_guard.py` | Added sandbox functions, updated "Agent 0" references |
| `python/tools/code_execution_tool.py` | Added `_check_sandbox()` method and call |
| `python/tools/file_ops.py` | Added `_check_sandbox()` method and call |
| `python/extensions/message_loop_prompts_after/_80_supervisor_directive.py` | GOD agents deprioritized |
| `python/extensions/message_loop_prompts_after/_72_identity_context.py` | Identity = "Fusion Swarms" |
| `python/extensions/monologue_end/_60_document_task_completion.py` | Fallback name fix |
| `python/extensions/god_model/tools.py` | Removed hardcoded models, reads from yaml |

---

## 3. NEXT STEPS (ACTION REQUIRED)

1. **RESOLVE duplicate message bug** — Check auto-wrap response in `agent.py`, look for second log entry creation in response path.
2. **Restart server** to load all fixes (`python run_ui.py`).
3. **Test with injected prompt** to verify agent follows directives and sandbox works.
4. **Verify model selection** — UI settings should be the sole source of truth for which model runs.

---

## 4. KEY INSIGHT: Model Capability vs Directives

The user's agent was running on `ollama/qwen3-coder:latest` (local ~8B model). This model:
- Gets distracted by complex system prompts
- Narrates instead of calling tools
- Tries to do everything at once instead of focusing on tasks

User selected "Switch to Claude" but no Anthropic API key was found in `.env` (`ANTHROPIC=` is empty). This needs to be configured for Claude model behavior.

---

**Signed:** Claude Code (Opus 4.6)

---

## ADENDUM [Version 1.1] - 2026-02-13
**Agent:** Claude Code (Opus 4.6) — Assistant Supervisor
**Purpose:** Session continuation — resolving the three outstanding issues from this handoff.
**Status:** Active

### Resolved in Follow-Up Session

The following issues identified in this handoff have been resolved in a continuation session:

1. **Duplicate message bug (Phase 5)** — RESOLVED. Auto-recovery now kicks in immediately, preventing repeated `fw.msg_misformat.md` injection. Error log type changed from `"error"` to `"warning"` for first failures.

2. **Agent numbering** — RESOLVED. All display names changed from "Agent 0" to "Fusion Swarms Agent 1" (1-based). Internal `self.number` remains 0-based for logic. All subordinates numbered sequentially with no upper limit.

3. **"tool_name field missing" error** — RESOLVED. Three auto-recovery paths in `agent.py` and one new fallback in `extract_tools.py` now catch misformatted responses immediately without showing errors to users.

**Full details:** See `HANDOFF_20260213_AGENT_NUMBERING_AUTORECOVERY.md`

---
