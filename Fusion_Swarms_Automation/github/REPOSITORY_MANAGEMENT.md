# Repository Management

## Project Identity

| Field | Value |
|-------|-------|
| Project Name | Fusion Swarms Of Agents |
| Description | Multi-Agent Swarm Orchestration Platform |
| Creator / Developer | SquareandCompass1 (Square and Compass 1) |
| Organization | Fusion.AI.Labs (GitHub: `Fusion-AI-Labs-Innov`) |
| License | Private / Proprietary |

## Repositories

### 1. Personal Repository (Primary)

- **URL:** https://github.com/SquareandCompass/Fusion-Swarms-Of-Agents
- **SSH:** `git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git`
- **Visibility:** Private
- **Owner:** SquareandCompass (personal GitHub account)
- **Role:** Primary development repo, source of truth

### 2. Organization Repository (Mirror)

- **URL:** https://github.com/Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents
- **SSH:** `git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git`
- **Visibility:** Private
- **Owner:** Fusion-AI-Labs-Innov (organization)
- **Role:** Organization-level mirror, receives all pushes automatically
- **Created:** 2026-02-03

## GitHub Organizations Owned by SquareandCompass1

| Organization | GitHub Handle |
|-------------|--------------|
| Fusion.AI.Labs Innovation | `Fusion-AI-Labs-Innov` |
| Fusion AI Labs | `Fusion-AI-Labs` |
| Daphne Homes | `Daphne-Homes` |
| Electrolux Fleet Automation | `Electrolux-Fleet-Automation-Software` |
| Greniers Towing And Truck Shop | `Greniers-Towing-And-Truck-Shop` |
| Legitimate Home Care | `Legitimate-Home-Care` |
| LHC Transport Services | `LHC-Transport-Services` |
| Power BDA Energy | `Power-BDA-Energy` |
| SquareAndCompass 2 | `SquareAndCompass-2` |
| SquareAndCompass 3 | `SquareandCompass-3` |
| SquareAndCompass 4 | `SquareAndCompass-4` |
| Uprighted Learners | `uprighted-learners` |

## Remote Configuration

The `origin` remote is configured for **dual-push** (see `GITHUB_DUAL_PUSH_SETUP.md`):

```
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (fetch)
origin  git@github.com:SquareandCompass/Fusion-Swarms-Of-Agents.git (push)
origin  git@github.com:Fusion-AI-Labs-Innov/Fusion-Swarms-Of-Agents.git (push)
```

## Directory Structure (Top Level)

```
0_Fusion_Swarms_Of_Agents/
  agents/                  # Agent definitions and profiles
  bin/                     # Executable scripts
  browser-extension/       # Browser extension for UI
  conf/                    # Configuration files
  docker/                  # Docker setup
  docs/                    # Project documentation
  Fusion_Swarms_Automation/  # Automation docs (this folder)
    github/                # GitHub-specific documentation
  god_agent_network/       # Rust-based god agent network
  instruments/             # Agent instruments/tools
  knowledge/               # Knowledge base
  lib/                     # Shared libraries
  logs/                    # Application logs
  memory/                  # Agent memory storage
  n8n_stack/               # n8n workflow stack
  prompts/                 # Prompt templates
  python/                  # Python modules
  Quantum_Computing/       # Quantum computing research
  queue/                   # Task queue
  rules/                   # System rules
  rust_core/               # Rust core libraries
  scripts/                 # Utility scripts
  tests/                   # Test suites
  webui/                   # Web UI frontend
```

## Attribution

**All code in this repository is created and developed by SquareandCompass1.**

The project operates under the Fusion.AI.Labs organization (`Fusion-AI-Labs-Innov`) on GitHub. SquareandCompass1 is the sole owner of both the personal account and the organization.
