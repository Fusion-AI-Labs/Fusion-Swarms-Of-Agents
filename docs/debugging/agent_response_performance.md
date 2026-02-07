# Agent Response Performance — Debugging Guide

**Date:** 2026-02-07
**Issue:** Agent chat messages not being processed; 120s+ response times
**Root Cause:** FAISS native C calls blocking Python asyncio event loop
**Fix:** Rust Unlimited Memory (FTS5) as primary search, FAISS as secondary

---

## Symptoms

1. User sends chat message in WebUI
2. Server returns `{"message": "Message received."}` (HTTP OK)
3. Agent NEVER generates a response
4. Poll shows `type=util heading="Searching memories..."` as last entry — permanently stuck
5. Server health reports `active_agents: 0` despite pending messages
6. Self-supervisor logs repeated `STUCK DETECTED: Agent idle for 60s - Intervention #N`
7. Interventions fail to unstick the agent because the event loop is blocked

## Root Cause Analysis

### The Blocking Chain

```
User Message
  -> message_async.py (HTTP handler, returns immediately)
  -> context.communicate(UserMessage)
  -> agent._process_chain()
  -> Extension: _50_recall_memories.py
  -> asyncio.create_task(search_memories())
  -> Memory.get(agent)              # Loads FAISS index
  -> db.search_similarity_threshold()
  -> FAISS IndexFlatIP.search()     # <-- BLOCKS EVENT LOOP (native C)
  -> sentence-transformers embed()  # <-- BLOCKS EVENT LOOP (native C/CUDA)

  asyncio.wait_for(timeout=8.0)     # NEVER FIRES because event loop is blocked
```

### Why asyncio timeouts don't work with FAISS

`asyncio.wait_for()` relies on the event loop processing callbacks. When a native C
function (FAISS `IndexFlatIP.search()` or `sentence-transformers` embedding) runs,
it holds the GIL and blocks the entire event loop. The timeout callback is scheduled
but never executes because the loop can't process it.

This is a fundamental Python limitation: **asyncio cannot cancel blocking native code**.

### Evidence from server logs

```
STUCK DETECTED: Agent idle for 64s - Intervention #1
STUCK DETECTED: Agent idle for 60s - Intervention #2
STUCK DETECTED: Agent idle for 60s - Intervention #3
STUCK DETECTED: Agent idle for 60s - Intervention #4
STUCK DETECTED: Agent idle for 60s - Intervention #5
```

Each intervention sends a `UserMessage` to `agent.intervention`, but the agent loop
is blocked inside the FAISS native call and never checks `self.intervention`.

### Response time breakdown (BEFORE fix)

| Phase | Time | Blocking? |
|-------|------|-----------|
| HTTP handler | <10ms | No |
| Extension chain (pre-recall) | ~100ms | No |
| Memory search: LLM query generation | 3-8s | Async (but can hang) |
| Memory search: Embedding generation | 2-15s | **YES (native C/CUDA)** |
| Memory search: FAISS similarity | 1-5s | **YES (native C)** |
| Knowledge preloading | 5-30s | Partially blocking |
| Main LLM API call | 5-30s | Async (network I/O) |
| Response streaming | 2-10s | Async |
| Memorization (post-response) | 5-15s | **Blocks next message** |
| **Total** | **~60-120s** | |

### Contributing factors

- `GOD Agents API: Invalid authentication` — repeated error floods the log
- Memory search timeout set to 15s display but 8s actual — mismatch
- Memorization runs synchronously after response, blocking the next message
- Knowledge preloading on first iteration adds 5-30s
- 346 total LLM calls with 81.2% success rate — 18.8% failures add retries

---

## The Fix: Rust Unlimited Memory as Primary Search

### Architecture change

```
BEFORE (blocking):
  User Message -> FAISS (native C, blocks event loop) -> LLM -> Response

AFTER (non-blocking):
  User Message -> Rust HTTP API (async, <100ms) -> LLM -> Response
                  |
                  v (fallback only)
                  FAISS via asyncio.to_thread() (non-blocking)
```

### Rust Unlimited Memory System

- **API:** HTTP on port 37778 (configurable via `MEMORY_API_PORT`)
- **Search:** FTS5 full-text search (SQLite, <10ms for typical queries)
- **Storage:** SQLite WAL mode (concurrent reads, no locks)
- **Progressive disclosure:** 3-layer search (compact index -> timeline -> full details)
- **Binary:** `rust_core/target/release/fusion_core`

### Search endpoint

```
GET http://127.0.0.1:37778/api/memory/search?query=<text>&limit=20
```

