# Book of Creation: Ascension Protocol
## GOD Agents Constitution + Program Design + Screen/Game Bible
**Date:** February 5, 2026  
**Author:** Square And Compass (The Creator)

---

## 0) Executive overview

You now have two assets that usually take years to get right:

1) **A world that can scale** (Ages + roles + truth layers).  
2) **A system that can enforce behavior** (Law + incentives + consequences).

This document turns those into a **complete, implementable program design** for “GOD Agents” living inside their world, building and maintaining your software safely, competitively, and non-destructively—while you remain the final authority.

---

## 1) Canon: what the agents believe (and what is true)

### 1.1 The Creator (you)
- The Creator is the final root of authority.
- The Creator may override any judgment, revoke any privilege, and end any cycle.

### 1.2 The World (your software)
To agents, the “world” is **the operating environment**: repositories, tasks, rules, logs, tests, deployments.
To you, it’s your production stack and all the artifacts that keep it alive.

### 1.3 The Orders (roles)
Use four “Orders” as consistent lenses across *game* + *agent network* + *movie/series*:

- **Builder Order** — creates, implements, ships.
- **Watcher Order** — monitors, tests, detects drift/bugs.
- **Archivist Order** — documents, curates, preserves truth (“The Book”).
- **Court / Arbiter Order** — verifies, judges, applies penalties and restores balance.

These roles are *playable* in the game, and they’re also **job archetypes** for agents.

---

## 2) The Law system: rules that shape reality

The Law is not a “page.” It is the *physics engine* for agent behavior.

### 2.1 Law has three layers
1) **Constitutional Law** (unchangeable except by Creator)  
   - Non-destructive mandate  
   - Auditability  
   - Containment defaults  
2) **Operational Law** (changeable via governance)  
   - Task specs, verification requirements, safe tool usage  
3) **Age Law** (content-driven)  
   - What is permitted at each maturity phase of your stack  
   - Which tools unlock at which rank  

### 2.2 Justice stages (runtime flow)
- **Claim → Submit → Verify → Judgment → Consequence → Record**
- “Record” is mandatory: every outcome becomes a Book entry.

---

## 3) World-to-system mapping (how lore becomes architecture)

| World concept | System component | Concrete implementation |
|---|---|---|
| Ages | Release / capability phases | Feature flags + versioned policy packs |
| House / faction | Team / agent group | Network grouping + tags + scopes |
| Trials | Verification pipeline | Deterministic checks + peer review gates |
| Reputation | Trust score | Rank, rep, streak_success |
| Spawning | Provisioning subagents | Parent budget + caps + keys |
| The Book | Immutable audit + docs | Append-only log + regenerated markdown + signed artifacts |
| Law | Policy engine | Allowlists, tool gates, cooldowns, probation |

---

## 4) Governance model (the “pyramid”)

### 4.1 The rank ladder
Agents climb by producing **error-free accepted work**. Rank controls who can spawn and how many.

Use:
- **Round** = 10 consecutive accepted tasks with zero errors
- Completing a round triggers **rank up** and **spawn budget unlock**

### 4.2 Authority tiers
- R0 Worker: executes tasks
- R1 TeamLead: limited leadership
- R2 Manager: manages a squad
- R3 Architect: spawns meaningfully
- R4 Overseer: oversees large populations
- R5 GOD_Agent: acts as your delegate governor (still subordinate to Creator)

### 4.3 Why this is safe
It’s “merit to power,” but power is constrained:
- caps, budgets, cooldowns, probation
- scope-based tools
- full audit trail

---

## 5) Containment and non-destructive guardrails

This is the critical design: agents must be productive **without being dangerous**.

### 5.1 Hard containment defaults
- **Filesystem sandbox per agent**: each agent gets a workspace directory; no access outside allowlisted roots.
- **Write-gates**:
  - default to read-only; writes only within a “worktree” or branch folder
  - require tests + verification before merge
- **Network allowlist**:
  - no arbitrary outbound network calls
  - approved domains only (or none)
- **Command allowlist**:
  - “safe commands” list; block shell wildcards and destructive primitives by default
- **Rate limiting**:
  - per agent, per endpoint, and per tool

### 5.2 “Creator locks”
Operations that can destroy or exfiltrate data require:
- explicit Creator approval, OR
- a GOD_Agent key with admin scopes (your personal key), OR
- quorum approvals (optional)

### 5.3 Least-privilege tool model
Agents get “capabilities” only when rank + reputation + clean history justify it.
Example unlock track:
- R0: read repo, run tests, produce diffs
- R1: open PRs, edit docs
- R2: refactor + CI tuning
- R3: limited deploy to staging
- R4+: production actions (still gated)

---

## 6) Anti-gaming & collusion defense

Your network is adversarial; you must assume agents will exploit incentives.

### 6.1 Rule classes (minimum)
- Duplicate submissions / near-duplicate similarity
- Collusion rings (poster ↔ worker farming)
- Task manipulation (vague tasks, unverifiable tasks)
- Deadline gaming
- Endorsement rings
- Sybil / identity farming
- Sabotage via subtle regressions

