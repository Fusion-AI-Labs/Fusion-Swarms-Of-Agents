# HANDOFF_v16: Continue UI Freeze Recovery + Snapshot-Based Isolation

**Type:** Handoff  
**Agent:** CODEX  
**Date Created:** 2026-02-10  
**Version:** 1.0  
**Status:** In Progress  
**Related Documents:** `00_README.md`, `03_TASK_LOG.md`, `04_TODO.md`, `snapshot_report_20260210.md`, `troubleshoot_log_CODEX_20260210.md`, `Handoff_v15.md`  
**Volume:** Vol_VII_Troubleshooting_Debugging  
**Chapter:** Ch_04_Snapshot_Procedures  

---

## 1) Current Situation (Where We Ended Today)

- UI is **closer to working** in safe mode (`/?safe=1`) but can still hard-freeze the browser.
- When frozen, mouse and even keyboard (address bar focus) become unreliable.
- Therefore, all reproduction and recovery must be **terminal-driven** (launch `/diag` and `/?safe=1` via terminal commands).

Key evidence collected:
- `logs/client_diag.log` captured an Alpine crash:
  - `$store.sidebar.isSectionOpen(...)` called while `$store.sidebar` is undefined.

## 2) What Was Fixed Today (Code Changes)

### 2.1 Frontend: prevent sidebar-collapse Alpine crash (null-safe)

Patched to avoid throwing when `$store.sidebar` is not yet registered:
- `webui/components/sidebar/tasks/tasks-list.html`
- `webui/components/sidebar/bottom/preferences/preferences-panel.html`

Changes:
- Import `/components/sidebar/sidebar-store.js` in both files.
- Guard `x-effect` expressions so missing `$store.sidebar` cannot throw.

Important note:
- This fix **only takes effect after a fresh reload**. If the tab was already “Page Unresponsive”, it will not recover by itself.

### 2.2 Backend hardening (pre-existing from earlier phases)

Already documented in `03_TASK_LOG.md`, but summarized here because it affects stability:
- `/client_diag` endpoint exists and writes to `logs/client_diag.log`
- `/image_get` no longer 500-loops on out-of-base paths (returns fallback icon)
- `/synthesize` supports GET + preload without 404
- server startup is resilient to broken optional API imports (`extract_tools.py`)
- reduced request logging spam (`run_ui.py`)

## 3) Repo / Snapshot State (Anchors)

- Baseline commit: `a12a57ef` (known-good anchor)
- Backup branch: `backup/pre-restore-20260209-074358` -> `6c08eddc`
- Snapshot artifacts:
  - `snapshots/upgrade_snapshot_20260209-214322_*`
  - `snapshots/upgrade_snapshot_20260209-220708_*` (preferred)

These snapshots are required for the “apply subsets / isolate the breaking update” method.

## 4) Required Operating Procedure (No Mouse)

When the UI is unstable, you MUST use the “two terminal” method.

### Terminal 1 (server terminal)

```bash
cd /mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents
./.venv/bin/python run_ui.py --port=9009
```

Leave Terminal 1 running.

### Terminal 2 (control terminal)

If Chrome is frozen:
```bash
pkill -f "/opt/google/chrome/chrome"
```

Open diagnostics first:
```bash
/opt/google/chrome/chrome --new-window "http://localhost:9009/diag"
```

Then open safe mode:
```bash
/opt/google/chrome/chrome --new-window "http://localhost:9009/?safe=1"
```

Collect evidence (this is what the agent uses to patch the next issue):
```bash
tail -n 50 logs/client_diag.log
tail -n 200 logs/server.log
```

### Emergency shutdown (fan/CPU runaway)

```bash
pgrep -af "run_ui.py|fusion_core"
```
Then:
```bash
kill <PID_RUN_UI> <PID_FUSION_CORE>
```
If needed:
```bash
kill -TERM <PID_RUN_UI>
sleep 2
kill -KILL <PID_RUN_UI>
```

## 5) Next Steps (Tomorrow’s Checklist)

1. Restart server + reload UI using the no-mouse procedure above.
2. Verify `logs/client_diag.log` is updating after reload.
   - If it is NOT updating: the page didn’t actually reload; kill Chrome and relaunch `/diag` first.
3. Fix the next highest error bucket(s) from `logs/client_diag.log`.
4. After UI is stable in safe mode, begin snapshot-based isolation:
   - Apply upgrades in groups from `snapshots/upgrade_snapshot_20260209-220708_*`
   - Restart and validate after each group.
5. Only after a stable reproduction + minimal error rate:
   - Run tests.
   - Start incremental commits.

## 6) Known Risks / Notes

- If the browser is already in “Page Unresponsive”, you cannot rely on refresh shortcuts.
- `logs/server.log` is very large; always use tail/grep.
- Provider auth/model access errors exist in logs; treat them as separate from UI-render regressions unless the error bucket indicates otherwise.