Returns:
```json
{
  "success": true,
  "data": {
    "observations": [
      {"id": 1, "content_preview": "...", "obs_type": "Discovery", ...}
    ],
    "sessions": [...],
    "total_count": 42,
    "strategy": "fts5"
  }
}
```

### Response time breakdown (AFTER fix)

| Phase | Time | Notes |
|-------|------|-------|
| HTTP handler | <10ms | Same |
| Extension chain (pre-recall) | ~100ms | Same |
| Memory search: Rust FTS5 | **<100ms** | Async HTTP, non-blocking |
| Memory search: FAISS fallback | 2-15s | Only if Rust unavailable, runs in thread |
| Main LLM API call | 2-5s | Async (network I/O) |
| Response streaming | 1-3s | Async |
| Memorization | **0ms** | Fire-and-forget background task |
| **Total** | **~3-8s** | |

---

## Debugging Checklist

### Agent not responding to messages

1. **Check health:** `curl -s localhost:9009/api/health/comprehensive | python3 -m json.tool`
   - Look at `active_agents` count
   - Look at `traffic_stats.messages_per_min`

2. **Check poll for stuck entries:** `curl -s localhost:9009/poll -X POST -H "Content-Type: application/json" -d '{"context":"<CONTEXT_ID>"}' | python3 -m json.tool`
   - If last entry is `"Searching memories..."` for >30s → FAISS is blocking
   - If last entry is `type=user` with no agent response → agent loop not started

3. **Check server logs:** `tail -50 /tmp/server_out.log`
   - Look for `STUCK DETECTED` messages
   - Look for `Error:` or `Exception:` messages
   - Look for `RateLimitError` or `APIConnectionError`

4. **Check Rust memory API:** `curl -s localhost:37778/api/memory/health`
   - If reachable → Rust memory is working, search should be instant
   - If unreachable → check if `fusion_core` binary is running: `pgrep -f fusion_core`

5. **Restart if stuck:** Kill server: `kill <PID>`, then `python run_ui.py --port=9009`
   - Or use `server_failsafe.py` which auto-restarts on crash

### Slow response times (>10s)

1. **Memory recall taking too long:**
   - Check if Rust memory API is running (instant search)
   - If FAISS fallback is active, check embedding model loading time
   - Disable `memory_recall_query_prep` to skip LLM query generation

2. **LLM API slow:**
   - Check provider status in health endpoint
   - Check for rate limiting errors
   - Consider switching to faster model (e.g., `grok-4-1-fast-reasoning`)

3. **Memorization blocking:**
   - Should be fire-and-forget after fix
   - If blocking, check `_50_memorize.py` for `await` on memorization

4. **Knowledge preloading:**
   - Only happens on first iteration
   - Check if knowledge files are large (10+ files can take 30s)

---

## Configuration

### Memory recall settings (in .env with `FS_SET_` prefix)

| Setting | Default | Recommended | Notes |
|---------|---------|-------------|-------|
| `memory_recall_enabled` | `true` | `true` | Master switch |
| `memory_recall_delayed` | `true` | `true` | Non-blocking background search |
| `memory_recall_interval` | `8` | `1` | Search every Nth iteration (1=every time) |
| `memory_recall_history_len` | `5000` | `2000` | Chars of history to analyze (lower=faster) |
| `memory_recall_query_prep` | `true` | `false` | Skip LLM query generation (saves 3-8s) |
| `memory_recall_post_filter` | `false` | `false` | LLM post-filtering (expensive) |
| `memory_recall_similarity_threshold` | `0.4` | `0.3` | Lower=more results |

### Rust memory settings (environment variables)

| Variable | Default | Notes |
|----------|---------|-------|
| `MEMORY_API_PORT` | `37778` | Rust memory API port |
| `XDG_DATA_HOME` | `~/.local/share` | Memory DB location base |
| Memory DB path | `$XDG_DATA_HOME/fusion-swarms/memory/fusion_memory.db` | SQLite WAL |

---

## Files Involved

| File | Role |
|------|------|
| `python/extensions/message_loop_prompts_after/_50_recall_memories.py` | Memory recall (search) |
| `python/extensions/message_loop_prompts_after/_91_recall_wait.py` | Wait for recall task |
| `python/extensions/message_loop_end/_50_memorize.py` | Post-response memorization |
| `python/helpers/memory.py` | FAISS Memory class |
| `python/helpers/self_supervisor.py` | Stuck detection + intervention |
| `rust_core/src/memory/` | Rust unlimited memory system |
| `rust_core/src/memory/api.rs` | HTTP API endpoints |
| `rust_core/src/memory/search.rs` | FTS5 search engine |
| `run_ui.py` | Server startup (auto-starts Rust binary) |
