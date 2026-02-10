# HANDOFF_v15: Snapshot-Driven UI Freeze Troubleshooting

**Date:** 2026-02-10  
**Status:** IN PROGRESS (evidence collection pending)  
**Repo:** `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents`  
**Baseline:** `a12a57ef` (2026-02-08T01:37:31-05:00)  
**Backup Branch:** `backup/pre-restore-20260209-074358` -> `6c08eddc` (2026-02-08T23:49:16-05:00)

## Situation

The UI/dashboard was reported as frozen/not rendering across multiple browsers. DevTools became unusable due to extremely fast-growing error counts. The primary objective is to keep the upgrade work while isolating and reverting/fixing only the specific change(s) that caused the rendering failure.

## What’s Already In Place

### Snapshot artifacts for comparison

Location: `snapshots/`

Artifacts:
- `snapshots/upgrade_snapshot_20260209-214322_*`
- `snapshots/upgrade_snapshot_20260209-220708_*`

These include:
- Commit-range patch `a12a57ef..6c08eddc`
- Worktree tracked patch (current local changes)
- Untracked tarball + file list
- Names + stats for both

### Safe mode + client error telemetry (to avoid DevTools dependency)

Safe mode:
- Open `http://localhost:9009/?safe=1`
- Disables heavy background refresh intervals and lowers poll intensity.

Telemetry:
- Browser posts aggregated error buckets to `/client_diag`.
- Server writes to `logs/client_diag.log` (JSONL).

## Key Code Changes Made For Stability (Do Not Remove Without Reason)

1. `python/helpers/extract_tools.py`
   - Prevents a single failed import from killing server startup when scanning `python/api`.

2. `python/api/synthesize.py`
   - Supports `GET` + `POST`.
   - Handles `preload=1` without doing synthesis.

3. `python/helpers/kokoro_tts.py`
   - Lazy-imports `soundfile` to avoid import-time crashes.

4. `run_ui.py`
   - Reduces werkzeug request logging.
   - Uses `request_handler=NoRequestLoggingWSGIRequestHandler` for SocketIO run.

5. `python/api/image_get.py`
   - Prevents repeated 500s from invalid/out-of-base image paths by returning a fallback icon.

## Known Non-Rendering/Freeze Risk Areas (Likely Culprit Zones)

- Aggressive polling loops and background refresh intervals (especially multiple tabs/extensions).
- Repeated 404/500 endpoints called from boot code.
- Client-side JS exceptions in new UI components.
- High-frequency console logging in UI components.

## Immediate Next Steps (Very Specific)

1. Start server on the host:
   - `python run_ui.py`

2. Reproduce in safe mode:
   - Open `http://localhost:9009/?safe=1`
   - Wait 15-20 seconds.
   - If frozen, open `http://localhost:9009/diag` in a new tab.

3. Capture evidence (must be provided back to the agent):
   - `tail -n 50 logs/client_diag.log`
   - `tail -n 200 logs/server.log`

4. Root-cause from error buckets:
   - Identify the top error message and map it to file/function.
   - Patch minimal fix.

5. Use snapshots to bisect the breaking upgrade:
   - Apply upgrades in groups (webui first, then api/helpers).
   - Restart server between groups.

## Constraints

- Codex sandbox cannot open local sockets, so it cannot directly browse `localhost:9009`.
- The workflow depends on log artifacts (`logs/client_diag.log`, `logs/server.log`) after host reproduction.

## Definition Of Done

- UI renders and stays responsive.
- Error rate in telemetry is near-zero.
- CPU/fan behavior normal (no runaway loops).
- Tests pass (`python -m pytest tests/ -v`, and Rust tests if applicable).

