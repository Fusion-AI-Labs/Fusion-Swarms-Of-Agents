# Fusion Swarms Of Agents - Core Concepts

**Date:** 02-02-2026  
**Version:** 1.0  
**Target Platform:** Arch Linux / Rust

---

## Table of Contents

1. [Gateway Architecture](#1-gateway-architecture)
2. [Agent Runtime](#2-agent-runtime)
3. [Agent Loop](#3-agent-loop)
4. [System Prompt](#4-system-prompt)
5. [Context](#5-context)
6. [Token Use and Costs](#6-token-use-and-costs)
7. [OAuth](#7-oauth)
8. [Agent Workspace](#8-agent-workspace)
9. [Memory](#9-memory)
10. [Multi-Agent Routing](#10-multi-agent-routing)
11. [Session Management](#11-session-management)
12. [Session Pruning](#12-session-pruning)
13. [Session Tools](#13-session-tools)
14. [Presence](#14-presence)
15. [Channel Routing](#15-channel-routing)
16. [Messages](#16-messages)

---

## 1. Gateway Architecture

### Overview

A single long-lived Gateway owns all messaging surfaces (WhatsApp, Telegram, Slack, Discord, Signal, iMessage, WebChat). Control-plane clients (macOS app, CLI, web UI, automations) connect to the Gateway over WebSocket on the configured bind host (default `127.0.0.1:18789`).

Nodes (macOS/iOS/Android/headless) also connect over WebSocket, but declare `role: node` with explicit caps/commands. One Gateway per host; it is the only place that opens a WhatsApp session. A canvas host (default `18793`) serves agent-editable HTML and A2UI.

### Components and Flows

#### Gateway (Daemon)

- Maintains provider connections
- Exposes a typed WS API (requests, responses, server-push events)
- Validates inbound frames against JSON Schema
- Emits events like `agent`, `chat`, `presence`, `health`, `heartbeat`, `cron`

#### Clients (mac app / CLI / web admin)

- One WS connection per client
- Send requests (`health`, `status`, `send`, `agent`, `system-presence`)
- Subscribe to events (`tick`, `agent`, `presence`, `shutdown`)

#### Nodes (macOS / iOS / Android / headless)

- Connect to the same WS server with `role: node`
- Provide a device identity in connect; pairing is device-based and approval lives in the device pairing store
- Expose commands like `canvas.*`, `camera.*`, `screen.record`, `location.get`

### Connection Lifecycle (Single Client)

```
Client                        Gateway
  |                                |
  |---- req:connect ------------->|
  |<------ res (ok) --------------| (or res error + close)
  | (payload=hello-ok carries snapshot: presence + health)
  |                                |
  |<------ event:presence ---------|
  |<------ event:tick -------------|
  |                                |
  |------- req:agent ------------->|
  |<------ res:agent --------------| (ack: {runId,status:"accepted"})
  |<------ event:agent ------------| (streaming)
  |<------ res:agent --------------| (final: {runId,status,summary})
```

### Wire Protocol (Summary)

- **Transport:** WebSocket, text frames with JSON payloads
- **First frame must be:** `connect`
- **After handshake:**
  - Requests: `{type:"req", id, method, params}` → `{type:"res", id, ok, payload|error}`
  - Events: `{type:"event", event, payload, seq?, stateVersion?}`
- **Authentication:** If `FUSION_GATEWAY_TOKEN` (or `--token`) is set, `connect.params.auth.token` must match or the socket closes
- **Idempotency keys:** Required for side-effecting methods (`send`, `agent`) to safely retry
- **Nodes:** Must include `role: "node"` plus caps/commands/permissions in connect

### Default Ports

| Service | Default Port |
|---------|--------------|
| Gateway (WebSocket) | `127.0.0.1:18789` |
| Canvas Host | `18793` |
| Web UI | `9009` |

### Connection Invariants

- **Hard Close:** Any non-JSON or non-connect first frame results in a hard close
- **No Replay:** Events are not replayed. Clients must refresh state if there are gaps
- **Remote IPs:** When connecting over SSH/local port forward, the Gateway may see IP as `127.0.0.1`. Loopback remote addresses are ignored in presence updates

### Pairing + Local Trust

All WS clients (operators + nodes) include a device identity on connect:

- New device IDs require pairing approval
- Local connects (loopback or gateway host's own tailnet address) can be auto-approved
- Non-local connects must sign the `connect.challenge` nonce and require explicit approval
- Gateway auth (`gateway.auth.*`) still applies to all connections

### Remote Access

**Preferred:** Tailscale or VPN

**Alternative:** SSH tunnel
```bash
ssh -N -L 18789:127.0.0.1:18789 user@host
```

TLS + optional pinning can be enabled for WS in remote setups.

### Operations Snapshot

```bash
# Start Gateway
fusion gateway

# Health check
fusion gateway health --url ws://127.0.0.1:18789

# Supervision (systemd)
fusion gateway start
```

---

## 2. Agent Runtime

Fusion Swarms runs a single embedded agent runtime derived from pi-mono.

### Workspace (Required)

Fusion Swarms uses a single agent workspace directory (`agents.defaults.workspace`) as the agent's only working directory (cwd) for tools and context.

**Recommended:** Use `fusion setup` to create `~/.fusion/fusion.json` if missing and initialize the workspace files.

### Bootstrap Files (Injected)

Inside `agents.defaults.workspace`, Fusion Swarms expects these user-editable files:

| File | Purpose |
|------|---------|
| `AGENTS.md` | Operating instructions + "memory" |
| `SOUL.md` | Persona, boundaries, tone |
| `TOOLS.md` | User-maintained tool notes |
| `BOOTSTRAP.md` | One-time first-run ritual (deleted after completion) |
| `IDENTITY.md` | Agent name/vibe/emoji |
| `USER.md` | User profile + preferred address |

On the first turn of a new session, Fusion Swarms injects the contents of these files directly into the agent context:

- Blank files are skipped
- Large files are trimmed and truncated
- Missing files inject a marker

**Bootstrap Behavior:**
- `BOOTSTRAP.md` is only created for a brand new workspace where no other bootstrap files exist
- If `skipBootstrap: true` is set, no bootstrap files are injected

### Built-in Tools

Core tools (`read`/`exec`/`edit`/`write` and related system tools) are always available, subject to tool policy. `apply_patch` is optional and gated by `tools.exec.applyPatch`. `TOOLS.md` does not control which tools exist.

### Skills

Fusion Swarms loads skills from three locations (workspace wins on name conflict):

1. **Bundled** (shipped with the install)
2. **Managed/local:** `~/.fusion/skills`
3. **Workspace:** `<workspace>/skills`

### pi-mono Integration

Fusion Swarms reuses pieces of the pi-mono codebase, but session management, discovery, and tool wiring are Fusion-owned.

**Note:** Legacy Pi/Tau session folders are not read.

### Sandbox Overrides

Non-main sessions can override the workspace using `agents.defaults.sandbox.workspaceRoot`.

### Tool Output

Verbose tool summaries are emitted at the start of a tool execution.

### Soft Block Chunking

When soft block chunking is active:
- Prefers paragraph breaks first
- Then newlines
- Splits on sentences last

---

## 3. Agent Loop

An agentic loop is the full "real" run of an agent: intake → context assembly → model inference → tool execution → streaming replies → persistence.

### Entry Points

- **Gateway RPC:** `agent` and `agent.wait`
- **CLI:** `agent` command

### How It Works (High-Level)

1. `agent` RPC validates params, resolves session, persists metadata
2. `agentCommand` runs the agent: resolves model, loads skills, calls `runEmbeddedPiAgent`
3. `runEmbeddedPiAgent` serializes runs via queues, resolves model/auth, builds the pi session, subscribes to events
4. Events are streamed: tool events, assistant deltas, lifecycle events
5. `agent.wait` waits for lifecycle end/error

### Queueing + Concurrency

Runs are serialized per session key and optionally through a global lane.

### Prompt Assembly + System Prompt

System prompt is built from Fusion Swarms' base prompt, skills prompt, bootstrap context, and per-run overrides.

### Hook Points

- **Internal hooks:** `agent:bootstrap`, command hooks (`/new`, `/reset`, etc.)
- **Plugin hooks:** `before_agent_start`, `agent_end`, `before_tool_call`, `message_received`, `message_sending`, `message_sent`, `gateway_start`, `gateway_stop`

### Streaming + Partial Replies

Assistant deltas are streamed. Block streaming can emit partial replies on `text_end` or `message_end`.

### Compaction + Retries

Auto-compaction can trigger a retry. On retry, in-memory buffers are reset to prevent duplicate output.

### Cancellation

The runtime supports an `AbortSignal` to cancel runs.

### Reply Shaping & Suppression

- `NO_REPLY` is treated as a silent token and filtered
- **Fallback logic:** If no renderable payloads remain and a tool errored, a fallback tool error reply is emitted
- Messaging tool duplicates are removed from the final payload

### Timeouts

| Parameter | Default |
|-----------|---------|
| `agent.wait` | 30s |
| Runtime timeout | 600s |

---

## 4. System Prompt

Fusion Swarms builds a custom system prompt for every agent run.

### Structure

1. **Tooling:** Current tool list + short descriptions
2. **Safety:** Guardrail reminder (advisory only)
3. **Skills** (when available)
4. **Self-Update:** How to run `config.apply` and `update.run`
5. **Workspace:** Working directory
6. **Documentation:** Local path to Fusion docs
7. **Workspace Files (injected):** Indicates bootstrap files are included below
8. **Sandbox** (when enabled)
9. **Current Date & Time**
10. **Reply Tags**
11. **Heartbeats**
12. **Runtime:** Host, OS, node, model, thinking level

### Prompt Modes

| Mode | Description |
|------|-------------|
| `full` (default) | Includes all sections |
| `minimal` | Used for sub-agents; omits Skills, Memory Recall, etc. |
| `none` | Returns only the base identity line |

**Labeling:** When `promptMode=minimal`, extra injected prompts are labeled "Subagent Context" instead of "Group Chat Context".

### Workspace Bootstrap Injection

Bootstrap files are trimmed and appended under Project Context.

### Reasoning Section

Includes the current visibility level and a hint about the `/reasoning` toggle.

### Advisory Guardrails

Safety guardrails in the system prompt are advisory only — they guide behavior but do not enforce policy (which is handled by tool policy, sandboxing, etc.).

---

## 5. Context

"Context" is everything Fusion Swarms sends to the model for a run.

### Quick Start (Inspect Context)

| Command | Purpose |
|---------|---------|
| `/status` | Quick "how full is my window?" view |
| `/context list` | What's injected + rough sizes |
| `/context detail` | Deeper breakdown |
| `/usage tokens` | Append usage footer |
| `/compact` | Summarize older history |

### What Counts Toward Context Window

- System prompt
- Conversation history
- Tool calls + tool results
- Attachments/transcripts
- Compaction summaries

### Commands, Directives, and Shortcuts

| Type | Description | Examples |
|------|-------------|----------|
| **Standalone commands** | Only `/...` | `/new`, `/reset`, `/status` |
| **Directives** | Stripped before model sees them | `,,`, `/verbose`, `/reasoning`, `/elevated`, `/model`, `/queue` |
| **Inline shortcuts** | Allowlisted senders only | Custom shortcuts |

### Reporting Distinction

- **System prompt (run):** Captured from last run
- **System prompt (estimate):** Computed on the fly for CLI backends

### Provider Wrappers

Hidden headers or wrappers added by the provider count toward the context limit even if not visible in the text.

---

## 6. Token Use and Costs

Fusion Swarms tracks tokens, not characters.

### How to See Current Token Usage

| Command | Output |
|---------|--------|
| `/status` | Status card with session model, context usage, estimated cost |
| `/usage off\|tokens\|full` | Appends per-response usage footer |

### Cost Estimation

Costs are estimated from model pricing config (`models.providers.<provider>.models[].cost`).

### Cost Visibility

| Auth Type | Visibility |
|-----------|------------|
| **OAuth** | Costs hidden; only tokens shown |
| **API Key** | Costs estimated based on pricing config |

### Cache Costs

- **OpenAI Batch API:** Often faster/cheaper for large indexing due to discounted pricing
- **Anthropic prompt caching:** Has specific multipliers for cache reads vs. cache writes

### Tips for Reducing Pressure

- Use `/compact` regularly
- Trim large tool outputs
- Keep skill descriptions short
- Prefer smaller models for exploratory work

### Configuration Example (1h Cache Warm)

```json
{
  "agents": {
    "defaults": {
      "heartbeat": {
        "enabled": true,
        "intervalMinutes": 60
      }
    }
  }
}
```

---

## 7. OAuth

Fusion Swarms supports "subscription auth" via OAuth.

### Storage (Where Tokens Live)

| Location | Purpose |
|----------|---------|
| `~/.fusion/agents/<agentId>/agent/auth-profiles.json` | Auth profiles |
| `~/.fusion/agents/<agentId>/agent/auth.json` | Runtime cache |
| `~/.fusion/credentials/oauth.json` | Legacy import |

All respect `$FUSION_STATE_DIR`.

### Anthropic Setup-Token

```bash
# Run setup, then paste token
fusion models auth setup-token --provider anthropic
```

### Multiple Accounts (Profiles)

**Preferred:** Separate agents
```bash
fusion agents add work
```

**Advanced:** Multiple profiles in one agent (`auth-profiles.json`)

### The Token Sink

Exists to prevent invalidating refresh tokens when logging in via other clients.

### Provider Plugins

Support for provider plugins that ship their own OAuth or API-key flows.

### Refresh Safety

The refresh flow runs under a file lock to prevent race conditions.

### OpenAI Specifics

- The `accountId` is extracted from the access token and stored in the profile
- If the callback can't bind (e.g., headless), user must paste the redirect URL/code manually

---

## 8. Agent Workspace

The workspace is the agent's home.

### Default Location

- **Default:** `~/.fusion/workspace`
- **Override:** In `~/.fusion/fusion.json`

### Workspace File Map

| File | Purpose |
|------|---------|
| `AGENTS.md` | Operating instructions |
| `SOUL.md` | Persona, tone, boundaries |
| `USER.md` | Who the user is |
| `IDENTITY.md` | Agent's name, vibe, emoji |
| `TOOLS.md` | Notes about local tools |
| `HEARTBEAT.md` | Optional checklist for heartbeat runs |
| `BOOT.md` | Optional startup checklist |
| `BOOTSTRAP.md` | One-time first-run ritual |
| `memory/YYYY-MM-DD.md` | Daily memory log |
| `MEMORY.md` | Curated long-term memory |
| `skills/` | Workspace-specific skills |
| `canvas/` | Canvas UI files |

### What is NOT in the Workspace

These are stored under `~/.fusion/` instead:

- Config (`fusion.json`)
- Credentials
- Sessions
- Managed skills

### Git Backup (Recommended, Private)

Treat the workspace as private memory. Initialize a git repo and push to a private remote.

**Suggested `.gitignore`:**
```
.DS_Store
.env
**/*.key
**/*.pem
**/secrets*
```

### Cleanup

`fusion doctor` warns if it detects extra workspace directories. Recommendation: archive unused ones.

### Sandbox Note

The workspace is the default cwd, but it is not a hard sandbox. Absolute paths can reach elsewhere unless sandboxing is enabled.

### Migration

To move workspace to a new machine:
1. Clone repo
2. Set config path
3. Seed files

---

## 9. Memory

Fusion Swarms memory is plain Markdown in the agent workspace.

### Memory Files (Markdown)

| File | Purpose |
|------|---------|
| `memory/YYYY-MM-DD.md` | Daily log |
| `MEMORY.md` | Curated long-term memory |

### Automatic Memory Flush

When a session is close to auto-compaction, Fusion Swarms triggers a silent turn to write durable memory.

### Vector Memory Search

Fusion Swarms can build a vector index over `MEMORY.md` and `memory/*.md`. Uses remote embeddings by default (OpenAI/Gemini) or local (node-llama-cpp).

### How the Memory Tools Work

| Tool | Function |
|------|----------|
| `memory_search` | Semantically searches Markdown chunks |
| `memory_get` | Reads a specific memory file |

### Hybrid Search (BM25 + Vector)

- **Vector search:** Weak at exact tokens (IDs, code symbols)
- **BM25:** Handles exact tokens well
- **Weighted scoring:** Merges results using `vectorWeight` and `textWeight` (normalized to 1.0)

### Embedding Cache

Configuration for caching chunk embeddings in SQLite to avoid re-embedding unchanged text.

### Session Memory Search

Experimental feature to index session transcripts for search, gated behind a flag.

### SQLite Vector Acceleration

Uses `sqlite-vec` for in-database distance queries.

### Local Embedding Auto-download

- **Default model:** `hf:ggml-org/embeddinggemma-300M-GGUF/embeddinggemma-300M-Q8_0.gguf`
- **Auto-download:** To cache
- **Build requirements:** Native builds (may require approval)

### Batch Indexing

OpenAI and Gemini embeddings use asynchronous batch jobs for faster/cheaper large backfills.

### Additional Memory Paths

Index Markdown files outside the default workspace using `extraPaths`.

### Custom OpenAI-compatible Endpoint

Configuration example for OpenRouter, vLLM, or proxies:
```json
{
  "memory": {
    "embedding": {
      "provider": "openai-compatible",
      "endpoint": "https://api.openrouter.ai/v1",
      "model": "text-embedding-3-small"
    }
  }
}
```

### Gemini Embeddings

Native setup details and API endpoint configuration available in provider docs.

### Vector Index Behavior

- Re-indexing triggers automatically if embedding provider/model, endpoint, or chunking parameters change
- File change watcher has a 1.5s debounce
- Vector-only search is fallback if BM25 unavailable

---

## 10. Multi-Agent Routing

Goal: multiple isolated agents (separate workspace + state) in one Gateway.

### What is "One Agent"?

An agent is a fully scoped brain with:
- Own workspace
- State directory
- Session store
- Auth profiles

### Paths (Quick Map)

| Path | Purpose |
|------|---------|
| `~/.fusion/fusion.json` | Config |
| `~/.fusion` | State dir |
| `~/.fusion/workspace` | Workspace |
| `~/.fusion/agents/<agentId>/agent` | Agent dir |
| `~/.fusion/agents/<agentId>/sessions` | Sessions |

### Multiple Agents = Multiple People, Multiple Personalities

Each `agentId` becomes a fully isolated persona: different phone numbers, different personalities, separate auth/sessions.

### Example: Two WhatsApps → Two Agents

```json
{
  "agents": {
    "list": [
      { "id": "home", "workspace": "~/.fusion/workspace-home" },
      { "id": "work", "workspace": "~/.fusion/workspace-work" }
    ]
  },
  "bindings": [
    { "agentId": "home", "match": { "channel": "whatsapp", "accountId": "personal" } },
    { "agentId": "work", "match": { "channel": "whatsapp", "accountId": "biz" } }
  ]
}
```

### WhatsApp Access Control

DM access control (`allowFrom`) is global per WhatsApp account, not per agent.

### Routing Hierarchy

Peer bindings always win over channel-wide rules; keep peer bindings at the top of the list.

### Per-Agent Sandbox & Tools

Configure different sandbox modes and tool allow/deny lists per agent:

```json
{
  "agents": {
    "list": [
      {
        "id": "family",
        "sandbox": { "mode": "read-only" },
        "tools": { "allow": ["read", "memory_search"] }
      }
    ]
  }
}
```

---

## 11. Session Management

Fusion Swarms treats one direct-chat session per agent as primary.

### Session Keys

| Type | Format |
|------|--------|
| Direct chats | `agent:<agentId>:<mainKey>` |
| Groups | `agent:<agentId>:<channel>:group:<id>` |
| Threads | Append `:thread:<threadId>` |

### Gateway is the Source of Truth

All session state is owned by the gateway. Clients query the gateway.

### Where State Lives

| Location | Purpose |
|----------|---------|
| `~/.fusion/agents/<agentId>/sessions/sessions.json` | Store |
| `~/.fusion/agents/<agentId>/sessions/<SessionId>.jsonl` | Transcripts |

### Session Pruning

Fusion Swarms trims old tool results from the in-memory context right before LLM calls.

### Lifecycle

- **Reset policy:** Sessions reused until expiry
- **Daily reset:** Defaults to 4:00 AM local time
- **Idle reset:** Optional

### Send Policy

Optional configuration to block delivery for specific session types:

```json
{
  "sessions": {
    "sendPolicy": {
      "rules": [
        { "match": { "channel": "discord" }, "action": "block" }
      ]
    }
  }
}
```

Runtime override: `/send on|off`

### Reset Behavior

- `/new` or `/reset` creates a fresh `sessionId`
- `/new <model>` allows fuzzy matching for model aliases
- If sent alone, a short "hello" greeting turn runs to confirm

### Cron Jobs

Isolated cron jobs always mint a fresh `sessionId` per run (no idle reuse).

### Origin Fields

Session metadata includes:
- `label`, `provider`, `from`, `to`
- `accountId`, `threadId` (if available)

### Detailed Configuration Example

```json
{
  "sessions": {
    "dmScope": "per-account",
    "identityLinks": [],
    "resetByType": {
      "daily": { "at": "04:00" }
    },
    "resetByChannel": {}
  }
}
```

---

## 12. Session Pruning

Every model has a context window. Long-running chats accumulate messages; once the window is tight, Fusion Swarms compacts older history.

### What Compaction Is

Summarizes older conversation into a compact summary entry and keeps recent messages intact.

### Auto-compaction (Default On)

Triggers when a session nears the context window. Runs a silent memory flush before compacting.

### Manual Compaction

Use `/compact` (optionally with instructions) to force a compaction pass.

### Soft vs Hard Pruning

| Type | Description |
|------|-------------|
| **Soft-trim** | Keeps head/tail with a `...` marker |
| **Hard-clear** | Replaces entire result with a placeholder |

### Context Window Estimation

Base window resolves via:
1. `contextWindow` override
2. Model definition
3. Default 200k

`agents.defaults.contextTokens` acts as a cap.

### Mode & Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `mode` | `cache-ttl` | Pruning mode |
| `keepLastAssistants` | 4 | Minimum assistants to keep |
| `softTrimRatio` | 0.3 | Ratio for soft trim |
| `hardClearRatio` | 0.7 | Ratio for hard clear |

### Pruning Conditions

- If not enough assistant messages to establish cutoff, pruning is skipped
- Tool results containing image blocks are never trimmed or cleared

### Tool Selection

Restrict pruning to specific tools using allow/deny lists with wildcards:

```json
{
  "pruning": {
    "allow": ["exec", "read"],
    "deny": ["browser_*"]
  }
}
```

---

## 13. Session Tools

### Tool Names

- `sessions_list`
- `sessions_history`
- `sessions_send`
- `sessions_spawn`

### sessions_list

List sessions as an array of rows. Supports filtering by kinds, limit, activeMinutes.

### sessions_history

Fetch transcript for one session.

### sessions_send

Send a message into another session. Supports:
- Fire-and-forget (`timeoutSeconds: 0`)
- Wait-for-reply (specify timeout)

### sessions_spawn

Spawn a sub-agent run in an isolated session and announce the result back.

### Reserved Keys

`global` and `unknown` are reserved session key values and are never listed.

### Ping-Pong Loop

- Reply exactly `REPLY_SKIP` to stop the ping-pong loop between agents
- Max turns: `session.agentToAgent.maxPingPongTurns` (default 5)

### Announce Step

- Runs after the primary run completes
- Includes original request + round-1 reply + latest ping-pong reply
- Reply exactly `ANNOUNCE_SKIP` to stay silent during announce

---

## 14. Presence

Fusion Swarms "presence" is a lightweight view of the Gateway itself and connected clients (mac app, WebChat, CLI, etc.).

### Presence Fields

| Field | Description |
|-------|-------------|
| `instanceId` | Stable client identity |
| `host`, `ip` | Host name and IP |
| `version`, `deviceFamily` | Client info |
| `mode` | `ui`, `webchat`, `cli`, `node`, etc. |

### Modes

- `ui` - Desktop app
- `webchat` - Web chat interface
- `cli` - Command line
- `backend` - Backend service
- `probe` - Health probe
- `test` - Test client
- `node` - Connected node/device

### Bounded Size

Presence has a max entries limit of 200; oldest entries are dropped first.

### CLI Omission

`client.mode === "cli"` commands are intentionally not turned into presence entries to avoid spamming the list.

---

## 15. Channel Routing

Fusion Swarms routes replies back to the channel where a message came from.

### Key Terms

| Term | Description |
|------|-------------|
| **Channel** | `whatsapp`, `telegram`, `discord`, etc. |
| **AccountId** | Per-channel account instance |
| **AgentId** | Isolated workspace + session store |
| **SessionKey** | Bucket key for context |

### Routing Rules

Picks one agent per inbound message via bindings:
- `peer` - Specific user
- `guild` - Server/guild
- `team` - Team
- `account` - Account-level
- `channel` - Channel-type
- `default` - Fallback

### WebChat Default

WebChat attaches to the selected agent and defaults to that agent's main session.

### Threading

| Platform | Thread Format |
|----------|---------------|
| **Slack/Discord** | Append `:thread:<threadId>` |
| **Telegram** | Embed `:topic:<topicId>` in group key |

---

## 16. Messages

Ties together inbound messages, sessions, queueing, streaming, and reasoning.

### Message Flow

Inbound → routing → session key → queue → agent run → outbound replies

### Inbound Dedupe

Keeps a short-lived cache to prevent duplicate triggers on reconnect.

### Inbound Debouncing

Batches rapid consecutive messages. Configurable via `messages.inbound.debounceMs`.

**Debouncing Rules:**
- Control commands bypass debouncing
- Media/attachments flush immediately, ignoring debounce timers

### Body Construction

| Field | Description |
|-------|-------------|
| `Body` | Prompt text sent to agent (may include history wrappers) |
| `CommandBody` | Raw user text for directive parsing |
| `RawBody` | Legacy alias for CommandBody |

### Group Chat History

History buffers are pending-only (messages that didn't trigger a run). Configurable via `messages.groupChat.historyLimit` (set to 0 to disable).

### Streaming

Block streaming sends partial replies. Controlled by `agents.defaults.blockStreamingDefault`.

---

**Last Updated:** 2026-02-02  
**Documentation Version:** 1.0
