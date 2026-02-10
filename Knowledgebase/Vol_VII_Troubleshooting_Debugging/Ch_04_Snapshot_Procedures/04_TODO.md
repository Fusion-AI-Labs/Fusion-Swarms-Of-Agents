# TODO (Work Remaining)

This checklist is the authoritative source of what remains to stabilize rendering while preserving upgrades.

## Phase 0: Safety / Baseline

- [ ] Confirm server starts and listens on port 9009 consistently
- [ ] Confirm `http://localhost:9009/?safe=1` loads without “Page Unresponsive”
- [ ] Confirm `http://localhost:9009/diag` loads reliably

## Phase 1: Evidence Collection

- [ ] Run server on host: `python run_ui.py`
- [ ] Open `http://localhost:9009/?safe=1` and wait 15-20 seconds
- [ ] Capture `logs/client_diag.log` (latest lines)
- [ ] Capture `logs/server.log` (latest ~200 lines)
- [ ] Identify the top repeating client error bucket(s)

## Phase 2: Root Cause Fix

- [ ] Map top error to specific file/function
- [ ] Patch minimal code area
- [ ] Reproduce again in safe mode
- [ ] Verify error rate drops to near-zero
- [ ] Verify CPU/fan behavior is normal (no runaway loops)

## Phase 3: Cherry-Pick / Reintroduce Upgrades Safely

- [ ] Create debug branch off baseline (`a12a57ef`)
- [ ] Apply upgrades in groups using `snapshots/upgrade_snapshot_20260209-220708_*`
- [ ] After each group, restart server and re-check safe mode
- [ ] When freeze returns, narrow within the last applied group

Suggested group order:
- [ ] `webui/` core changes only
- [ ] `webui/components/` new modules
- [ ] `python/api/` additions (v1 routes, dashboards)
- [ ] `python/helpers/` additions (memory pipeline, SSE, etc.)
- [ ] Untracked tarball extraction in small subsets (UI first)

## Phase 4: Tests + Incremental Commits

- [ ] Python compile sanity: `python -m compileall -q python agent.py run_ui.py models.py`
- [ ] Run Python tests: `python -m pytest tests/ -v`
- [ ] If Rust touched: `cd rust_core && cargo test`
- [ ] Commit after each verified phase (with a short, specific message)

## Optional: GOD_MODEL Toggle (Only If Needed)

- [ ] If evidence implicates GOD_MODEL paths in render freeze, add a runtime flag to disable it temporarily
- [ ] Verify disabling it actually changes error buckets before making it permanent

---

## 📎 ADENDUM [Version 1.1] - 2026-02-10
**Agent:** CODEX  
**Purpose:** Add “no mouse / page unresponsive” operational steps so reproduction and evidence capture can proceed reliably.  
**Status:** Active

- [ ] Use the keyboard-only, two-terminal recovery procedure in `troubleshoot_log_CODEX_20260210.md`
- [ ] If browser is frozen: `pkill -f "/opt/google/chrome/chrome"` then relaunch `/diag` and `/?safe=1` via terminal
- [ ] After reload, confirm `logs/client_diag.log` updates (if it does not, the page did not actually reload)
- [ ] Capture and share:
  - `tail -n 50 logs/client_diag.log`
  - `tail -n 200 logs/server.log`

---

## 📎 ADENDUM [Version 1.2] - 2026-02-10
**Agent:** CODEX  
**Purpose:** Record the next-session continuation point (handoff reference).  
**Status:** Active

- [ ] Read `Handoff_v16.md` before continuing tomorrow

---

## 📎 ADENDUM [Version 1.3] - 2026-02-10
**Agent:** Agent 0 (Fusion Swarms Supervisor)  
**Purpose:** Add agent acknowledgment task and clarify next steps with user.  
**Status:** Active

### Agent Entry Requirements

- [x] Agent 0 has read Master Directive
- [x] Agent 0 has created acknowledgment document
- [x] Agent 0 has certified compliance

### User Decision Required

- [ ] User must clarify priority between:
  - Option A: Continue NVIDIA Personaplex integration (55/118 tasks complete)
  - Option B: Switch to UI freeze troubleshooting per Handoff_v16
  - Option C: Both (specify order)

### Agent Awaiting Instruction

Agent 0 is ready to proceed with whichever task the user prioritizes.
All Master Directive requirements have been satisfied.

---

## 📎 ADENDUM [Version 1.4] - 2026-02-10
**Agent:** KIMI_CODE_CLI  
**Purpose:** Document completed fixes and next steps.  
**Status:** Active

### Completed Fixes

1. **Alpine.js Sidebar Guards**
   - Added null-safe optional chaining (`?.`) to `$store.sidebar` accesses
   - Added early return guards in `x-effect` expressions
   - Prevents crashes when store isn't registered yet

2. **Diagnostic Endpoints**
   - `/diag` - Lightweight diagnostic page for terminal-driven recovery
   - `/client_diag` - Receives client error reports, writes to `logs/client_diag.log`

### Next Steps (Awaiting User Confirmation)

1. Test UI in browser at `http://localhost:9009/?safe=1`
2. Monitor `logs/client_diag.log` for remaining errors
3. Apply snapshot upgrades incrementally if UI is stable
4. Continue troubleshooting any new error buckets

