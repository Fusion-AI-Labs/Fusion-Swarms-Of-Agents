# Troubleshooting Plan (UI Freeze / Not Rendering)

## Problem Statement

Symptoms reported:
- Server may show “online” but the UI/dashboard is frozen or not rendering.
- DevTools can become unusable because error count climbs extremely fast.
- Browser extension may report: server started but port not listening.
- Multiple browsers show the same behavior, suggesting a server-side or shared client JS issue, not a browser profile issue.

Goal:
- Keep as many upgrades as possible.
- Identify the specific update/change that broke rendering.
- Revert/patch only the culprit(s), not a full rollback.

## Constraints

- This Codex environment cannot open `localhost` sockets, so it cannot directly run/browse the web UI.
- The host machine can run the server, and we can read shared log files afterward (`logs/`).

## Key Techniques

1. Reduce client-side feedback loops so we can collect errors without the UI melting down:
   - Use safe mode: `http://localhost:9009/?safe=1`
   - Use `http://localhost:9009/diag` for minimal JS diagnostics if the main tab freezes.

2. Capture the *top repeating JS errors* without relying on DevTools:
   - UI boot script periodically POSTs aggregated error buckets to `/client_diag`.
   - Server writes JSONL to `logs/client_diag.log`.

3. Isolate the breaking update using snapshot artifacts:
   - Apply subsets of patch/tarball to a clean branch.
   - Restart server and validate render health after each subset.
   - Stop when the issue reappears: the last applied subset contains the breaking change.

## Phases

### Phase 0: Stabilize The Environment (Safety)

Definition of done:
- Server starts and listens on port 9009 reliably.
- Safe mode page loads without runaway CPU/log growth.

Actions:
- Ensure request logging is not spamming `logs/server.log`.
- Ensure optional/experimental imports do not crash boot.

### Phase 1: Reproduce In Safe Mode + Collect Evidence

Definition of done:
- A fresh reproduction run produces:
  - `logs/client_diag.log` entries (top JS error buckets).
  - A clean tail of `logs/server.log` showing any 404/500 patterns.

Actions:
- Start server: `python run_ui.py`
- Visit `http://localhost:9009/?safe=1`
- Wait 10-20 seconds.
- If frozen: open `http://localhost:9009/diag` in a new tab.

Evidence to capture:
- `tail -n 50 logs/client_diag.log`
- `tail -n 200 logs/server.log`

### Phase 2: Fix The Root Cause (Surgical)

Definition of done:
- The top error bucket(s) disappear or drop to near-zero.
- UI renders and remains responsive (no “Page Unresponsive” warning).
- Background polling is bounded and does not explode with multiple tabs.

Actions:
- Map the top error message to the exact file/function.
- Patch the minimal area.
- Re-run Phase 1.

### Phase 3: Re-integrate “Good Upgrades” (Cherry-Pick)

Definition of done:
- The “good” upgrades are present.
- The UI remains stable.
- Tests pass.

Actions:
- Use snapshot patch/tarball to apply upgrades in feature groups.
- Keep a written record of each applied group and its outcome.

### Phase 4: Tests + Incremental Commits

Definition of done:
- Python tests: `python -m pytest tests/ -v` (or the relevant subset).
- Rust tests (if Rust core changes were involved): `cd rust_core && cargo test`.

Commit policy:
- Only commit after a phase is verified (reproduction + logs + tests).
- Use conventional commits (example):
  - `fix: prevent UI freeze by bounding poll loops`
  - `fix: keep server booting when optional api module fails to import`
  - `docs: add snapshot troubleshooting runbook`

## Bisect Using Snapshots (Recommended Method)

1. Create a dedicated debug branch off baseline:
```bash
git switch -c debug/ui-freeze-bisect a12a57ef
```

2. Apply only a small slice of the worktree patch (manual cherry-pick by file groups):
- Start with `webui/` only, then test.
- Add `python/api/` changes, then test.
- Add `python/helpers/` changes, then test.

3. When the freeze returns:
- The last group applied contains the breaking change.
- Narrow further inside that group.

Note:
- Untracked feature files come from `..._untracked.tgz`. Extract them in groups too (UI components first, then assets, then python helpers).

