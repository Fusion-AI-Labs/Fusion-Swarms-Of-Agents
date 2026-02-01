# FUSION SWARMS OF AGENTS
## V4 To-Do Checklist — Post-Rebranding Cleanup & Remaining Work

**Version:** 1.0
**Date:** 2026-02-01
**Status:** IN PROGRESS
**Scope:** Deferred rebranding items, remaining V3 API endpoints, Docker Hub setup
**Depends On:** V1 (110/110), V2 (101/101), V3 (192/192), Rebranding (Handoff_v7)

---

# QUICK STATUS

| Category | Completed | Total | Status |
|----------|-----------|-------|--------|
| Rebranding Deferred Items | 0/3 | 3 | PENDING |
| V3 Remaining API Endpoints | 0/2 | 2 | PENDING (from V3 F-004) |
| Docker Hub Setup | 0/2 | 2 | PENDING |
| Backward-Compat Cleanup (future) | 0/4 | 4 | BLOCKED (requires user data migration) |
| **TOTAL** | **0/11** | **11** | **PENDING** |

---

# REBRANDING DEFERRED ITEMS

**Priority:** MEDIUM
**Status:** PENDING (0/3)
**Ref:** Handoff_v7.md

- [ ] **RB-001**: Rename `.a0proj` to `.fsproj` with filesystem migration
  - Update `python/helpers/projects.py`: `PROJECT_META_DIR = ".fsproj"`
  - Update `python/helpers/subagents.py`: comment reference
  - Update `webui/components/projects/projects-store.js`: two `browseSelected(".a0proj", ...)` calls
  - Update `webui/components/projects/project-edit-instructions.html`: display path
  - Update `webui/components/projects/project-edit-memory.html`: two display paths
  - Add migration: rename `.a0proj/` to `.fsproj/` on project load if old dir exists
  - **Test:** Verify existing projects load correctly after migration

- [ ] **RB-002**: Rename `a0LogoVector.ai` asset file in `docs/res/fusion-swarms-graphics/`
  - File was moved to new directory but internal filename still says `a0LogoVector.ai`
  - Rename to `fusion-swarms-logo-vector.ai` or similar
  - Check if any file references this asset by name

- [ ] **RB-003**: Clean up `SCRIPTS/setup_fusion_swarms_dev.sh` remaining legacy patterns
  - Docker cleanup `CLEAN_PATTERNS` array still contains `"fusion_swarms"` pattern (was `fusion_agent_zero`)
  - Review all cleanup patterns for correctness post-rebrand
  - Update `tmp/settings.json` generation to use latest version string

---

# V3 REMAINING API ENDPOINTS

**Priority:** LOW
**Status:** PENDING (0/2)
**Ref:** V3_TODO_CHECKLIST.md Phase 10F, F-004

These were listed as incomplete in V3:

- [ ] **WUI-F004a**: Security management API — `python/api/security_v1.py`
- [ ] **WUI-F004b**: Deployment management API — `python/api/deploy_v1.py`

---

# DOCKER HUB SETUP

**Priority:** HIGH (blocks public release)
**Status:** PENDING (0/2)

- [ ] **DH-001**: Create `fusionswarms` organization on Docker Hub
  - Push `fusionswarms/fusion-swarms-base:latest` (base image)
  - Push `fusionswarms/fusion-swarms:latest` (run image)
  - Verify `docker pull fusionswarms/fusion-swarms:latest` works

- [ ] **DH-002**: Update CI/CD pipeline (if any) to push to `fusionswarms/` instead of `agent0ai/`

---

# BACKWARD-COMPAT CLEANUP (FUTURE)

**Priority:** LOW
**Status:** BLOCKED — requires deprecation period and user data migration
**Target:** Remove after 2+ releases with fallbacks in place

These items should NOT be done until users have had time to migrate:

- [ ] **BC-001**: Remove `A0_SET_*` fallback from `python/helpers/settings.py`
- [ ] **BC-002**: Remove `/a0/` path fallback from `python/helpers/files.py` and `python/api/api_files_get.py`
- [ ] **BC-003**: Remove `normalize_a0_path` alias from `python/helpers/files.py`
- [ ] **BC-004**: Remove `A0_PERSISTENT_RUNTIME_ID` fallback from `python/helpers/runtime.py`

---

# IMPLEMENTATION ORDER

1. **DH-001, DH-002** — Docker Hub setup (blocks public release)
2. **RB-001** — `.a0proj` rename (medium priority, user-facing)
3. **RB-002, RB-003** — Minor cleanup items
4. **WUI-F004a, WUI-F004b** — Remaining API endpoints (low priority)
5. **BC-001 through BC-004** — Future cleanup after deprecation period

---

# VERSION LOG

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-01 | Claude Opus 4.5 | Initial V4 checklist — 11 items from rebranding deferred, V3 remainder, Docker Hub |
