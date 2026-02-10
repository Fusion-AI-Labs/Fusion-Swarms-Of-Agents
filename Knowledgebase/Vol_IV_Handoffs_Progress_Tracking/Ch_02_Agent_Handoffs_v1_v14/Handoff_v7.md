# Handoff v7 — Agent Zero Rebranding Complete

**Date:** 2026-02-01
**Author:** Claude Opus 4.5
**Status:** COMPLETE (with 1 deferred item)
**Predecessor:** Handoff_v6.md

---

## Summary

Full forensic cleanse of all "Agent Zero" / "agent0" / "A0" references across the entire codebase, rebranded to "Fusion Swarms". Executed in 7 phases, each committed separately.

---

## Commits (in order)

| Phase | Commit | Description |
|-------|--------|-------------|
| 1 | `3718d91` | Docs & comments — 15 files |
| 2 | `55072d9` | Agent profile `agents/agent0` -> `agents/fusion_swarms` |
| 3 | `106a811` | `.env` prefix `A0_SET_*` -> `FS_SET_*` with legacy fallback |
| 4 | `984930a` | `context.agent0` / `self.agent0` -> `context.root_agent` / `self.root_agent` |
| 5 | `ca80aab` | Docker container path `/a0/` -> `/fs/` |
| 6 | `4d16ac7` | Docker Hub `agent0ai/` -> `fusionswarms/`, GitHub URLs updated |
| 7 | `51b266f` | File renames, UI text, `venv-a0` -> `venv-fs`, final sweep |

---

## Replacement Map (What Changed)

| Original | Replacement |
|----------|-------------|
| `agent0ai/` (Docker Hub) | `fusionswarms/` |
| `agent-zero` / `agent_zero` / `AgentZero` | `fusion-swarms` / `fusion_swarms` / `FusionSwarms` |
| `A0` / `a0` (in names, paths, vars, UI text) | `FS` / `fs` / `Fusion Swarms` |
| `A0_SET_*` (.env prefix) | `FS_SET_*` |
| `context.agent0` / `self.agent0` | `context.root_agent` / `self.root_agent` |
| `/a0/` (Docker container path) | `/fs/` |
| `agents/agent0/` (profile dir) | `agents/fusion_swarms/` |
| `agent0ai/fusion-swarms` (Docker image) | `fusionswarms/fusion-swarms` |
| `github.com/agent0ai/fusion-swarms` | `github.com/SquareandCompass/Fusion-Swarms-Of-Agents` |
| `venv-a0` | `venv-fs` |
| `install_A0.sh` / `copy_A0.sh` / `run_A0.sh` | `install_fusion_swarms.sh` / `copy_fusion_swarms.sh` / `run_fusion_swarms.sh` |
| `setup_agent_zero_dev.sh` | `setup_fusion_swarms_dev.sh` |
| `a0-vector-graphics/` | `fusion-swarms-graphics/` |

---

## Backward Compatibility (Preserved)

These fallbacks are intentional and must NOT be removed without a migration plan:

1. **`FS_SET_*` / `A0_SET_*` dual-read** — `python/helpers/settings.py:get_default_value()` checks `FS_SET_` first, falls back to `A0_SET_`
2. **`/fs/` / `/a0/` path handling** — `python/helpers/files.py:fix_dev_path()` and `python/api/api_files_get.py` accept both prefixes
3. **`normalize_a0_path` alias** — `python/helpers/files.py` keeps `normalize_a0_path = normalize_container_path` for any callers
4. **Profile migration** — `python/helpers/settings.py:_adjust_to_version()` auto-migrates `agent0` -> `fusion_swarms`
5. **`FS_PERSISTENT_RUNTIME_ID` / `A0_PERSISTENT_RUNTIME_ID`** — `python/helpers/runtime.py` reads both

---

## DEFERRED: `.a0proj` Directory Rename

**Priority:** MEDIUM
**Risk:** DATA MIGRATION REQUIRED

The internal project metadata directory `.a0proj` was NOT renamed in this pass. Changing it would break all existing user projects that have `.a0proj` folders inside their project directories.

### Files That Reference `.a0proj`

| File | Line | Context |
|------|------|---------|
| `python/helpers/projects.py` | 12 | `PROJECT_META_DIR = ".a0proj"` (the constant) |
| `python/helpers/subagents.py` | 279 | `# project/.a0proj/...` (comment) |
| `webui/components/projects/projects-store.js` | 336, 349 | `browseSelected(".a0proj", ...)` |
| `webui/components/projects/project-edit-instructions.html` | 40 | Display path `.a0proj/instructions` |
| `webui/components/projects/project-edit-memory.html` | 20, 36 | Display path `.a0proj/memory`, `.a0proj/knowledge` |

### Migration Steps Required

1. Rename constant in `python/helpers/projects.py`: `PROJECT_META_DIR = ".fsproj"`
2. Update the ~4 frontend references from `.a0proj` to `.fsproj`
3. Add filesystem migration: on project load, if `.a0proj/` exists but `.fsproj/` does not, rename it
4. Test with existing projects to confirm data is preserved

### Suggested Implementation

```python
# In python/helpers/projects.py or a migration helper
import os

OLD_META_DIR = ".a0proj"
NEW_META_DIR = ".fsproj"
PROJECT_META_DIR = NEW_META_DIR

def migrate_project_meta_dir(project_path: str):
    """Migrate .a0proj to .fsproj if needed."""
    old_path = os.path.join(project_path, OLD_META_DIR)
    new_path = os.path.join(project_path, NEW_META_DIR)
    if os.path.isdir(old_path) and not os.path.exists(new_path):
        os.rename(old_path, new_path)
```

---

## Verification

Final grep sweep confirmed zero remaining `agent_zero|agent0ai` matches in `*.py *.js *.html *.sh *.yml` files.

Remaining intentional `/a0/` references (backward compat only):
- `python/helpers/files.py` — legacy path fallback
- `python/api/api_files_get.py` — legacy path fallback
- `python/helpers/backup.py` — example path in comments

---

## Next Agent Instructions

1. **Do NOT remove backward-compat fallbacks** unless you also migrate all existing user data
2. **The `.a0proj` rename** is tracked in `V4_TODO_CHECKLIST.md` as item `RB-001`
3. **Docker Hub**: The image name is now `fusionswarms/fusion-swarms` — ensure Docker Hub org exists before pushing
4. **Base image**: `fusionswarms/fusion-swarms-base` must also be published to Docker Hub

---

## Version Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-01 | Claude Opus 4.5 | Initial handoff — 7-phase rebranding complete, .a0proj deferred |
