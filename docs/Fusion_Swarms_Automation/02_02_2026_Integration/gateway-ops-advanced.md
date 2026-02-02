# Fusion Swarms Of Agents - Gateway & Operations (Advanced)

**Date:** 02-02-2026  
**Version:** 1.0  
**Target Platform:** Arch Linux / Rust

---

## Table of Contents

1. [Group Messages](#1-group-messages)
2. [Typing Indicators](#2-typing-indicators)
3. [Command Queue](#3-command-queue)
4. [Retry Policy](#4-retry-policy)
5. [Model Providers](#5-model-providers)
6. [Models CLI](#6-models-cli)
7. [Model Failover](#7-model-failover)
8. [Usage Tracking](#8-usage-tracking)
9. [Timezones](#9-timezones)
10. [TypeBox (Gateway Protocol)](#10-typebox-gateway-protocol)
11. [Gateway Execution & Configuration](#11-gateway-execution--configuration)
12. [Profiles, Ports, and Dev Mode](#12-profiles-ports-and-dev-mode)
13. [Supervision & Service Management](#13-supervision--service-management)
14. [Bridge Protocol (Legacy)](#14-bridge-protocol-legacy)
15. [Gateway-Owned Pairing](#15-gateway-owned-pairing)
16. [Gateway Lock](#16-gateway-lock)
17. [Environment Variables](#17-environment-variables)
18. [Configuration System](#18-configuration-system)
19. [Channels](#19-channels)
20. [Agents & Sandbox](#20-agents--sandbox)
21. [Gateway Runtime](#21-gateway-runtime)

---

## 1. Group Messages

### Configuration & Identity

**Pattern Scope:**
- `agents.list[].groupChat.mentionPatterns` used by Telegram, Discord, Slack, and iMessage
- Global fallback: `messages.groupChat.mentionPatterns`

**Group Allowlist Logic:**
- `channels.whatsapp.groups` acts as allowlist
- If `groupPolicy` = `allowlist`, checks `channels.whatsapp.groupAllowFrom`
- Falls back to `channels.whatsapp.allowFrom` if group allowlist empty

**Regex Specifics:**
```json
["@?fusion", "\\+?15555550123"]
```
- Case-insensitive
- Covers display-name pings with/without `@`
- Phone number with/without `+`/spaces

### Behavior & Modes

**"Always" Mode Logic:**
- Agent wakes on every message
- Returns silent token `NO_REPLY` if cannot add value

**Session Keys:**
- Format: `agent:<agentId>:whatsapp:group:<jid>`
- Commands (e.g., `/verbose on`) scoped strictly to group session
- Do not affect personal DM session

**Context Injection:**
- Only "pending-only" messages (default 50) that didn't trigger run
- Prefixed with `[Chat messages since your last reply - for context]`
- Triggering message under `[Current message - respond to this]`

**Sender Identification:**
- Every group batch ends with `[from: Sender Name (+E164)]`

**System Prompt Blurb:**
```
You are replying inside the WhatsApp group "<subject>".
Group members: ...
Activation: trigger-only
Address the specific sender noted in the message context.
```

**Ephemeral Handling:**
- View-once/ephemeral messages unwrapped before extraction
- Pings inside still trigger agent

**Heartbeats:**
- Intentionally skipped for group threads

### Verification & Troubleshooting

**Session Storage:**
- Location: `~/.fusion/agents/<agentId>/sessions/sessions.json`
- Missing entry = group hasn't triggered run yet

**Gateway Logs:**
- Show `from: <groupJid>`

**Typing Default:**
- Groups without mentions: typing starts only when message text streams (`message` mode)

---

## 2. Typing Indicators

### Configuration & Modes

**Legacy Default Behavior:**
- If `agents.defaults.typingMode` unset:
  - DMs and mentioned groups: `immediate` start
  - Unmentioned groups: `start-on-stream`
  - Heartbeats: `disabled`

**Mode Order (Firing):**
```
never → message → thinking → instant
```

| Mode | Behavior |
|------|----------|
| `never` | Never show typing |
| `message` | Start on first non-silent text delta. Ignores `NO_REPLY` token |
| `thinking` | Requires `reasoningLevel: "stream"`. Only fires if reasoning deltas emitted |
| `instant` | Show immediately on run start |

**Heartbeats:**
- Never show typing indicators, regardless of mode

**Interval:**
- `typingIntervalSeconds`: Controls refresh cadence (default 6s)
- Not the initial start delay

---

## 3. Command Queue

### Architecture & Lanes

**Lane Awareness:**
- Queue is lane-aware
- Session keys map to lane `session:<key>`
- Guarantees only one active run per session

**Concurrency Caps:**

| Lane | Default Cap |
|------|-------------|
| Unconfigured | 1 |
| `main` | 4 |
| `subagent` | 8 |

**Queue Scope:**
- Applies to auto-reply runs across all inbound channels
- Pure TypeScript + promises (no external worker threads)

**Typing Behavior:**
- Typing indicators fire immediately on enqueue
- Not when run actually starts

### Modes & Logic

| Mode | Description |
|------|-------------|
| `steer` | Injects immediately. Falls back to `followup` if not streaming |
| `steer-backlog` | Combines steering with preserving message for follow-up |
| `collect` (default) | Coalesces queued messages into single follow-up turn |

**Overflow Policy:**
- `drop: summarize`: Dropped messages condensed into bullet list
- Injected as synthetic follow-up prompt

### Configuration

```json
{
  "messages": {
    "groupChat": {
      "queue": {
        "mode": "collect",
        "debounceMs": 1000,
        "cap": 20,
        "drop": "summarize"
      }
    }
  }
}
```

**Per-Session Override:**
```
/queue <mode>
```

---

## 4. Retry Policy

### Scope & Behavior

**Step Isolation:**
- Retries are per HTTP request (single step)
- Not per multi-step flow
- Completed steps in composite flow not retried

**Discord Specifics:**
- Retries only on HTTP 429 (rate limits)
- Uses `retry_after` header if available

**Telegram Specifics:**
- Retries on: 429, timeouts, connection resets/closures, temporary unavailability
- Markdown parse errors: Not retried, immediately fallback to plain text

**Jitter:**
- Default: 0.1 (10%) to prevent thundering herd

**Provider Defaults:**

| Provider | Min Delay |
|----------|-----------|
| Discord | 500ms |
| Telegram | 400ms |

---

## 5. Model Providers

### Built-in & Plugin Auth

**pi-ai Catalog:**
- "Built-in" providers require no `models.providers` config
- Only auth needed

**Google Antigravity & Gemini CLI:**
- Use bundled plugins (`google-antigravity-auth`, `google-gemini-cli-auth`)
- Disabled by default
- Store tokens in auth profiles on gateway host

**Z.AI (GLM):**
- Aliases `z.ai/*` and `z-ai/*` normalized to `zai/*`

**Cerebras:**
- GLM models: `zai-glm-4.7`
- OpenAI-compatible base URL: `https://api.cerebras.ai/v1`

**Qwen:**
- Device-code flow for free tier OAuth
- Via `qwen-portal-auth` plugin

### Custom Provider Defaults

If omitted, defaults to:

| Field | Default |
|-------|---------|
| `reasoning` | `false` |
| `input` | `["text"]` |
| `cost` | `{ input: 0, output: 0, cacheRead: 0, cacheWrite: 0 }` |
| `contextWindow` | `200000` |
| `maxTokens` | `8192` |

**Ollama:**
- Auto-detected at `http://127.0.0.1:11434/v1`
- No auth required

**Moonshot:**
- Configured as custom provider
- Uses OpenAI-compatible API

---

## 6. Models CLI

### Allowlist Behavior

**Strict Allowlist:**
- Setting `agents.defaults.models` creates allowlist
- User selects model not in list → "Model ... is not allowed"
- Stops processing before normal reply

**Model Ref Parsing:**
- Split on first `/`
- For OpenRouter-style IDs with internal slashes: `moonshotai/kimi-k2`
- Use provider prefix: `/model openrouter/moonshotai/kimi-k2`

### Scanning & Status

**OpenRouter Scan Ranking:**
1. Image support
2. Tool latency
3. Context size
4. Parameter count
5. Input

**Exit Codes:**

| Code | Meaning |
|------|---------|
| 0 | OK |
| 1 | Auth missing/expired |
| 2 | Auth expiring soon |

**Registry:**
- Custom providers: `~/.fusion/agents/<agentId>/models.json`
- Merged by default
- `models.mode: "replace"` to override

---

## 7. Model Failover

### Auth Storage & Profiles

**Location:**
- `~/.fusion/agents/<agentId>/agent/auth-profiles.json`
- Legacy: `~/.fusion/credentials/oauth.json` (imported on first use)

**Profile IDs:**
- OAuth: `provider:<email>` (e.g., `google-antigravity:user@gmail.com`)
- Or `provider:default` if no email

### Rotation Logic

**Hierarchy:**
1. Explicit config (`auth.order`)
2. Configured profiles (`auth.profiles`)
3. Stored profiles

**Round-Robin Sort:**
1. Primary: OAuth before API keys
2. Secondary: Oldest `usageStats.lastUsed` first
3. Tertiary: Cooldown/disabled profiles moved to end

**Session Stickiness:**
- Chosen auth profile "pinned" per session
- Persists until: session reset, compaction, or profile enters cooldown/disabled

**User vs. Auto Pinning:**
- User-pinned (`/model ...@<profileId>`): Locked. On failure → next model
- Auto-pinned: Preferred but can rotate on failure

### Failure States

**Cooldown:**
- Used for: auth/rate-limit/timeouts
- Exponential backoff: 1m → 5m → 25m → 1h (cap)

**Billing Disable:**
- Used for: "insufficient credits"
- Backoff: 5h → doubles → 24h cap
- Resets if profile succeeds for 24h

**Model Fallback:**
- Triggered: Only when all profiles for provider fail
- Not triggered: On arbitrary errors

---

## 8. Usage Tracking

### Data Sources & Scope

**Source of Truth:**
- Pulled directly from provider's usage endpoints
- No estimation for usage stats

**Cost Logic:**
- "Estimated cost" in `/status`: Only for API keys
- OAuth profiles typically hide costs
- `/usage cost`: Aggregates local cost summary from session logs

### Interface Specifics

| Command | Behavior |
|---------|----------|
| `/status` | Emoji-rich card with session tokens, estimated costs (API key only) |
| `/usage off\|tokens\|full` | Per-response usage footer. OAuth = tokens only, no cost |
| `/usage cost` | Cost summary from local logs |
| `fusion status --usage` | Full per-provider breakdown |
| `fusion channels list` | Usage snapshots. Use `--no-usage` to skip |

**macOS Integration:**
- "Usage" section in menu bar Context (if data available)

### Provider Credentials

**MiniMax:**
- Uses coding plan key: `MINIMAX_CODE_PLAN_KEY` or `MINIMAX_API_KEY`
- 5-hour coding plan window

**OpenAI Codex:**
- OAuth tokens in auth profiles
- Uses `accountId` field when present

**Visibility:**
- If no matching credentials: Usage data hidden (not error)

---

## 9. Timezones

### Message Envelopes

**Default Precision:**
- Host-local time, minutes precision (seconds omitted)

**Configuration:**

| Setting | Options |
|---------|---------|
| `envelopeTimezone` | `"utc"`, `"local"`, `"user"`, or IANA (e.g., `"Europe/Vienna"`) |
| `"user"` fallback | `agents.defaults.userTimezone` → host timezone |
| `envelopeTimestamp` | `"off"` = strips absolute date/time |
| `envelopeElapsed` | `"off"` = removes `+2m` style suffixes |

**Format Examples:**
```
Local:  [Signal Alice +1555 2026-01-18 00:19 PST]
Fixed:  [Signal Alice +1555 2026-01-18 06:19 GMT+1]
Elapsed: [Signal Alice +1555 +2m 2026-01-18T05:19Z]
```

### Tool Payloads

**Dual Timestamps:**
- Raw provider timestamps
- Normalized: `timestampMs` (UTC epoch ms), `timestampUtc` (ISO 8601)

### System Prompt & User Timezone

**Runtime Resolution:**
- If `agents.defaults.userTimezone` not set, resolves host timezone at runtime
- Does not write back to config file

**Prompt Content:**
- "Current Date & Time" section
- Format: `agents.defaults.timeFormat` (`auto`, `12-hour`, `24-hour`)

---

## 10. TypeBox (Gateway Protocol)

### Schema Architecture & Pipeline

**Single Source of Truth:**
- TypeBox schemas in `src/gateway/protocol/schema.ts`

**Generated Outputs:**
1. Runtime validators (AJV)
2. JSON Schema export (`dist/protocol.schema.json`)
3. Swift codegen for macOS app

**Pipeline Commands:**
```bash
pnpm protocol:gen        # Write JSON Schema (draft-07)
pnpm protocol:gen:swift  # Generate Swift models
pnpm protocol:check      # Run generators, verify committed
```

### Frame Structure & Validation

**Frame Types:**

| Type | Structure |
|------|-----------|
| Request | `{ type: "req", id, method, params }` |
| Response | `{ type: "res", id, ok, payload \| error }` |
| Event | `{ type: "event", event, payload, seq?, stateVersion? }` |

**Handshake:**
- First frame must be `connect` request
- Server validates `params` against `ConnectParams`

**Runtime Validation:**
- Server: Inbound frames via AJV
- JS client: Event/response frames via AJV

**Method Advertisement:**
- Gateway advertises supported methods/events in `hello-ok` response

### Versioning & Compatibility

**Protocol Negotiation:**
- Clients send `minProtocol` and `maxProtocol`
- Server rejects if ranges don't overlap with `PROTOCOL_VERSION`

**Forward Compatibility:**
- Swift codegen keeps unknown frame types as raw payloads
- Ensures older clients don't break on unknown fields

### Schema Patterns

- `additionalProperties: false` for strict structure
- `NonEmptyString` standard for IDs, method names, event names
- Idempotency: Side-effecting methods require `idempotencyKey`

### Implementation Workflow (Adding Method)

1. **Schema:** Define `Params` and `Result` in `schema.ts`
2. **Types:** Export static TypeScript types
3. **Validator:** Compile AJV validator in `index.ts`
4. **Handler:** Implement logic in `server-methods/`
5. **Registration:** Merge handlers, add to `METHODS`
6. **Regeneration:** Run `pnpm protocol:check`

---

## 11. Gateway Execution & Configuration

### Startup & Lifecycle

**Port Precedence:**
```
CLI flag --port > Env var FUSION_GATEWAY_PORT > Config gateway.port > Default 18789
```

**Force Stop Logic:**
- `--force` uses `lsof` to find processes on target port
- Sends SIGTERM, logs kill, then starts
- Fails if `lsof` not found

**Exit Codes:**
- Exit code 143 (SIGTERM) = normal shutdown under supervisors

**In-Process Restart:**
- `SIGUSR1` triggers restart
- Only when authorized (config apply/update or `commands.restart` enabled)

**Single-Port Multiplexing:**
- One port for: WebSocket control plane, HTTP, API endpoints (`/v1/chat/completions`)

### Hot Reload & Monitoring

**Reload Modes:**

| Mode | Behavior |
|------|----------|
| `hybrid` (default) | Hot-applies safe changes, restarts on critical |
| `off` | Disable watching |

**Watch Target:**
- `~/.fusion/fusion.json` (or `FUSION_CONFIG_PATH`)

**Logs:**
- `--verbose` mirrors debug log to stdio
- `logs` command tails via RPC (not filesystem)

**Validation:**
- Every inbound frame validated server-side via AJV

---

## 12. Profiles, Ports, and Dev Mode

### Port Math & Allocation

**Dev Profile Defaults:**

| Service | Port Calculation |
|---------|-----------------|
| Gateway WS/HTTP | Base (default 19001) |
| Browser Control | Base + 2 (default 19003) |
| Canvas Host | Base + 4 (default 19005) |

**CDP Ports:**
- Auto-allocate from range: `browser.controlPort + 9` to `+ 108`
- Persisted per profile

**Canvas Default:**
- Standard: port 18793
- Serves: `~/.fusion/workspace/canvas`

### Multi-Gateway & Rescue-Bot

**Isolation Requirements:**
Running multiple gateways requires unique:
- `gateway.port`
- `FUSION_CONFIG_PATH`
- `FUSION_STATE_DIR`
- `agents.defaults.workspace`

**Service Naming:**
- Profile-aware names
- macOS: `bot.molt.<profile>`
- Linux: `fusion-gateway-<profile>.service`

**Rescue-Bot Pattern:**
- Second Gateway with isolated profile
- Unique state directory, workspace
- Base port spacing

**Metadata:**
Service installs embed:
- `FUSION_SERVICE_MARKER`
- `FUSION_SERVICE_KIND`
- `FUSION_SERVICE_VERSION`

---

## 13. Supervision & Service Management

### macOS (launchd)

**Service Location:**
- `~/Library/LaunchAgents/bot.molt.gateway.plist`
- Legacy `com.openclaw.*` labels cleaned up but unload cleanly

**Management:**
- `fusion gateway install` writes agent
- `fusion doctor` audits and updates to current defaults

**Behavior:**
- LaunchAgents require logged-in session
- Headless setups: Custom LaunchDaemon required (not shipped)

**Relay:**
- Bundled Mac app can bundle Node-based gateway relay

### Linux (systemd)

**User vs. System:**

| Type | Location | Notes |
|------|----------|-------|
| User (default) | `~/.config/systemd/user/...` | Requires `sudo loginctl enable-linger <user>` to survive logout |
| System | `/etc/systemd/system/...` | Preferred for multi-user/always-on servers |

**WSL2:**
- Follow Linux systemd instructions

### Operational CLI Commands

**Status Nuances:**

| Flag | Behavior |
|------|----------|
| `--deep` | Adds system-level scans (LaunchDaemons/system units) |
| `--no-probe` | Skips RPC reachability probe |
| `--json` | Stable output for scripts |

**Reports:**
- "Supervisor Runtime" separately from "RPC Reachability"
- "Last Gateway Error" if service running but port closed

**Install:**
- `fusion gateway install` = no-op if already installed
- `--force` to reinstall after profile/env/path changes

---

## 14. Bridge Protocol (Legacy)

**Status:**
- **Deprecated** - No longer shipped
- Config keys `bridge.*` removed from schema

**Purpose:**
- Exposed small allowlist of RPC methods (not full Gateway API)

**Discovery:**
- Bonjour for LAN
- Tailnet via MagicDNS
- Wide-area DNS-SD for cross-network

**Transport:**
- TCP using JSONL (one JSON object per line)
- Optional TLS via `bridge.tls.enabled`
- TXT records: `bridgeTls=1`, `bridgeTlsSha256` fingerprint

**Frame Directions:**

| Direction | Types |
|-----------|-------|
| Client → Gateway | `req/res` (RPC), `event` (node signals) |
| Gateway → Client | `invoke/invoke-res` (node commands), `event` (updates) |

**Handshake:**
```
Client hello → NOT_PAIRED/UNAUTHORIZED (if unpaired)
→ pair-request → wait for approval
→ pair-ok + hello-ok
```

**Exec Lifecycle Events:**
- `sessionKey` (required): Determines receiving agent session
- `runId`: Groups execution events
- Fields: `exitCode`, `timedOut`, `success`, `output`, `reason`

---

## 15. Gateway-Owned Pairing

### Distinction & Flow

**Source of Truth:**
- Gateway = authoritative for node admission
- UIs are frontends for approval

**WS vs. API:**
- **WS Handshake:** Nodes use "device pairing" (`role: node` with `device.id`, `publicKey`, `signature`)
- **`node.pair.*` API:** Separate pairing store for UI approval/token generation

**Lifecycle:**
1. Node connects, calls `node.pair.request`
2. Gateway stores request, emits `node.pair.requested`
3. Operator approves via CLI/UI
4. Gateway issues fresh token (rotated on re-pair)
5. Node reconnects using token

**Expiration:**
- Pending requests auto-expire after 5 minutes

### Auto-Approval Logic (macOS App)

**Conditions:**
- Request marked with `silent: true`
- App verifies SSH connection to Gateway host (same user)

**Fallback:**
- Silent fails → Standard "Approve/Reject" prompt

### API Surface Details

**Idempotency:**
- `node.pair.request` idempotent per node
- Repeated calls return same pending request ID

**Token Security:**
- No token returned from `node.pair.request`
- Only issued upon `node.pair.approve`

**Silent Mode:**
- Requests may include `silent: true` hint

### Storage & Security

**Location:**
- `~/.fusion/nodes/` (or `FUSION_STATE_DIR/nodes/`)

**Files:**
- `paired.json`: Auth tokens (sensitive)
- `pending.json`: Pending requests

**Rotation:**
- Rotating token requires re-approval (or delete node entry)

---

## 16. Gateway Lock

### Mechanism & Reliability

**Implementation:**
- Exclusive TCP listener on WebSocket port (default `ws://127.0.0.1:18789`)
- Bound immediately on startup

**Crash Safety:**
- OS TCP stack releases lock on any process exit
- Including crashes and SIGKILL
- No separate lock file needed

**Shutdown:**
- Graceful: Explicitly closes WebSocket + HTTP servers

### Error Handling

**EADDRINUSE:**
- Throws specific `GatewayLockError`
- Message: "another gateway instance is already listening on ws://127.0.0.1:<port>"

**Other Failures:**
- Permission issues: `GatewayLockError` with details

### macOS Specifics

**Dual Protection:**
1. macOS app PID guard (before spawning gateway)
2. Runtime lock (WebSocket listener)

---

## 17. Environment Variables

### Precedence & Loading

**Order (no source overrides existing):**
1. Process Environment (parent shell/daemon)
2. `.env` in Current Working Directory (CWD)
3. Global `.env` at `~/.fusion/.env` (or `$FUSION_STATE_DIR/.env`)
4. Config `env` block (if key missing)
5. Optional Login Shell Import (missing expected keys only)

### Configuration Mechanisms

**Inline Env Vars:**
```json
{
  "env": {
    "KEY": "value"
  },
  "env": {
    "vars": {
      "KEY": "value"
    }
  }
}
```
- Both non-overriding

**Shell Import (`env.shellEnv`):**
- Runs user's login shell to import environment
- Only imports missing expected keys
- Never overwrites existing
- Config: `env.shellEnv.enabled` or `FUSION_LOAD_SHELL_ENV=1`
- Timeout: Default 15s (`FUSION_SHELL_ENV_TIMEOUT_MS`)

**Substitution:**
- Syntax: `${VAR_NAME}`
- Valid names: `[A-Z_][A-Z0-9_]*`
- Missing vars: Error at load time

---

## 18. Configuration System

### File Format & Validation

**Format:**
- JSON5 from `~/.fusion/fusion.json`
- Comments and trailing commas allowed

**Validation:**
- Strict JSON Schema validation
- Gateway refuses to boot on unknown keys, malformed types, invalid values

**Failure Behavior:**
- Only diagnostic commands allowed: `doctor`, `logs`, `health`
- `fusion doctor --fix` applies migrations/repairs

### RPC Configuration Updates

**`config.apply`:**
- Replaces entire configuration
- Requires `baseHash` (from `config.get`) to prevent race conditions
- Writes restart sentinel, triggers Gateway restart

**`config.patch`:**
- Merges partial update (JSON Merge Patch)
- Objects: Merged recursively
- Arrays: Replaced (not merged)
- `null`: Deletes key
- Triggers restart via sentinel

### Config Includes ($include)

**Purpose:**
- Split config into multiple files

**Merge Behavior:**

| Include Type | Behavior |
|--------------|----------|
| Single file | Replaces object containing `$include` |
| Array of files | Deep-merges in order (later overrides earlier) |

**Sibling Keys:**
- Merged after includes
- Override included values
- Not supported if included content is primitive/array

**Nesting:**
- Supports nested includes up to 10 levels deep

**Path Resolution:**
- Relative: Resolved relative to including file
- Absolute: Used as-is
- `../` references work

---

## 19. Channels

### WhatsApp (Baileys Web)

**DM Policy (`dmPolicy`):**

| Mode | Behavior |
|------|----------|
| `pairing` (default) | Unknown senders get pairing code (1hr expiry) |
| `allowlist` | Only `allowFrom` numbers allowed |
| `open` | Allow all (requires `allowFrom` includes `*`) |
| `disabled` | Ignore all DMs |

**Multi-Account:**
- Multiple accounts under `channels.whatsapp.accounts`
- Legacy auth migrated to `default`

**Self-Chat Mode:**
- Include own number in `allowFrom`
- Ignores native @-mentions in groups

### Telegram

**Startup:**
- Only starts if `channels.telegram` config exists

**Custom Commands:**
- `channels.telegram.customCommands` adds menu entries
- Conflicts with native commands ignored

**Draft Streaming:**
- Uses `sendMessageDraft` (bubble)
- Requires private chat topics
- `/reasoning` streams into draft first

**Reply Mode:**
- `replyToMode`: `off`, `first`, or `all`

### Discord

**Authentication:**
- Token from config or `DISCORD_BOT_TOKEN` env

**Targeting:**
- Use `user:<id>` or `channel:<id>`
- Bare numeric IDs rejected

**Structure:**
- `guilds` config: Guild ID (preferred) or slug
- Channel keys: Slugged names (no #)

**Chunking:**
- `textChunkLimit` (default 2000)
- `chunkMode`: `length` or `newline`

**Clipping:**
- `maxLinesPerMessage` (default 17)
- Splits tall messages to avoid UI clipping

### Slack (Socket Mode)

**Requirements:**
- Both `botToken` and `appToken`

**Thread Isolation:**
- `thread.historyScope`: `thread` (per-thread) or `channel` (channel-wide)

**Auth:**
- Config writes blocked via `channels.slack.configWrites: false`

### Google Chat (Chat API)

**Auth:**
- App-level service account (`serviceAccountFile`)

**Audience:**
- `audienceType`: `app-url` or `project-number`
- Must match webhook auth config

### iMessage

**Transport:**
- Spawns `imsg` CLI via JSON-RPC over stdio

**Remote Wrapper:**
- `cliPath` can point to SSH wrapper: `ssh gateway-host imsg ...`

**Attachments:**
- `remoteHost` enables SCP fetching when using SSH wrapper

---

## 20. Agents & Sandbox

### Multi-Agent Routing

**Agents List:**
- `agents.list[]` defines isolated agents
- Distinct workspaces, models, identities

**Bindings:**
- Route inbound messages to specific `agentId`

**Match Priority:**
1. `match.peer` (specific DM or group ID)
2. `match.guildId` / `match.teamId`
3. `match.accountId` (exact)
4. `match.accountId: "*"`
5. Default agent

### Sandbox (Docker)

**Modes:**

| Mode | Description |
|------|-------------|
| `off` | No sandboxing |
| `non-main` | Sandbox everything except main session |
| `all` | Sandbox everything |

**Scope:**

| Scope | Description |
|-------|-------------|
| `session` | One container per session |
| `agent` | One container per agent (shared workspace) |
| `shared` | One container for all (no isolation) |

**Workspace Access:**

| Access | Description |
|--------|-------------|
| `none` | Use sandbox workspace only |
| `ro` | Mount agent workspace read-only at `/agent` |
| `rw` | Mount agent workspace read-write at `/workspace` |

**Browser:**
- Integrated sandboxed Chromium (`fusion-sandbox-browser`)

### Context Pruning

**Purpose:**
- Reduce token usage for chatty agents

**Modes:**

| Mode | Behavior |
|------|----------|
| `adaptive` | Soft-trims when `softTrimRatio` crossed, hard-clears when `hardClearRatio` crossed |
| `aggressive` | Always replaces eligible results with placeholder |

**Protection:**
- Never prunes user/assistant messages or images
- Protects last `keepLastAssistants` messages

### Compaction & Streaming

**Compaction:**
- `reserveTokensFloor`: Minimum reserve (default 20000)
- `memoryFlush`: Silent turn to save memories before compaction

**Block Streaming:**
- `blockStreamingChunk`: Soft limits 800-1200 chars
- `humanDelay`: Random pauses between blocks

**Typing Indicators:**
- `typingMode`: `never`, `instant`, `thinking`, `message`

---

## 21. Gateway Runtime

### Server Mode & Auth

**Mode:**
- `gateway.mode` must be `local` or `remote` to start

**Port:**
- Single multiplexed port for WS + HTTP (default 18789)

**Auth:**

| Method | Description |
|--------|-------------|
| `token` | Shared secret |
| `password` | Alternative to token (env preferred) |
| `allowTailscale` | Allows Tailscale Serve identity headers |

### Hot Reload

**Modes:**

| Mode | Description |
|------|-------------|
| `hybrid` | Hot-applies safe changes, restarts on critical |
| `hot` | Only hot-safe changes |
| `restart` | Restart on any change |

**Hot-Applied (No Restart):**
- Hooks, browser, cron, heartbeat
- Web/Telegram/Discord channels
- Models, agents

**Requires Restart:**
- Gateway port/bind/auth
- Bridge, canvasHost
- Plugins

### CanvasHost

**Purpose:**
- Serves HTML/CSS/JS to nodes over HTTP for live Canvas

**Live Reload:**
- Injects WebSocket client into served HTML
- Broadcasts reloads

**Default:**
- `~/.fusion/workspace/canvas` on port 18793

### Discovery

**mDNS:**
- Broadcasts `_fusion-gw._tcp`

**Modes:**

| Mode | Description |
|------|-------------|
| `minimal` | Omits `cliPath`/`sshPort` from TXT records |
| `full` | Includes all details |

**Wide-Area:**
- Unicast DNS-SD zone for cross-network discovery
- Requires DNS server setup

---

**Last Updated:** 2026-02-02  
**Documentation Version:** 1.0
