# Snapshot Artifacts

This repo has a large set of “upgrade” changes (tracked modifications + many untracked new files). The snapshot artifacts were created to let us:
- Revert to a known-good baseline without deleting the upgrade work.
- Compare “baseline vs upgrades” deterministically.
- Apply subsets of the upgrades to isolate the exact breaking change.

## Baseline + Backup

- Baseline commit (known-good reference point):
  - `a12a57ef` `2026-02-08T01:37:31-05:00` `Full sync: Cortex updates, swarm logging, docs/tests`
- Upgrade reference commit (end-of-day reference point):
  - `6c08eddc` `2026-02-08T23:49:16-05:00` `BACKUP: Pre-GOD_MODEL integration checkpoint - Memory analysis complete, neural pipeline implemented, 47 TODOs identified`
- Backup branch created before restore:
  - `backup/pre-restore-20260209-074358` -> `6c08eddc`

Current `HEAD` is on the baseline commit (`a12a57ef`) while the working tree remains “dirty” (upgrades still exist locally).

## Where The Snapshot Files Are

All snapshot files are in `snapshots/`:

Two sets were created:
- `upgrade_snapshot_20260209-214322_*`
- `upgrade_snapshot_20260209-220708_*` (same intent, generated again after small stabilization edits)

Use the newer `...-220708_...` set unless you specifically need the first capture.

## What Each File Means

For a given timestamp `TS`:

1. `snapshots/upgrade_snapshot_TS_commit_a12_to_6c.patch`
   - Patch of the commit-range `a12a57ef..6c08eddc`.
   - Purpose: see what changed in git history that day, independent of today’s local uncommitted work.

2. `snapshots/upgrade_snapshot_TS_commit_a12_to_6c_names.txt`
   - List of file paths touched by that commit range.

3. `snapshots/upgrade_snapshot_TS_commit_a12_to_6c_stat.txt`
   - Diffstat for that commit range.

4. `snapshots/upgrade_snapshot_TS_worktree_tracked.patch`
   - Patch of current working tree changes relative to current `HEAD`.
   - Purpose: capture “what exists right now locally” (tracked changes), even if not committed.

5. `snapshots/upgrade_snapshot_TS_worktree_names.txt`
   - List of tracked files modified in the working tree snapshot.

6. `snapshots/upgrade_snapshot_TS_worktree_stat.txt`
   - Diffstat for tracked working tree changes.

7. `snapshots/upgrade_snapshot_TS_untracked.tgz`
   - Tarball containing untracked files at snapshot time.
   - Purpose: preserve new features/pages/assets that are not yet committed.

8. `snapshots/upgrade_snapshot_TS_untracked_files.txt`
   - Plain list of which untracked files were included.

## Safe Ways To Use The Artifacts

### Inspect Without Applying

```bash
git apply --stat snapshots/upgrade_snapshot_20260209-220708_worktree_tracked.patch
git apply --check snapshots/upgrade_snapshot_20260209-220708_worktree_tracked.patch
```

### Apply The Tracked Patch (On A Throwaway Branch)

Recommended pattern:
```bash
git switch -c debug/apply-upgrade-snapshot
git apply --index snapshots/upgrade_snapshot_20260209-220708_worktree_tracked.patch
```

If `--index` is too strict due to local differences, use:
```bash
git apply snapshots/upgrade_snapshot_20260209-220708_worktree_tracked.patch
```

### Inspect/Extract Untracked Tarball

List contents:
```bash
tar -tzf snapshots/upgrade_snapshot_20260209-220708_untracked.tgz | head
```

Extract (into repo root):
```bash
tar -xzf snapshots/upgrade_snapshot_20260209-220708_untracked.tgz
```

## Why We Use Patches Instead Of Only Git Branches

The upgrade work includes many untracked files and local modifications that may not be committed. Patches + untracked tarballs allow:
- Exact “point-in-time” comparisons.
- Re-applying subsets of changes without relying on a clean commit history.
- Offline/portable troubleshooting (the snapshot artifacts can be moved/copied).

