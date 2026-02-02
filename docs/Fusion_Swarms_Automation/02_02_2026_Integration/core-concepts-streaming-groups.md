# Fusion Swarms Of Agents - Streaming, Chunking & Groups

**Date:** 02-02-2026  
**Version:** 1.0  
**Target Platform:** Arch Linux / Rust

---

## Table of Contents

1. [Streaming and Chunking](#1-streaming-and-chunking)
2. [Markdown Formatting](#2-markdown-formatting)
3. [Groups](#3-groups)

---

## 1. Streaming and Chunking

Fusion Swarms features two distinct streaming layers:

| Layer | Description | Channels |
|-------|-------------|----------|
| **Block Streaming** | Emits completed blocks (coarse chunks) to channels | All channels |
| **Token-ish Streaming** | Updates a draft bubble with partial text during generation | Telegram only |

### Block Streaming (Channel Messages)

Block streaming sends assistant output in coarse chunks as they become available.

**Flow:**
```
Model output (text_delta/events) → Chunker (min/max bounds) → Channel send (block replies)
```

### Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `agents.defaults.blockStreamingDefault` | `"off"` | Enable/disable block streaming |
| `agents.defaults.blockStreamingBreak` | `"text_end"` | When to flush: `"text_end"` or `"message_end"` |
| `agents.defaults.blockStreamingChunk` | - | Configure `minChars`, `maxChars`, `breakPreference` |
| `agents.defaults.blockStreamingCoalesce` | - | Merge streamed blocks before sending |

### Block Streaming Break Modes

| Mode | Behavior |
|------|----------|
| `text_end` | Flush buffer on every `text_end` event, streaming blocks as they emit |
| `message_end` | Wait until assistant message finishes to flush. If text exceeds `maxChars`, chunker emits multiple chunks at the end |

### Chunking Algorithm

Implemented by `EmbeddedBlockChunker`.

**Bounds:**
- Buffers until `minChars` (low bound) is met
- Prefers splits before `maxChars` (high bound)

**Break Preference (in order):**
1. Paragraph
2. Newline
3. Sentence
4. Whitespace
5. Hard break

**Code Fences:**
- Never splits inside code fences
- If forced at `maxChars`, closes and reopens the fence to keep Markdown valid

**Channel Hard Cap:**
- Internal `maxChars` is clamped to the channel's `textChunkLimit`
- Ensures compliance with external API limits

**Chunk Mode:**
- `length` (default) - Split based on character count
- `newline` - Split on blank lines/paragraphs before applying length chunking

### Coalescing (Merge Streamed Blocks)

Merges consecutive block chunks before sending to reduce "single-line spam."

| Setting | Description |
|---------|-------------|
| `idleMs` | Wait for idle gaps before flushing |
| `maxChars` | Flush immediately if buffer exceeds this |
| `minChars` | Hold back small fragments until enough text accumulates |
| `Joiner` | Derived from `breakPreference` (e.g., paragraph uses `\n\n`) |

**Defaults:**
- `minChars` bumped to 1500 for Signal/Slack/Discord unless overridden

### Human-like Pacing

Adds a randomized pause between block replies (after the first block) for natural feel.

```json
{
  "agents": {
    "defaults": {
      "humanDelay": {
        "mode": "natural",
        "minMs": 800,
        "maxMs": 2500
      }
    }
  }
}
```

**Modes:**
- `off` (default) - No delay
- `natural` - 800–2500ms randomized
- `custom` - Specify `minMs`/`maxMs`

**Exclusions:**
- Delay applies only to block replies
- Does not affect final replies, tool summaries, or first block

### Channel Overrides

```json
{
  "channels": {
    "discord": {
      "blockStreaming": true,
      "textChunkLimit": 2000,
      "chunkMode": "length"
    }
  }
}
```

**Discord Specifics:**
- Soft cap: `channels.discord.maxLinesPerMessage` (default 17) to avoid UI clipping

**Non-Telegram Channels:**
- Require explicit `*.blockStreaming: true` to enable block replies

### Telegram Draft Streaming (Token-ish)

The only channel with draft streaming capabilities.

**Mechanism:**
- Uses Bot API `sendMessageDraft` in private chats with topics

**Modes (`channels.telegram.streamMode`):**

| Mode | Description |
|------|-------------|
| `partial` | Updates draft with latest stream text |
| `block` | Updates draft using chunker rules |
| `off` | No draft streaming |

**Draft Chunking:**
- Controlled by `channels.telegram.draftChunk` (defaults: min 200, max 800 chars)
- Separate from main block streaming config

**Double-Stream Prevention:**
- When draft streaming is active, block streaming is disabled for replies

**Reasoning Visibility:**
- `/reasoning` stream content writes into the draft bubble on Telegram

### Configuration Locations

```json
{
  "agents": {
    "defaults": {
      "blockStreamingDefault": "on",
      "blockStreamingBreak": "text_end",
      "blockStreamingChunk": {
        "minChars": 300,
        "maxChars": 1500,
        "breakPreference": "paragraph"
      },
      "blockStreamingCoalesce": {
        "idleMs": 500,
        "maxChars": 2000
      },
      "humanDelay": {
        "mode": "natural"
      }
    },
    "list": [
      {
        "id": "fast",
        "humanDelay": { "mode": "off" }
      }
    ]
  }
}
```

---

## 2. Markdown Formatting

### Intermediate Representation (IR) & Pipeline

**IR Composition:**
- Preserves source text exactly
- Carries style spans (bold/italic/strike/code/spoiler)
- Carries link spans

**Offset Units:**
- Offsets in IR are **UTF-16 code units**
- Critical for Signal's style range API (requires UTF-16 alignment)
- Using code point offsets causes misalignment on Signal

**Pipeline Order:**
1. Parse Markdown → IR
2. Chunking happens on IR text before rendering
3. Ensures inline formatting never breaks across chunks
4. Spans are sliced per chunk

**Renderer Exclusions:**
- Channels using plain text or native formatting:
  - WhatsApp
  - iMessage
  - MS Teams
  - Discord (uses native formatting)

### Rendering Specifics

#### Slack

- Links: `<url|label>` format
- Bare URLs remain bare
- Angle-bracket tokens (e.g., `<@U123>`) must be preserved

#### Telegram

Uses HTML tags:

| Style | Tag |
|-------|-----|
| Bold | `<b>` |
| Italic | `<i>` |
| Strikethrough | `<s>` |
| Inline code | `<code>` |
| Code block | `<pre><code>` |
| Link | `<a href="...">` |

- Text outside tags must be escaped to avoid broken markup

#### Signal

- Uses plain text with text-style ranges
- Links become `label (url)` only if label differs from URL

### Table Handling

**Opt-in Parsing:**
- Markdown tables only parsed when channel explicitly opts in

**Conversion Modes:**

| Mode | Description | Default For |
|------|-------------|-------------|
| `code` | Render tables as code blocks | Most channels |
| `bullets` | Convert rows to bullet points | Signal, WhatsApp |
| `off` | Disable parsing; raw text passes through | - |

**Configuration Scope:**
```json
{
  "channels": {
    "discord": {
      "markdown": { "tables": "code" }
    }
  },
  "accounts": {
    "work": {
      "markdown": { "tables": "bullets" }
    }
  }
}
```

### Chunking & Style Rules

**Code Fences:**
- Preserved as single block with trailing newline
- Prevents channels from rendering closing fence incorrectly

**Prefixes:**
- List and blockquote prefixes are part of IR text
- Chunking logic aware - won't split mid-prefix

**Style Reopening:**
- Inline styles never split across chunks
- Renderer automatically "reopens" styles at chunk start if previous ended inside styled span

### Link Policy & Parsing

**Slack Autolink:**
- Explicitly disabled during parse step
- Prevents double-linking (parser autolinks + renderer wraps again)

**Signal Links:**
- Applies `label (url)` format only if label differs from URL

### Spoilers

- Spoiler markers (`||spoiler||`) parsed **only for Signal**
- Maps to `SPOILER` style range on Signal
- All other channels treat as plain text

### Implementation & Gotchas

**Helper Functions:**
- `markdownToIR(...)` - Parse Markdown to IR
- `renderMarkdownWithMarkers(...)` - Render IR with markers
- `chunkMarkdownIR(...)` - Chunk IR text

**Critical Constraints:**
- **UTF-16 Constraint:** Signal style ranges strictly bound to UTF-16 offsets
- **Trailing Newlines:** Essential for fenced code blocks to ensure closing marker on own line

---

## 3. Groups

### Session & Identity Architecture

**No Separate Bot User:**
- Fusion Swarms "lives" on the user's actual account (WhatsApp/Telegram/etc.)
- Not a separate bot user added to groups
- It's the user's account presence

**Session Key Structure:**

| Chat Type | Session Key Format |
|-----------|-------------------|
| Direct chats | `agent:<agentId>:<mainKey>` |
| Groups | `agent:<agentId>:<channel>:group:<id>` |
| Rooms/Channels | `agent:<agentId>:<channel>:channel:<id>` |
| Telegram forum topics | Append `:topic:<threadId>` |

**Heartbeats:**
- Heartbeat events specifically skipped for group sessions

### Execution Modes & Sandboxing

**Single-Agent Posture:**
- Run single agent where:
  - DMs use main session (host access)
  - Groups use non-main sessions (sandboxed/Docker)
- One "brain" but two execution security postures

**Workspace Isolation:**
```json
{
  "agents": {
    "defaults": {
      "sandbox": {
        "workspaceAccess": "none",
        "binds": [
          "~/FriendsShared:/data:ro"
        ]
      }
    }
  }
}
```

### Group Policy Logic

**Evaluation Order:**
1. Check `groupPolicy` (`open`/`disabled`/`allowlist`)
2. Check group allowlists (`*.groups`, `*.groupAllowFrom`, channel-specific lists)
3. Check mention gating (`requireMention`, `/activation`)

**Channel-Specific Structures:**

| Channel | Configuration Path |
|---------|-------------------|
| **Discord** | `channels.discord.guilds.<id>.channels` |
| **Slack** | `channels.slack.channels` |
| **Matrix** | `channels.matrix.groups` (supports room IDs, aliases, or names) |

**Telegram ID Formats:**
- Numeric IDs: `123456789`
- Prefixed IDs: `telegram:...`, `tg:...`
- Usernames: `@alice`

### Mention Gating & Activation

**Implicit Mentions:**
Replying to a bot message counts as implicit mention on:
- Telegram
- WhatsApp
- Slack
- Discord
- MS Teams

**Mention Patterns:**
- `mentionPatterns` are case-insensitive regexes
- Used as fallback if native mentions unavailable

**History Context:**
- Group history context is **pending-only**
- Messages skipped due to mention gating not included
- Controlled by `messages.groupChat.historyLimit`

**Activation Command:**
```
/activation mention    # Respond only when mentioned
/activation always     # Respond to all messages
```

- Must be sent as standalone message
- Owner status determined by `allowFrom` or bot's self E.164

### Tool Restrictions

**Resolution Hierarchy:**
1. Group/Channel `toolsBySender` match
2. Group/Channel `tools` (global group setting)
3. Default `toolsBySender` match
4. Default `tools`

**Configuration Example:**
```json
{
  "channels": {
    "discord": {
      "groups": {
        "123456": {
          "tools": ["read", "memory_search"],
          "toolsBySender": {
            "owner": {
              "alsoAllow": ["exec", "write"]
            }
          }
        }
      }
    }
  }
}
```

### Display & Context

**Labels:**
- Groups: `g-<slug>` (lowercase, spaces to hyphens, keep `#@+._-`)
- Rooms: `#room`

**Context Fields:**

| Field | Description |
|-------|-------------|
| `ChatType` | `group` for groups |
| `GroupSubject` | Group name/topic |
| `GroupMembers` | Member list (if available) |
| `WasMentioned` | Boolean |
| `MessageThreadId` | Telegram forums |
| `IsForum` | Boolean for Telegram |

**Agent Prompting:**
- Group intro included on first turn of new group session
- Instructs model to:
  - Behave like a human
  - Avoid Markdown tables
  - Avoid literal `\n` sequences

### Platform Specifics

#### iMessage
- Prefers `chat_id:<id>` for routing and allowlisting

#### WhatsApp
- See specific documentation for history injection nuances
- Mention handling specifics

### Configuration Example

```json
{
  "agents": {
    "defaults": {
      "groupPolicy": "allowlist"
    }
  },
  "channels": {
    "telegram": {
      "groupAllowFrom": ["@alice", "@bob"],
      "groups": {
        "-1001234567890": {
          "tools": ["read", "memory_search", "sessions_send"],
          "requireMention": false
        }
      }
    },
    "discord": {
      "guilds": {
        "123456789": {
          "channels": {
            "general": {
              "tools": ["read", "memory_search"],
              "requireMention": true
            }
          }
        }
      }
    }
  }
}
```

---

**Last Updated:** 2026-02-02  
**Documentation Version:** 1.0
