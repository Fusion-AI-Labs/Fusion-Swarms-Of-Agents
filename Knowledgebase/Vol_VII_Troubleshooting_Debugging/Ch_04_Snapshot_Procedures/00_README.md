# SNAPSHOTS_PROCEDURES_FOR_TROUBLESHOOTING

**Repo:** `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents`  
**Created:** 2026-02-10  
**Purpose:** Provide a repeatable, documented workflow for using snapshot artifacts to (1) preserve large “upgrade” work, (2) identify the specific change that broke UI rendering, and (3) restore stability with minimal regression.

This folder is intentionally written as:
- A runbook (what to do, in what order, with commands).
- A task log (what was already done, with dates, file paths, and artifacts).
- A handoff document for the next agent if work is interrupted.

## Quick Start

1. Confirm what code you are currently running:
   - `git rev-parse --short HEAD`
   - `git status --porcelain=v1 -b`

2. Identify the baseline commit and the “upgrade” reference point:
   - Baseline: `a12a57ef` (2026-02-08T01:37:31-05:00)
   - Upgrade reference: `6c08eddc` (2026-02-08T23:49:16-05:00)
   - Backup branch: `backup/pre-restore-20260209-074358` -> `6c08eddc`

3. Snapshot artifacts live here:
   - `snapshots/upgrade_snapshot_20260209-214322_*`
   - `snapshots/upgrade_snapshot_20260209-220708_*`

4. When the main UI freezes and DevTools cannot open:
   - Open `http://localhost:9009/diag` (lightweight page).
   - Open safe mode UI: `http://localhost:9009/?safe=1`.
   - Then review `logs/client_diag.log` for the top error buckets.

## Contents

- `01_SNAPSHOT_ARTIFACTS.md`
  - What each snapshot file is, why it exists, and how to use it safely.
- `02_TROUBLESHOOTING_PLAN.md`
  - The approach for isolating which upgrade broke rendering (minimal revert).
- `03_TASK_LOG.md`
  - Chronological record of actions taken and code changes made.
- `04_TODO.md`
  - Checklist-style work remaining.
- `PHASE_TEMPLATE.md`
  - Template to update before/after each phase for tight sync.
- `HANDOFF_v15.md`
  - Current state + next steps for the next agent.

---

## 📎 ADENDUM [Version 1.1] - 2026-02-10
**Agent:** CODEX  
**Purpose:** Add daily report + keyboard-only recovery procedure documents for cases where the UI freezes and mouse/DevTools are unusable.  
**Status:** Active

New documents added (this chapter):
- `snapshot_report_20260210.md`
- `troubleshoot_log_CODEX_20260210.md`

---

## 📎 ADENDUM [Version 1.2] - 2026-02-10
**Agent:** CODEX  
**Purpose:** Add a new versioned handoff to continue tomorrow without losing the recovery procedure and current state.  
**Status:** Active

New document added (this chapter):
- `Handoff_v16.md`
