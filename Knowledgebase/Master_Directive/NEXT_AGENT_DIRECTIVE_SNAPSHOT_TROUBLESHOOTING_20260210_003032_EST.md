# Next Agent Directive: Snapshot Troubleshooting Continuation Pointer

**Type:** Directive  
**Agent:** CODEX  
**Date Created:** 2026-02-10 00:30:32 EST  
**Version:** 1.0  
**Status:** Active  
**Related Documents:** `../00_AGENT_ENTRY_DIRECTIVE.md`, `00_MASTER_DIRECTIVE_FORCEABLE.md`  
**Volume:** Master_Directive  
**Chapter:** N/A  

---

## Purpose

This directive exists so the next agent can immediately find the correct handoff and the authoritative troubleshooting documentation for the current active incident:

- UI/dashboard freeze ("Page Unresponsive")
- Browser becomes unusable; DevTools cannot open
- Need snapshot-based isolation of the breaking “upgrade” change while preserving work

## Mandatory Navigation (Read In This Order)

1. `Knowledgebase/00_AGENT_ENTRY_DIRECTIVE.md`
2. `Knowledgebase/Master_Directive/00_MASTER_DIRECTIVE_FORCEABLE.md`
3. Snapshot troubleshooting chapter landing:
   - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/00_README.md`
4. Latest handoff to continue from:
   - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/Handoff_v16.md`

## Authoritative Working Documents (This Incident)

All current state, tasks, and procedures are in:

- Task log:
  - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/03_TASK_LOG.md`
- TODO list:
  - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/04_TODO.md`
- Daily snapshot report (inventory + anchors):
  - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/snapshot_report_20260210.md`
- Keyboard-only recovery + reproduction procedure:
  - `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/troubleshoot_log_CODEX_20260210.md`

## Snapshot Artifact Location (Repo Root)

Snapshot artifacts used for comparison and subset-apply troubleshooting:

- `snapshots/upgrade_snapshot_20260209-214322_*`
- `snapshots/upgrade_snapshot_20260209-220708_*` (preferred)

## Operational Constraint (Important)

If the UI freezes, the browser may not allow address-bar focus or refresh. The recovery workflow must be terminal-driven:

- Launch `/diag` and `/?safe=1` using terminal commands (no mouse required).
- Use the “two terminal” method:
  - Terminal 1: run server (keep it running)
  - Terminal 2: launch/kill browser and tail logs

The exact commands are documented in:
- `Knowledgebase/Vol_VII_Troubleshooting_Debugging/Ch_04_Snapshot_Procedures/troubleshoot_log_CODEX_20260210.md`

## Policy Reminder (Do Not Break Memory Stability)

- FAISS is permanently disabled by creator directive (do not re-enable).
- Prefer minimal, surgical fixes guided by `logs/client_diag.log` and snapshot diffs.

