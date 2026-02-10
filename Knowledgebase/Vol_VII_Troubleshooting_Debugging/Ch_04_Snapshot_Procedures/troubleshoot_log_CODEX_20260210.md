# Troubleshoot Log: UI Freeze / “Page Unresponsive” (2026-02-10)

**Type:** Troubleshooting Log  
**Agent:** CODEX  
**Date Created:** 2026-02-10  
**Version:** 1.0  
**Status:** In Progress  
**Related Documents:** `00_README.md`, `02_TROUBLESHOOTING_PLAN.md`, `03_TASK_LOG.md`, `04_TODO.md`, `Handoff_v15.md`  
**Volume:** Vol_VII_Troubleshooting_Debugging  
**Chapter:** Ch_04_Snapshot_Procedures  

---

## Problem Summary

User reports:
- UI renders partially in `/?safe=1` but still freezes.
- When frozen, mouse and keyboard navigation in the browser becomes unreliable.
- Hard refresh is not possible once tab becomes unresponsive.

Goal:
- Recover control (reduce CPU/fan load).
- Restart cleanly in a way that does not require mouse input.
- Collect client error evidence via `logs/client_diag.log`.

## Critical Principle

Running the server ties up a terminal session. You need a *second* prompt to run helper commands (launch Chrome, kill Chrome, tail logs).

This is why the procedure uses **two terminals**:
- Terminal 1: “server terminal” stays running.
- Terminal 2: “control terminal” stays interactive.

## Recovery + Repro Procedure (No Mouse)

### Step 0: If Browser Is Frozen, Stop It (Terminal 2)

```bash
pkill -f "/opt/google/chrome/chrome"
```

### Step 1: Start Server (Terminal 1)

Open Terminal 1 and run:
```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
./.venv/bin/python run_ui.py --port=9009
```

Leave Terminal 1 open (do not close).

### Step 2: Open Diagnostics First (Terminal 2)

Open Terminal 2 and run:
```bash
/opt/google/chrome/chrome --new-window "http://localhost:9009/diag"
```

Wait for `/diag` to load. This page is deliberately light so it can open even when the main UI melts down.

### Step 3: Open Safe Mode (Terminal 2)

```bash
/opt/google/chrome/chrome --new-window "http://localhost:9009/?safe=1"
```

Wait 10-20 seconds.

### Step 4: Collect Evidence (Terminal 2)

```bash
tail -n 50 logs/client_diag.log
tail -n 200 logs/server.log
```

## Findings (So Far)

### Client-side error bucket observed

From `logs/client_diag.log`:
- `Alpine Expression Error: Cannot read properties of undefined (reading 'isSectionOpen')`

Interpretation:
- A component referenced `$store.sidebar.isSectionOpen(...)` before the `sidebar` store was registered, causing an exception.

### Fix applied (requires reload to take effect)

Files patched:
- `webui/components/sidebar/tasks/tasks-list.html`
- `webui/components/sidebar/bottom/preferences/preferences-panel.html`

Fix:
- Import `/components/sidebar/sidebar-store.js` in those components.
- Make Alpine `x-effect` expressions null-safe so `$store.sidebar` being undefined cannot throw.

## If Server Must Be Stopped Quickly (CPU/Fan Emergency)

From any terminal:
```bash
pgrep -af "run_ui.py|fusion_core"
```
Then stop the PIDs:
```bash
kill <PID_RUN_UI> <PID_FUSION_CORE>
```
If `run_ui.py` won’t stop:
```bash
kill -TERM <PID_RUN_UI>
sleep 2
kill -KILL <PID_RUN_UI>
```

## Next Actions

1. Re-run the recovery + repro procedure above.
2. Confirm `logs/client_diag.log` updates after reload.
3. Fix the next top error bucket until error rate stabilizes near zero.

