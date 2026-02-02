# Fusion Swarms Of Agents - Onboarding & Installation Guide

**Date:** 02-02-2026  
**Version:** 1.0  
**Target Platform:** Arch Linux / Rust  
**Package Managers:** pacman, yay (AUR)

---

## Table of Contents

1. [First Run Onboarding](#1-first-run-onboarding)
2. [Installation Methods](#2-installation-methods)
3. [Development Channels](#3-development-channels)
4. [CLI Reference](#4-cli-reference)
5. [Docker Setup](#5-docker-setup-optional)
6. [Troubleshooting](#6-troubleshooting)

---

## 1. First Run Onboarding

The onboarding flow provides a smooth "day 0" experience. Pick where the Gateway runs, connect authentication, run the wizard, and let the agent bootstrap itself.

### Onboarding Page Order

1. Welcome + security notice
2. Gateway selection (Local / Remote / Configure later)
3. Authentication (Anthropic OAuth) — local only
4. Setup Wizard (Gateway-driven)
5. Permissions
6. CLI (optional)
7. Onboarding chat (dedicated session)
8. Ready

### 1.1 Welcome + Security Notice

Read the security notice displayed and decide accordingly.

### 1.2 Local vs Remote Gateway

Choose where the Gateway runs:

| Mode | Description | Authentication |
|------|-------------|----------------|
| **Local** (this machine) | Onboarding runs OAuth flows and writes credentials locally | OAuth supported |
| **Remote** (SSH/Tailscale) | Gateway runs on another machine | Credentials must exist on gateway host |
| **Configure later** | Skip setup, leave app unconfigured | Manual setup required |

**Gateway Auth Tip:** The wizard generates a token even for loopback connections. Local WebSocket clients must authenticate. If you disable auth, any local process can connect — use only on fully trusted machines. Use a token for multi-machine access or non-loopback binds.

### 1.3 Local-Only Auth (Anthropic OAuth)

The Desktop app supports Anthropic OAuth:

```
1. Opens browser for OAuth (PKCE)
2. Ask user to paste the code#state value
3. Writes credentials to ~/.fusion/credentials/oauth.json
```

Other providers (OpenAI, custom APIs) are configured via environment variables or config files.

### 1.4 Setup Wizard (Gateway-Driven)

The app runs the same setup wizard as the CLI, keeping onboarding in sync with Gateway-side behavior.

### 1.5 Permissions

Onboarding requests permissions for:

- Notifications
- Accessibility
- Screen Recording
- Microphone / Speech Recognition
- Automation

### 1.6 CLI (Optional)

The app can install the global `fusion` CLI via the package manager (`yay`) so terminal workflows and systemd tasks work out of the box.

### 1.7 Onboarding Chat (Dedicated Session)

After setup, the app opens a dedicated onboarding chat session so the agent can introduce itself and guide next steps.

### 1.8 Agent Bootstrap Ritual

On the first agent run, Fusion Swarms bootstraps a workspace (default `~/.fusion/workspace`):

1. Seeds `AGENTS.md`, `BOOTSTRAP.md`, `IDENTITY.md`, `USER.md`
2. Runs a short Q&A ritual (one question at a time)
3. Writes identity + preferences to `IDENTITY.md`, `USER.md`, `SOUL.md`
4. Removes `BOOTSTRAP.md` when finished (runs once)

### 1.9 Optional: Gmail Hooks (Manual)

Gmail Pub/Sub setup is currently a manual step:

```bash
fusion webhooks gmail setup --account you@gmail.com
```

See `/automation/gmail-pubsub` for details.

### 1.10 Remote Mode Notes

When the Gateway runs on another machine, credentials and workspace files live on that host. If you need OAuth in remote mode, create on the gateway host:

- `~/.fusion/credentials/oauth.json`
- `~/.fusion/agents/<agentId>/agent/auth-profiles.json`

---

## 2. Installation Methods

### System Requirements

- Arch Linux (or Arch-based distro)
- `pacman` and `yay` (or your preferred AUR helper)
- Rust toolchain (only if building from source)

### 2.1 AUR Install (Recommended)

Installs `fusion` globally via the AUR and runs onboarding:

```bash
yay -S fusion-swarms
```

**Non-interactive install** (skip onboarding):

```bash
fusion onboard --no-onboard
```

### 2.2 Global Install (Manual - Binary)

If you have a pre-built binary:

```bash
sudo pacman -U fusion-swarms-x.x.x-x86_64.pkg.tar.zst
fusion onboard --install-daemon
```

### 2.3 From Source (Contributors/Dev)

Requires Rust and Cargo:

```bash
git clone https://github.com/fusion-swarms/fusion.git
cd fusion
cargo install --path .
fusion onboard --install-daemon
```

**Tip:** If you don't have a global install yet, run repo commands via `cargo run --bin fusion ...`.

### 2.4 After Install

Run onboarding:

```bash
fusion onboard --install-daemon
```

Quick check:

```bash
fusion doctor
```

Check gateway health:

```bash
fusion status
fusion health
```

Open the dashboard:

```bash
fusion dashboard
```

### 2.5 Update / Uninstall

**Updates:**

```bash
yay -S fusion-swarms
# or
fusion update
```

**Migrate to new machine:** See migration documentation

**Uninstall:**

```bash
yay -R fusion-swarms
```

### 2.6 Installer Internals

Fusion Swarms ships an AUR package for easy installation on Arch Linux.

**AUR Package (`fusion-swarms`):**

1. Detects OS (must be Arch Linux)
2. Ensures latest dependencies via `pacman`
3. Compiles the Rust binary (or fetches pre-built binary depending on PKGBUILD)
4. Installs the `fusion` binary to `/usr/bin/`
5. Installs systemd service files
6. Runs `fusion doctor --non-interactive` (best effort) if upgrading

### 2.7 Troubleshooting: `fusion` not found (PATH)

If `fusion` is not found after install, ensure `/usr/bin` is in your `$PATH`:

```bash
echo $PATH | grep /usr/bin
```

If not, add it to your shell startup file:

**zsh** (`~/.zshrc`):
```bash
export PATH="/usr/bin:$PATH"
```

**bash** (`~/.bashrc`):
```bash
export PATH="/usr/bin:$PATH"
```

---

## 3. Development Channels

Fusion Swarms ships three update channels:

| Channel | Description |
|---------|-------------|
| `stable` | Latest stable release tag |
| `beta` | Builds under test |
| `dev` | Moving head of main (git) |

### Switching Channels

**Git checkout:**

```bash
fusion update --channel stable
fusion update --channel beta
fusion update --channel dev
```

`stable`/`beta` check out the latest matching tag. `dev` switches to main and rebases on the upstream.

**AUR/Global install:**

```bash
yay -S fusion-swarms  # updates to latest stable
```

To track beta or dev via AUR, edit the PKGBUILD or use the `-git` version (`fusion-swarms-git`).

**Tip:** If you want stable + dev in parallel, keep two clones and point your gateway at the stable one.

### Plugins and Channels

When you switch channels, Fusion Swarms syncs plugin sources based on the environment.

---

## 4. CLI Reference

### Global Flags

| Flag | Description |
|------|-------------|
| `--dev` | Isolate state under `~/.fusion-dev` |
| `--profile <name>` | Isolate state under `~/.fusion-<name>` |
| `--no-color` | Disable ANSI colors |
| `--json` | Machine-readable output |
| `-V, --version` | Print version and exit |

### Command Tree

```bash
fusion [--dev] [--profile <name>] <command>
```

### Subcommands Reference

#### Setup Commands

```bash
fusion setup                          # Initial setup
fusion onboard                        # Run onboarding wizard
fusion onboard --workspace <dir>      # Specify workspace
fusion onboard --reset                # Reset configuration
fusion onboard --non-interactive      # Non-interactive mode
fusion onboard --mode <local|remote>  # Gateway mode

fusion configure                      # Configure settings
fusion config get <path>              # Get config value
fusion config set <path> <value>      # Set config value

fusion doctor                         # Health check
fusion doctor --non-interactive       # Non-interactive check
```

#### Gateway Commands

```bash
fusion gateway                        # Gateway management
fusion gateway start                  # Start gateway
fusion gateway stop                   # Stop gateway
fusion gateway --port <port>          # Set port
fusion gateway --bind <lan|loopback>  # Bind address
fusion gateway --token <token>        # Auth token

fusion status                         # Show status
fusion status --all                   # All components
fusion status --deep                  # Deep check

fusion health                         # Health check
fusion health --json                  # JSON output

fusion logs                           # View logs
```

#### Messaging Commands

```bash
fusion message                        # Send messages
fusion message send \
  --channel discord \
  --target <id> \
  --message "Hello"

fusion message poll \
  --channel telegram \
  --poll-question "Pick one" \
  --poll-option A

fusion channels                       # Channel management
fusion channels list                  # List channels
fusion channels add \
  --channel telegram \
  --token "<token>"

fusion channels login                 # Login to channels
fusion channels logs                  # Channel logs
```

#### Agent Commands

```bash
fusion agent                          # Single agent interaction
fusion agent --message "Summarize logs" --deliver

fusion agents                         # Agent management
fusion agents list                    # List agents
fusion agents add work \
  --workspace ~/.fusion-work          # Add agent
```

#### Tool Commands

```bash
fusion browser                        # Browser automation
fusion browser start                  # Start browser
fusion browser open https://example.com
fusion browser screenshot

fusion sandbox                        # Sandbox management
```

#### System Commands

```bash
fusion system                         # System info
fusion cron                           # Cron jobs
fusion cron list                      # List jobs
fusion cron add \
  --name "Daily Report" \
  --at "09:00" \
  --system-event "run_daily"

fusion nodes                          # Node management
fusion nodes list                     # List nodes
fusion nodes invoke \
  --node <id> \
  --command "reboot"

fusion node                           # Node host
fusion node run --host <gateway-host>
fusion node status
```

#### Model Commands

```bash
fusion models                         # Model management
fusion models list                    # List models
fusion models set <model>             # Set default model
fusion models auth setup-token \
  --provider anthropic                # Setup auth
```

#### Plugin Commands

```bash
fusion plugins                        # Plugin management
fusion plugins list                   # List plugins
fusion plugins info <id>              # Plugin info
fusion plugins install <path>         # Install plugin
fusion plugins enable <id>            # Enable plugin
```

#### Memory Commands

```bash
fusion memory                         # Vector memory
fusion memory status                  # Memory status
fusion memory search "<query>"        # Search memory
```

#### Security Commands

```bash
fusion security                       # Security tools
fusion security audit                 # Audit config + local state
```

#### Reset / Uninstall

```bash
fusion reset                          # Reset state
fusion reset --scope full             # Full reset

fusion uninstall                      # Uninstall
fusion uninstall --all                # Complete removal
```

---

## 5. Docker Setup (Optional)

Docker is optional. Use it only if you want a containerized gateway or to validate the Docker flow.

### Is Docker Right for Me?

| Yes | No |
|-----|-----|
| You want an isolated, throwaway gateway environment | You're running on your own machine and want the fastest dev loop |

**Note:** Agent sandboxing uses Docker too, but does not require the full gateway to run in Docker. See Sandboxing documentation.

### Requirements

- Docker (or Docker Engine) + Docker Compose v2
- Enough disk space for images + logs

### Quick Start (Recommended)

From repo root:

```bash
./docker-setup.sh
```

This script:
1. Builds the gateway Rust image
2. Runs the onboarding wizard
3. Prints optional provider setup hints
4. Starts the gateway via Docker Compose
5. Generates a gateway token and writes it to `.env`

### Manual Flow (Compose)

```bash
docker build -t fusion-swarms:local -f Dockerfile .
docker compose run --rm fusion-cli onboard
docker compose up -d fusion-gateway
```

### Control UI Token + Pairing (Docker)

If you see "unauthorized", fetch a fresh dashboard link:

```bash
docker compose run --rm fusion-cli dashboard --no-open
docker compose run --rm fusion-cli devices list
docker compose run --rm fusion-cli devices approve <requestId>
```

### Persist Container Home (Optional)

To persist `/home/fusion`, set a named volume:

```bash
export FUSION_HOME_VOLUME="fusion_home"
./docker-setup.sh
```

### Power-User / Full-Featured Container (Opt-In)

The default Docker image is security-first and runs as a non-root user. For a more full-featured container, use opt-in knobs:

**Bake system dependencies:**

```bash
export FUSION_DOCKER_PACKAGES="git curl jq"
./docker-setup.sh
```

### Faster Rebuilds

Order your Dockerfile to cache Rust dependencies layers:

```dockerfile
FROM rust:bookworm-slim as builder
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /app/target/release/fusion /usr/local/bin/fusion
CMD ["fusion"]
```

### Health Check

```bash
docker compose exec fusion-gateway \
  fusion health --token "$FUSION_GATEWAY_TOKEN"
```

---

## 6. Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| `fusion: command not found` | Check `$PATH` includes `/usr/bin` |
| Gateway connection refused | Verify gateway is running: `fusion status` |
| OAuth fails in remote mode | Create credentials on gateway host manually |
| Permission denied | Check file permissions in `~/.fusion/` |
| Docker "unauthorized" | Fetch fresh token: `fusion dashboard --no-open` |

### Diagnostic Commands

```bash
# Full health check
fusion doctor

# Deep status check
fusion status --all --deep

# JSON output for parsing
fusion health --json

# Check logs
fusion logs

# Reset and retry
fusion reset --scope full
fusion onboard --install-daemon
```

### Getting Help

1. Check the logs: `fusion logs`
2. Run health check: `fusion doctor`
3. Consult the community showcase documentation
4. File an issue with `fusion doctor --json` output

---

**Last Updated:** 2026-02-02  
**Documentation Version:** 1.0
