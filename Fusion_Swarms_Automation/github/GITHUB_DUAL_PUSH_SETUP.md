# GitHub Dual-Push Setup

## Overview

This project pushes to **two GitHub repositories** simultaneously with a single `git push` command.

| Target | Repository URL | Purpose |
|--------|---------------|---------|
| Personal | `git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git` | Owner's personal repo (original) |
| Organization | `git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git` | Fusion.AI.Labs organization repo |

## How It Works

Git's `origin` remote is configured with **one fetch URL** and **two push URLs**:

```
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (fetch)
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (push)
origin  git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git (push)
```

When you run:

```bash
git push origin master
```

Git pushes to **both** repositories in sequence. If one fails, the other still completes.

## How This Was Configured

The following commands were run on **2026-02-03**:

```bash
# 1. Create the org repo (private)
gh repo create Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents \
  --private \
  --description "Fusion.AI.Labs - Multi-Agent Swarm Orchestration Platform"

# 2. Add dual push URLs to origin
git remote set-url --add --push origin git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git
git remote set-url --add --push origin git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git
```

## Verification

To verify the dual-push configuration at any time:

```bash
git remote -v
```

Expected output:

```
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (fetch)
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (push)
origin  git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git (push)
```

## Troubleshooting

### Push rejected (non-fast-forward)

If one remote is ahead of local:

```bash
git fetch origin
git log --oneline origin/master..HEAD   # see what you have locally that remote doesn't
git log --oneline HEAD..origin/master   # see what remote has that you don't
```

Then either:
- `git pull --rebase origin master` to integrate remote changes, or
- `git push origin master --force` **only if you are certain** your local is the source of truth.

### SSH key issues

This setup uses the SSH key at `/home/blackarch/.ssh/fusion_ai_labs_ed25519.pub` which was uploaded to GitHub on 2026-02-03 with the title "Fusion-AI-Labs-Workstation".

To test SSH connectivity:

```bash
ssh -T git@github.com
```

### Removing a push URL

If you ever need to remove the org push URL:

```bash
git remote set-url --delete --push origin git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git
```

## Important Notes

- **Fetch** only pulls from the personal repo (SquareandCompass). If someone pushes directly to the org repo, you won't see those changes unless you add a separate fetch remote.
- **All commits** are authored by `Square and Compass 1` (the git user.name configured on this machine).
- **Both repos are private**.