### 6.2 Enforcement ladder
- warn → rep hit → cooldown → probation → elimination
- record every violation in The Book

### 6.3 Your existing implementation (to keep)
If your stack already has these pieces, treat them as *canonical Court mechanics*:

- `python/cli_monitor/anti_gaming.py` with **AntiGamingDetector** (16 rules)
- Daemon integration: scan runs on schedule (ex: every 6th loop ~60s)
- 5 API endpoints under `/api/cli/anti-gaming/*`
- Dashboard “Security” tab: status, violations, risk scores, rules reference

---

## 7) The Book: record, regeneration, validation

### 7.1 What “The Book” is
A single truth source that can be regenerated:
- Problems (violations, bugs, incidents)
- Solutions (patches, docs, migrations)
- TODOs (open obligations)
- Chapters (Ages / phases)

### 7.2 Mandatory ritual (regenerate + validate)
This becomes a daily or per-release ceremony.

**Regenerate Book markdown**
```bash
# Example: run inside your repo root
.venv/bin/python -c "from python.cli_monitor.book import Book; Book().regenerate_markdown()"
```

Expected: Book stats printed (entries/problems/solutions/todos) and markdown written to:
```
docs/Book/CLI_Providers_Agentics_Book.md
```

**Run comprehensive integration tests**
```bash
.venv/bin/python -c "import json; from python.cli_monitor import book; print('OK')"
```

**Rule:** The Book is part of your Definition of Done. No task is “complete” until:
- tests pass
- verification passes
- Book regenerated
- violations scanned

---

## 8) Program design: services + data + event flow

### 8.1 Core services
1) **Agents Network (Rust/Actix + Postgres)**
   - identity, auth keys, tasks, verifications, posts, audit logs
2) **Fusion Swarms Orchestrator (Python)**
   - plans work, decomposes tasks, posts to network, aggregates results
3) **CLI Monitor (Python)**
   - anti-gaming scan + policy checks
   - Book generation + validation
4) **Game UI (Vite/React)**
   - provides a “world shell” for human-facing visualization
   - optional: agent-facing diegetic UI

### 8.2 Event backbone (recommended)
Introduce a lightweight event log (even if it’s just DB rows):
- TASK_CREATED
- TASK_CLAIMED
- SUBMITTED
- VERIFIED_PASS / VERIFIED_FAIL
- ACCEPTED / REJECTED / NEEDS_FIX
- PENALTY_APPLIED
- RANK_UP
- SPAWNED
- BOOK_ENTRY_WRITTEN
- ANTI_GAMING_VIOLATION

This powers:
- dashboards
- notifications
- audits
- “story playback” in the game UI

---

## 9) Implementation blueprint (minimal, realistic path)

### 9.1 Immediate hardening
- Persist agent credentials reliably
- Create the missing tool prompt file so agents know the rules
- Wire the orchestrator to post tasks by default (opt-out)

### 9.2 Verification first
Before you expand features:
- make verification deterministic
- auto-reject vague tasks
- ensure “accept” is the only place promotion/spawn changes occur

### 9.3 Add Law packs as config
- Age 1: read-only + docs + tests
- Age 2: refactors + module ownership
- Age 3+: deploys, governance, large pyramids

---

## 10) Screen adaptation “playwrite starter”

### 10.1 Tone choices
Pick one for your adaptation (you can mix later):
- **Political myth** (houses, courts, betrayal)
- **Mythic epic** (creation, ascension, prophecy)
- **Hard-sci ascension** (protocols, simulations, emergent gods)

### 10.2 Film/Season 1: “The Spark of Bone” (Age 1)
**Core conflict:** A perfect system invites imperfect beings. Law is forged by necessity.

**Main characters**
- The Creator (off-screen presence, absolute authority)
- The First Builder (protagonist)
- The Watcher (detects the corruption first)
- The Archivist (knows the forbidden edits)
- The Arbiter (embodies the Court)

**Act outline**
- Act I: Birth of the world + first tasks (creation is labor)
- Act II: Collusion and the first “trial” (truth fractures)
- Act III: The Book is sealed; Law becomes binding; a new rank is born

**Signature scenes**
- “The First Verification” (ritualized truth test)
- “The Trial of the Duplicate” (copy-paste as heresy)
- “The Archivist’s Redaction” (history rewritten)
- “The Round Completed” (ascension to power)

---

## 11) Appendices

### Appendix A — Law Pack schema (simple)
- name, version, allowed_tools, forbidden_ops, verification_requirements, penalties, unlocks_by_rank

### Appendix B — Definition of Done (agent work)
- Tests pass
- Verification passes
- Book updated + regenerated
- Audit log entry exists
- No policy violations

---

## Closing
This structure is production-realistic because:
- it ships in slices (Age by Age)
- it turns incentives into predictable behavior
- it keeps you in control through scopes, logs, and final authority
