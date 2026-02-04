# Version Control Policy

## Git Configuration

| Setting | Value |
|---------|-------|
| `user.name` | `Square and Compass 1` |
| Branch | `master` (single-branch workflow) |
| Protocol | SSH |
| SSH Key | `/home/blackarch/.ssh/fusion_ai_labs_ed25519.pub` |
| Key Title on GitHub | `Fusion-AI-Labs-Workstation` |

## Branching Strategy

Currently using a **single-branch** (`master`) workflow. All work is committed directly to `master`.

### Future Consideration

If the project grows to need feature branches:

```
master              # stable, production-ready
  feature/<name>    # new features
  fix/<name>        # bug fixes
  docs/<name>       # documentation updates
```

## Commit Standards

### Message Format

```
<type>: <short description>

[optional body with details]

Co-Authored-By: <agent name if applicable>
```

### Commit Types

| Type | Usage |
|------|-------|
| `Add` | New feature or file added |
| `Fix` | Bug fix |
| `Update` | Enhancement to existing feature |
| `Refactor` | Code restructure, no behavior change |
| `Docs` | Documentation only |
| `Phase N` | Multi-phase project milestone |
| `Sync` | Full codebase synchronization |

### Examples from This Repo

```
Add Quantum Computing research, god_agent_network Rust core, docs, embeddings
Full system update: dp-* dashboard migration, performance fixes, knowledge base, bug fixes
Fix agent response delay and add all provider configurations
Fix WebSocket 'Invalid frame header' by excluding socket.io from gzip
Phase 10: Harden swarm orchestration with persistence, timeouts, health check
```

## Push Policy

### Dual-Push (Current)

Every `git push origin master` pushes to:

1. `git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git`
2. `git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git`

### Force Push Policy

- **Avoid force push** unless histories have diverged and local is the source of truth.
- Before any force push, always verify:
  1. No one else has pushed commits you'd lose.
  2. Your local branch contains all the work you need.
  3. Run `git log --oneline -20` to confirm.

### Pre-Push Checklist

Before pushing:

1. `git status` -- ensure working tree is clean or changes are intentionally staged.
2. `git log --oneline -5` -- verify recent commits look correct.
3. `git remote -v` -- confirm dual-push is still configured.
4. `git push origin master` -- push to both repos.

## Known History Issue (2026-02-03)

The personal repo (`SquareandCompass/Fusion-Swarms-Of-Agents`) had a forced update at some point, causing local and remote histories to diverge (same commit messages, different SHA hashes). This needs to be resolved by either:

- Rebasing local onto remote: `git pull --rebase origin master`
- Force-pushing local to remote: `git push origin master --force`

The correct choice depends on which history is the canonical source of truth. **The user (SquareandCompass1) must decide.**

## Tags and Releases

No tags or releases have been created yet. When the project reaches a stable milestone, consider:

```bash
git tag -a v1.0.0 -m "First stable release"
git push origin --tags    # pushes tags to both repos via dual-push
```
