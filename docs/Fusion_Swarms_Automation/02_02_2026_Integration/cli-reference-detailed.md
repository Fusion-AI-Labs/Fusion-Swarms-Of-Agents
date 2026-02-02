# Fusion Swarms Of Agents - Detailed CLI Reference

**Date:** 02-02-2026  
**Version:** 1.0  
**Target Platform:** Arch Linux / Rust  
**Package Managers:** pacman, yay (AUR)

---

## Table of Contents

1. [CLI Channels](#1-cli-channels)
2. [CLI Directory](#2-cli-directory)
3. [CLI Skills](#3-cli-skills)
4. [CLI Plugins](#4-cli-plugins)
5. [CLI Memory](#5-cli-memory)
6. [CLI Models](#6-cli-models)
7. [CLI Logs](#7-cli-logs)
8. [CLI System](#8-cli-system)
9. [CLI Nodes](#9-cli-nodes)
10. [CLI Approvals](#10-cli-approvals)
11. [CLI Gateway](#11-cli-gateway)
12. [CLI TUI](#12-cli-tui)
13. [CLI Voicecall](#13-cli-voicecall)
14. [CLI Cron](#14-cli-cron)
15. [CLI DNS](#15-cli-dns)
16. [CLI Docs](#16-cli-docs)
17. [CLI Hooks](#17-cli-hooks)
18. [CLI Pairing](#18-cli-pairing)
19. [CLI Security](#19-cli-security)
20. [CLI Update](#20-cli-update)
21. [CLI Sandbox](#21-cli-sandbox)

---

## 1. CLI Channels

Manage chat channel accounts and their runtime status on the Gateway.

### Common Commands

```bash
# List all channels
fusion channels list

# Check channel status
fusion channels status

# Show channel capabilities
fusion channels capabilities
fusion channels capabilities --channel discord --target channel:123

# Resolve names to IDs
fusion channels resolve --channel slack "#general" "@jane"

# View channel logs
fusion channels logs --channel all
```

### Add / Remove Accounts

```bash
# Add a channel account
fusion channels add --channel telegram --token <bot-token>

# Remove a channel account
fusion channels remove --channel telegram --delete
```

**Tip:** Run `fusion channels add --help` to see per-channel flags (token, app token, signal-cli paths, etc).

### Login / Logout (Interactive)

```bash
# Interactive login
fusion channels login --channel whatsapp

# Logout
fusion channels logout --channel whatsapp
```

### Troubleshooting

Run `fusion status --deep` for a broad probe. Use `fusion doctor` for guided fixes.

- `fusion channels list` prints provider-specific errors (e.g., HTTP 403)
- Use `--no-usage` if scope permissions are missing, or re-auth

### Capabilities Probe

Fetch provider capability hints plus static feature support:

```bash
# List all capabilities
fusion channels capabilities

# Check specific channel/target
fusion channels capabilities --channel discord --target channel:123
```

**Notes:**
- `--channel` is optional; omit it to list every channel (including extensions)
- `--target` accepts `channel:<id>` or a raw numeric channel id (Discord only)
- Probes are provider-specific: Discord intents, Slack scopes, Telegram bot flags, etc.

### Resolve Names to IDs

Resolve channel/user names to IDs using the provider directory:

```bash
# Slack example
fusion channels resolve --channel slack "#general" "@jane"

# Discord example
fusion channels resolve --channel discord "My Server/#support" "@someone"
```

---

## 2. CLI Directory

Directory lookups for channels that support it (contacts/peers, groups, and "me").

### Common Flags

| Flag | Description |
|------|-------------|
| `--channel <name>` | Channel id/alias (required when multiple channels are configured) |
| `--account <id>` | Account id (default: channel default) |
| `--json` | Output JSON |

**Notes:**
- `directory` helps you find IDs to use with `fusion message send`
- For many channels, results are config-backed rather than a live provider directory

### Using Results with Message Send

```bash
# Find peers
fusion directory peers list --channel slack --query "U0"

# Send message using resolved ID
fusion message send --channel slack --target user:U012ABCDEF --message "hello"
```

### ID Formats (by Channel)

| Channel | Format |
|---------|--------|
| **WhatsApp** | `+15551234567` (DM), `1234567890-1234567890@g.us` (group) |
| **Telegram** | `@username` or numeric chat id; groups are numeric ids |
| **Slack** | `user:U…` and `channel:C…` |
| **Discord** | `user:<id>` and `channel:<id>` |
| **Matrix** (plugin) | `user:@user:server`, `room:!roomId:server`, or `#alias:server` |
| **Microsoft Teams** (plugin) | `user:<id>` and `conversation:<id>` |

### Self ("me")

```bash
fusion directory self --channel zalouser
```

### Peers (Contacts/Users)

```bash
# List all peers
fusion directory peers list --channel zalouser

# Search peers
fusion directory peers list --channel zalouser --query "name"
```

### Groups

```bash
# List groups
fusion directory groups list --channel zalouser

# List group members
fusion directory groups members --channel zalouser --group-id <id>
```

---

## 3. CLI Skills

Inspect skills (bundled + workspace + managed overrides) and see what's eligible vs missing requirements.

### Commands

```bash
# List all skills
fusion skills list

# List eligible skills only
fusion skills list --eligible

# Get skill info
fusion skills info <name>

# Check skill requirements
fusion skills check
```

---

## 4. CLI Plugins

Manage Gateway plugins/extensions (loaded in-process).

### Commands

```bash
# List plugins
fusion plugins list

# Get plugin info
fusion plugins info <id>

# Enable/disable plugins
fusion plugins enable <id>
fusion plugins disable <id>

# Plugin diagnostics
fusion plugins doctor

# Update plugins
fusion plugins update <id>
fusion plugins update --all
```

**Note:** Bundled plugins ship with Fusion Swarms but start disabled. Use `plugins enable` to activate them. All plugins must ship a `fusion.plugin.json` file with an inline JSON Schema (`configSchema`).

### Install

```bash
fusion plugins install <path-or-spec>
```

**Security Note:** Treat plugin installs like running code.

**Supported archives:** `.zip`, `.tgz`, `.tar.gz`, `.tar`

Use `--link` to avoid copying a local directory (adds to `plugins.load.paths`):

```bash
fusion plugins install -l ./my-plugin
```

### Update

```bash
# Update specific plugin
fusion plugins update <id>

# Update all plugins
fusion plugins update --all
```

Updates apply to plugins tracked in `plugins.installs`.

---

## 5. CLI Memory

Manage semantic memory indexing and search. Provided by the active memory plugin.

### Examples

```bash
# Check memory status
fusion memory status
fusion memory status --deep

# Index memory
fusion memory index

# Search memory
fusion memory search "release checklist"

# Agent-scoped memory
fusion memory status --agent main
fusion memory index --agent main
```

### Options

| Option | Description |
|--------|-------------|
| `--agent <id>` | Scope to a single agent |
| `--verbose` | Emit detailed logs |

---

## 6. CLI Models

Model discovery, scanning, and configuration.

### Common Commands

```bash
# Model status
fusion models status

# List models
fusion models list

# Set default model
fusion models set <model-or-alias>

# Scan for models
fusion models scan
```

`models status` shows the resolved default/fallbacks plus an auth overview. Use `--probe` to run live auth probes.

### Aliases + Fallbacks

```bash
# List aliases
fusion models aliases list

# List fallbacks
fusion models fallbacks list
```

### Auth Profiles

```bash
# Add auth profile
fusion models auth add

# Interactive login
fusion models auth login --provider <id>

# Setup with token
fusion models auth setup-token

# Paste token directly
fusion models auth paste-token
```

---

## 7. CLI Logs

Tail Gateway file logs over RPC.

### Examples

```bash
# View logs
fusion logs

# Follow logs (live)
fusion logs --follow

# JSON output
fusion logs --json

# Limit output
fusion logs --limit 500
```

---

## 8. CLI System

System-level helpers for the Gateway: enqueue system events, control heartbeats, and view presence.

### Common Commands

```bash
# Enqueue system event
fusion system event --text "Check for urgent follow-ups" --mode now

# Heartbeat control
fusion system heartbeat enable
fusion system heartbeat last

# View presence
fusion system presence
```

### System Event

Enqueue a system event on the main session.

```bash
fusion system event --text <text> --mode <mode>
```

| Option | Description |
|--------|-------------|
| `--text <text>` | Required system event text |
| `--mode <mode>` | `now` or `next-heartbeat` |

### System Heartbeat

| Command | Description |
|---------|-------------|
| `last` | Show the last heartbeat event |
| `enable` | Turn heartbeats back on |
| `disable` | Pause heartbeats |

---

## 9. CLI Nodes

Manage paired nodes (devices) and invoke node capabilities.

### Common Commands

```bash
# List nodes
fusion nodes list

# List connected nodes only
fusion nodes list --connected

# List pending pair requests
fusion nodes pending

# Approve a node
fusion nodes approve <requestId>

# Check node status
fusion nodes status
```

### Invoke / Run

```bash
# Invoke a node capability
fusion nodes invoke --node <id|name|ip> --command <command> --params <json>

# Run command on node
fusion nodes run --node <id|name|ip> <command...>
```

---

## 10. CLI Approvals

Manage exec approvals for the local host, gateway host, or a node host.

### Common Commands

```bash
# Get approvals
fusion approvals get

# Get approvals for specific node
fusion approvals get --node <id|name|ip>

# Set approvals from file
fusion approvals set --file ./exec-approvals.json

# Add to allowlist
fusion approvals allowlist add "/usr/bin/uptime"
```

### Notes

- Approvals files are stored per host at `~/.fusion/exec-approvals.json`
- `--agent` defaults to `*`, which applies to all agents

---

## 11. CLI Gateway

The Gateway is Fusion Swarms' WebSocket server.

### Run the Gateway

Run a local Gateway process:

```bash
# Start gateway
fusion gateway

# Foreground alias
fusion gateway run
```

### Options

| Option | Description |
|--------|-------------|
| `--port <port>` | WebSocket port (default 18789) |
| `--bind <loopback|lan|tailnet|auto|custom>` | Listener bind mode |
| `--auth <token|password>` | Auth mode override |
| `--token <token>` | Token override |
| `--tailscale <off|serve|funnel>` | Expose via Tailscale |
| `--allow-unconfigured` | Allow start without config |
| `--dev` | Create dev config + workspace |
| `--verbose` | Verbose logs |

### Query a Running Gateway

```bash
# Health check
fusion gateway health --url ws://127.0.0.1:18789

# Status
fusion gateway status

# Probe
fusion gateway probe
```

### Manage the Gateway Service

On Arch Linux, the service is managed by systemd:

```bash
# Install service
fusion gateway install

# Control service
fusion gateway start
fusion gateway stop
fusion gateway restart

# Uninstall service
fusion gateway uninstall
```

### Discover Gateways (Bonjour)

Scan for Gateway beacons:

```bash
fusion gateway discover
```

---

## 12. CLI TUI

Open the terminal UI connected to the Gateway.

### Examples

```bash
# Default TUI
fusion tui

# Connect to specific gateway
fusion tui --url ws://127.0.0.1:18789 --token <token>

# Specific session
fusion tui --session main --deliver
```

---

## 13. CLI Voicecall

Plugin-provided command (requires voice-call plugin).

### Common Commands

```bash
# Check call status
fusion voicecall status --call-id <id>

# Make a call
fusion voicecall call --to "+15555550123" --message "Hello" --mode notify

# End a call
fusion voicecall end --call-id <id>
```

### Exposing Webhooks (Tailscale)

```bash
# Expose webhook endpoint
fusion voicecall expose --mode serve

# Remove exposure
fusion voicecall unexpose
```

---

## 14. CLI Cron

Manage cron jobs for the Gateway scheduler.

### Common Edits

Update delivery settings:

```bash
fusion cron edit <job-id> --deliver --channel telegram --to "123456789"
```

Disable delivery:

```bash
fusion cron edit <job-id> --no-deliver
```

---

## 15. CLI DNS

DNS helpers for wide-area discovery. Currently focused on CoreDNS (available via pacman on Arch).

### Setup

```bash
# Setup DNS
fusion dns setup

# Apply configuration
fusion dns setup --apply
```

---

## 16. CLI Docs

Search the live docs index.

```bash
# Search docs
fusion docs browser extension
fusion docs sandbox allowHostControl
```

---

## 17. CLI Hooks

Manage agent hooks (event-driven automations).

### List All Hooks

```bash
fusion hooks list
fusion hooks list --eligible
fusion hooks list --verbose
fusion hooks list --json
```

### Get Hook Information

```bash
fusion hooks info <name>
```

### Check Hooks Eligibility

```bash
fusion hooks check
```

### Enable / Disable

```bash
fusion hooks enable <name>
fusion hooks disable <name>
```

**Note:** Restart the gateway after changing hooks.

### Install Hooks

Install a hook pack from a local folder/archive:

```bash
fusion hooks install <path-or-spec>
fusion hooks install -l ./my-hook-pack
```

**Supported archives:** `.zip`, `.tgz`, `.tar.gz`, `.tar`

### Update Hooks

```bash
fusion hooks update <id>
fusion hooks update --all
```

### Bundled Hooks

| Hook | Description |
|------|-------------|
| `session-memory` | Saves session context to memory on `/new` |
| `command-logger` | Logs all command events to `~/.fusion/logs/commands.log` |
| `soul-evil` | Swaps injected SOUL.md content with SOUL_EVIL.md |
| `boot-md` | Runs BOOT.md when the gateway starts |

---

## 18. CLI Pairing

Approve or inspect DM pairing requests.

### Commands

```bash
# List pairing requests
fusion pairing list whatsapp

# Approve pairing
fusion pairing approve whatsapp <code> --notify
```

---

## 19. CLI Security

Security tools (audit + optional fixes).

### Audit

```bash
# Run security audit
fusion security audit

# Deep audit
fusion security audit --deep

# Auto-fix issues
fusion security audit --fix
```

The audit warns when multiple DM senders share the main session and recommends specific scoping for shared inboxes.

---

## 20. CLI Update

Safely update Fusion Swarms.

### Usage

```bash
# Update
fusion update

# Check update status
fusion update status

# Update to specific channel
fusion update --channel beta
```

### Options

| Option | Description |
|--------|-------------|
| `--channel <stable|beta|dev>` | Set the update channel |
| `--no-restart` | Skip restarting the Gateway service |

### What It Does

**AUR (yay):** If installed via the AUR, `fusion update` will prompt you to run `yay -S fusion-swarms` to get the latest binary.

**Git:** If installed from source (git), it switches branches/tags, pulls updates, and rebuilds using `cargo`.

---

## 21. CLI Sandbox

Manage Docker-based sandbox containers for isolated agent execution.

### Sandbox Explain

Inspect effective sandbox mode/scope and tool policy:

```bash
fusion sandbox explain
fusion sandbox explain --agent work
```

### Sandbox List

List all sandbox containers with status:

```bash
fusion sandbox list
fusion sandbox list --json
```

### Sandbox Recreate

Remove containers to force recreation with updated images/config:

```bash
# Recreate all sandboxes
fusion sandbox recreate --all

# Recreate specific agent sandbox
fusion sandbox recreate --agent mybot

# Force recreate
fusion sandbox recreate --force
```

### Use Cases

1. **After updating Docker images:**
   ```bash
   docker pull ...
   fusion sandbox recreate --all
   ```

2. **After changing sandbox configuration** in `~/.fusion/fusion.json`

### Configuration

Sandbox settings live in `~/.fusion/fusion.json` under `agents.defaults.sandbox`.

---

## Quick Reference Card

### Most Used Commands

```bash
# Setup
fusion onboard
fusion doctor

# Gateway
fusion gateway start
fusion status
fusion health

# Channels
fusion channels list
fusion channels add --channel telegram --token <token>

# Messaging
fusion message send --channel telegram --target <id> --message "Hello"

# Agents
fusion agents list
fusion agent --message "Task description"

# Memory
fusion memory search "query"

# Models
fusion models list
fusion models set <model>

# System
fusion system event --text "Reminder" --mode now

# Update
fusion update
```

---

**Last Updated:** 2026-02-02  
**Documentation Version:** 1.0
