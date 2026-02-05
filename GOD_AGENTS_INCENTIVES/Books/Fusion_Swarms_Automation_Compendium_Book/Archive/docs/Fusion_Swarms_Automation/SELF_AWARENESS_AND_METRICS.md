# Self-Awareness and Metrics System

The Fusion Swarms self-awareness subsystem gives the agent episodic memory of its own performance. Every model call is logged to a persistent JSONL journal. A background engine reads that journal, detects failure patterns, computes trends, tunes system parameters, and surfaces insights to both the agent prompt and the web dashboard.

---

## 1. Architecture Overview

```
unified_call()
    |
    v
PerformanceLog.log()            <-- append JSONL entry (latency, tokens, cost, success)
    |
    v
self_awareness_hook              <-- post-response hook, triggers auto-tune every N calls
    |
    v
SelfAwarenessEngine.refresh()    <-- pattern detection, alerts, recommendations
    |
    +---> auto_tune()            <-- adjust circuit breakers, deprioritize failing models
    |
    +---> store_insight()        <-- persist insights to agent Memory (solutions area)
    |
    +---> generate_brief_context() --> injected into agent system prompt
    |
    v
MetricsDashboard API             <-- GET /metrics_dashboard aggregates everything
    |
    v
performance-store.js             <-- Alpine.js store, polls every 15s
    |
    +---> performance-dashboard.html   <-- tables, cards, bar chart, self-report
    +---> performance-alerts.html      <-- toast notifications (fixed top-right)
    +---> quality-score.html           <-- thumbs up/down per message
```

### Key files

| Layer | File | Purpose |
|-------|------|---------|
| Backend | `python/helpers/performance_log.py` | Append-only JSONL journal with query/summary/rotation |
| Backend | `python/helpers/self_awareness.py` | Pattern detection, auto-tune, self-report generation |
| Backend | `python/helpers/self_awareness_context.py` | Cached brief context string for prompt injection |
| Backend | `python/helpers/self_awareness_memory.py` | Store/recall insights via the Memory system |
| Backend | `python/helpers/self_awareness_hook.py` | Post-response hook triggering periodic auto-tune |
| Backend | `python/helpers/cost_tracker.py` | Per-model token cost estimation |
| Backend | `python/helpers/context_metrics.py` | Per-conversation metric aggregation |
| Backend | `python/api/model_benchmarks.py` | Static benchmark scores (Elo, MMLU, HumanEval, etc.) |
| Backend | `python/api/metrics_dashboard.py` | `GET /metrics_dashboard` aggregation endpoint |
| Frontend | `webui/components/modals/performance/performance-store.js` | Alpine.js reactive store |
| Frontend | `webui/components/modals/performance/performance-dashboard.html` | Full dashboard UI |
| Frontend | `webui/components/modals/performance/performance-alerts.html` | Toast alert overlay |
| Frontend | `webui/components/chat/feedback/quality-score.html` | Thumbs up/down widget |

---

## 2. Performance Journal

**Location:** `logs/performance_journal.jsonl`

### Entry schema (`PerformanceEntry`)

```json
{
  "timestamp": "2026-01-31T12:34:56.789012+00:00",
  "model": "claude-sonnet-4",
  "provider": "anthropic",
  "task_type": "chat",
  "task_description": "User asked about deployment",
  "latency_ms": 1423.7,
  "tokens_in": 2048,
  "tokens_out": 512,
  "cost_estimate": 0.013824,
  "success": true,
  "error_type": "",
  "quality_score": -1.0,
  "circuit_state": "closed",
  "retry_count": 0,
  "fallback_used": false,
  "context_id": "ctx_abc123"
}
```

**Field reference:**

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | ISO 8601 | UTC time of the call, auto-populated if empty |
| `model` | string | Model name used for the call |
| `provider` | string | Provider identifier (anthropic, openai, google, etc.) |
| `task_type` | string | One of: `chat`, `tool_call`, `verification`, `routing`, `auto_tune` |
| `task_description` | string | Freeform description of what was requested |
| `latency_ms` | float | Wall-clock time for the call in milliseconds |
| `tokens_in` | int | Input token count |
| `tokens_out` | int | Output token count |
| `cost_estimate` | float | USD cost estimate from `cost_tracker.estimate_cost()` |
| `success` | bool | Whether the call completed without error |
| `error_type` | string | Error category if `success=false` (e.g., `timeout`, `rate_limit`, `auth`) |
| `quality_score` | float | `-1` = not assessed, `0` = poor, `1` = good (set by user feedback) |
| `circuit_state` | string | Circuit breaker state at call time (`closed`, `open`, `half_open`) |
| `retry_count` | int | How many retries were needed |
| `fallback_used` | bool | Whether a fallback model was used |
| `context_id` | string | Conversation/context identifier for correlation |

### Query API

```python
from python.helpers.performance_log import get_performance_log

plog = get_performance_log()

# Last 100 entries (no filter)
entries = plog.query(last_n=100)

# Filter by model name
entries = plog.query(last_n=50, model="claude-sonnet-4")

# Filter by success status
failures = plog.query(last_n=200, success=False)

# Filter by time (ISO 8601 string comparison)
entries = plog.query(last_n=500, since="2026-01-30T00:00:00+00:00")

# Filter by task type
entries = plog.query(last_n=100, task_type="chat")

# Combine multiple filters
entries = plog.query(last_n=50, model="gpt-5", success=True, task_type="tool_call")
```

### Aggregate queries

```python
# 24-hour summary
summary = plog.get_summary(hours=24)
# Returns:
# {
#   "period_hours": 24,
#   "total_calls": 847,
#   "success_rate": 0.972,
#   "avg_latency_ms": 380.2,
#   "total_cost": 2.4713,
#   "models_used": ["claude-sonnet-4", "claude-haiku-3.5", "gpt-4.1-mini"],
#   "error_types": {"timeout": 5, "rate_limit": 3}
# }

# Deep per-model report
report = plog.get_model_report("claude-sonnet-4")
# Returns:
# {
#   "model": "claude-sonnet-4",
#   "total_calls": 312,
#   "success_rate": 0.9808,
#   "avg_latency_ms": 425.3,
#   "p50_latency_ms": 380.0,
#   "p95_latency_ms": 1120.5,
#   "total_cost": 1.8432,
#   "total_retries": 8,
#   "fallback_count": 2
# }

# Failure pattern detection — groups by (model, error_type)
patterns = plog.get_failure_patterns(last_n=200)
# Returns:
# [
#   {
#     "model": "gpt-5-mini",
#     "error_type": "timeout",
#     "count": 12,
#     "task_types": ["chat", "tool_call"],
#     "first_seen": "2026-01-30T08:00:00+00:00",
#     "last_seen": "2026-01-31T10:30:00+00:00"
#   }
# ]

# Improvement trends — splits last 1000 entries into older/recent halves
trends = plog.get_improvement_trends()
# Returns:
# {
#   "status": "ok",
#   "older_period": {"success_rate": 0.95, "avg_latency_ms": 450.0, "avg_cost": 0.003},
#   "recent_period": {"success_rate": 0.97, "avg_latency_ms": 380.0, "avg_cost": 0.0028},
#   "latency_change_pct": -15.6,
#   "success_rate_change_pct": 2.1
# }
# Note: returns {"status": "insufficient_data"} if fewer than 20 entries exist.

# Entry count
count = plog.get_entry_count()
```

### Rotation policy

- **Max file size:** 50 MB (`MAX_SIZE_BYTES = 50 * 1024 * 1024`)
- **Strategy:** Size-based rotation. When the log exceeds 50 MB, the current file is renamed to `performance_journal.YYYYMMDD_HHMMSS.jsonl` and a new empty file is started.
- **Rotation check:** Runs inside the write lock before every `log()` call.
- **Manual trigger:** `plog.rotate()` (acquires the write lock and checks size).
- **Old files:** Preserved in `logs/`. No automatic deletion.

---

## 3. Self-Awareness Engine

**File:** `python/helpers/self_awareness.py`

The `SelfAwarenessEngine` is a singleton (`get_self_awareness_engine()`) that reads the performance journal, detects patterns, and produces actionable insights.

### Core methods

| Method | Async | Description |
|--------|-------|-------------|
| `analyze_recent_performance(last_n=50)` | Yes | Per-model breakdown of calls, success rate, latency, cost |
| `detect_failure_patterns()` | Yes | Groups errors by `(model, error_type)`, flags clusters with count >= 3 |
| `assess_model_fit()` | Yes | Compares actual performance vs benchmark Elo scores |
| `auto_tune()` | Yes | Autonomous parameter adjustments (circuit breakers, routing) |
| `generate_self_report()` | Yes | Natural-language summary for the agent to read |
| `generate_brief_context()` | No | One-line cached string for prompt injection |
| `refresh()` | Yes | Full analysis cycle, runs at most once every 5 minutes |
| `get_insights()` | No | Returns current insights dict for the dashboard |
| `store_insight(insight)` | Yes | Stores an insight in the Memory system |
| `recall_relevant_insights(task_description)` | Yes | Searches Memory for past insights relevant to a task |

### Failure pattern detection

`detect_failure_patterns()` queries the last 200 failed entries and groups them by `(model, error_type)`. Only clusters with `count >= 3` are flagged.

**Severity assignment:**

| Count | Severity |
|-------|----------|
| 3-4 | `low` |
| 5-9 | `medium` |
| 10+ | `high` |

**Generated recommendations by error type:**

| Error type contains | Recommendation |
|---------------------|----------------|
| `timeout` | "Increase timeout or route away from {model}" |
| `rate_limit` | "Add rate limiting delay for {model}" |
| `auth` | "Check API key configuration for {model}" |
| count >= 10 | "Consider disabling {model} temporarily" |
| (default) | "Monitor {model} for continued {error_type} errors" |

### Model fit assessment

`assess_model_fit()` compares actual performance against benchmark data from `model_benchmarks.py`. It only considers models with at least 5 calls in the last 24 hours.

Two classes of issues are detected:

- **Underperforming:** Arena Elo > 1250 but success rate < 90%. Example: "Underperforming: gpt-5 has 85.0% success rate despite ELO 1350".
- **Overqualified:** Arena Elo > 1300 but avg latency < 200ms. Example: "Possibly overqualified: gpt-5 responds in 150ms (tasks may be too simple)".

### Self-report generation

`generate_self_report()` produces a multi-line summary:

```
Session Performance Summary (last 24h):
- 847 total model calls, 97.2% success rate
- Average latency: 380ms
- Estimated cost: $2.4700
- Latency trend: improving (-15.6%)
- Success rate trend: improving (+2.1%)
- Recurring issues:
  * gpt-5-mini: timeout (12x) - Consider disabling gpt-5-mini temporarily
- Recent auto-tune actions:
  * circuit_breaker_tune: Tightened due to failure pattern
- Models active: claude-sonnet-4, claude-haiku-3.5, gpt-4.1-mini
```

### Context injection

**File:** `python/helpers/self_awareness_context.py`

The agent receives a brief performance summary in its system prompt via `get_performance_context()`:

```
[Self-Awareness] Active alerts: gpt-5-mini: timeout (12x) | Top recommendation: Consider disabling gpt-5-mini temporarily
```

- Cached for 5 minutes (`_CACHE_TTL = 300`).
- Assembles: summary, latency trend, error trend, active alerts (up to 3), and top recommendation.
- `format_for_system_prompt(context)` wraps it as `\n[Self-Awareness] ...\n`.
- Returns empty string if no data is available or if an exception occurs (fail-safe).

### Memory integration

**File:** `python/helpers/self_awareness_memory.py`

```python
from python.helpers.self_awareness_memory import (
    store_performance_insight,
    recall_performance_insights,
    store_auto_tune_action,
)

# Store an insight in the Memory system (area="solutions")
await store_performance_insight(
    "Claude Sonnet success rate dropped to 85% over the last hour",
    {"model": "claude-sonnet-4", "metric": "success_rate"}
)

# Recall relevant insights for a task
insights = await recall_performance_insights("deployment task", limit=5)
# Returns entries where metadata.type == "performance_insight"

# Store an auto-tune action
await store_auto_tune_action(
    action="circuit_breaker_tune",
    parameter="failure_threshold",
    old_value=5,
    new_value=3,
    reason="High failure rate on gpt-5-mini"
)
# Stores: "Auto-tuned failure_threshold: 5 -> 3. Reason: High failure rate..."
```

Memory integration is best-effort. All functions silently catch exceptions -- if the Memory system is unavailable, operations are no-ops.

### The `refresh()` cycle

`refresh()` is the main entry point for periodic analysis. It is rate-limited to once every 5 minutes (`_analysis_interval_s = 300`).

Execution order:

1. `analyze_recent_performance()` -- updates `_cached_insights`.
2. `detect_failure_patterns()` -- populates `_alerts` (severity `medium` or `high` only).
3. `assess_model_fit()` -- populates `_recommendations`.
4. `auto_tune()` -- applies autonomous adjustments.
5. Updates `_last_analysis_time`.

---

## 4. Metrics Dashboard

### API endpoint

**File:** `python/api/metrics_dashboard.py`

```
GET /metrics_dashboard
Authentication: Required
Content-Type: application/json
```

The endpoint aggregates data from seven subsystems:

| Response key | Source module | Contents |
|-------------|--------------|----------|
| `models` | `python.helpers.model_router` | All registered models with live stats |
| `route_cache` | `python.helpers.model_router` | Cache size, capacity, hit rate |
| `circuit_breakers` | `python.helpers.circuit_breaker` | Per-model state, failure counts |
| `agent_bus` | `python.helpers.agent_bus` | Topic count, message throughput |
| `agent_router` | `python.helpers.agent_router` | Cache stats |
| `benchmarks` | `python.api.model_benchmarks` | Static benchmark scores for all models |
| `performance_summary` | `python.helpers.performance_log` | 24h aggregate (calls, success rate, latency, cost) |
| `performance_trends` | `python.helpers.performance_log` | Older vs recent half comparison |
| `performance_entry_count` | `python.helpers.performance_log` | Total journal entry count |
| `insights` | `python.helpers.self_awareness` | Recommendations, alerts, auto-tune history |
| `self_report` | `python.helpers.self_awareness` | Natural-language performance summary |

Each subsystem is loaded in a try/except block. If any subsystem is unavailable (import error, runtime error), its key is populated with an empty default (empty list, empty dict, or `0`).

The endpoint also triggers `SelfAwarenessEngine.refresh()` on each call, which updates insights, alerts, recommendations, and runs auto-tune (rate-limited to once every 5 minutes).

### Frontend store

**File:** `webui/components/modals/performance/performance-store.js`

An Alpine.js store registered as `modelPerformance` manages all dashboard state.

**State fields:**

| Field | Type | Source |
|-------|------|--------|
| `models` | array | `data.models` |
| `circuitBreakers` | array | `data.circuit_breakers` |
| `agentBus` | object | `data.agent_bus` |
| `agentRouter` | object | `data.agent_router` |
| `routeCache` | object | `data.route_cache` |
| `benchmarks` | object | `data.benchmarks` |
| `insights` | object | `data.insights` |
| `selfReport` | string | `data.self_report` |
| `performanceSummary` | object | `data.performance_summary` |
| `performanceTrends` | object | `data.performance_trends` |
| `historicalComparison` | object | fetched from `/api/performance/history` |
| `entryCount` | number | `data.performance_entry_count` |
| `recentResponses` | array | populated via Socket.io |
| `loading` | boolean | true until first successful fetch |
| `error` | string/null | error message if fetch failed |
| `lastRefresh` | string/null | time of last successful refresh |

**Lifecycle:**

- `onTabActivated()` -- called when the performance modal tab opens. Triggers an immediate `refresh()` and starts a 15-second poll timer.
- `onModalClosed()` -- clears the poll timer to stop background polling.

**Socket.io integration:**

`addResponseMetric(metric)` is called from the Socket.io message handler in `webui/index.js` whenever a model response completes. The metric object is expected to contain at least `model` and `avg_latency_ms`. Metrics are pushed into `recentResponses`, capped at 20 entries. Each entry is timestamped with `_time` (locale time string).

**Feedback submission:**

`submitFeedback(msgId, score)` sends a POST to `/api/performance/feedback` with `{ msg_id, score }`. Called by the quality-score widget.

**Helper methods:**

```javascript
// Benchmark lookup (exact match, then fuzzy substring)
store.getBenchmark("claude-sonnet-4")

// Formatting
store.formatLatency(1423)    // "1.4s"
store.formatLatency(350)     // "350ms"
store.formatLatency(0)       // "-"
store.formatPercent(0.954)   // "95.4%"
store.formatCost(0.0138)     // "$0.0138"
store.formatCost(0)          // "$0.00"

// Circuit breaker CSS class
store.getCircuitStateClass("closed")    // "cb-closed"
store.getCircuitStateClass("open")      // "cb-open"
store.getCircuitStateClass("half_open") // "cb-half-open"

// Computed properties
store.healthyProviders   // "3/4" (closed / total circuit breakers)
store.totalRequests      // number from performanceSummary.total_calls
store.successRate        // formatted percent string
store.hasAlerts          // boolean, true if insights.alerts is non-empty
store.latencyBarMax      // max of recentResponses latencies, min 500
```

### Dashboard UI sections

**File:** `webui/components/modals/performance/performance-dashboard.html`

The dashboard renders six visual sections:

1. **System Health** -- 8 summary cards in a responsive grid: Providers (healthy/total), Bus Topics, Route Cache (size/capacity), Perf Log Entries, Total Calls (24h), Success Rate, Avg Latency, Est. Cost (24h). Shows a "last updated" timestamp in the section header.

2. **Live Model Stats** -- Scrollable table: Model, Provider, Avg Latency, P95 Latency, Error Rate, Requests, Circuit State. Circuit state is a colored dot (green=closed, red=open, yellow=half_open) followed by the state name.

3. **Benchmark Scores** -- Table iterating over all benchmarks: Model, Arena Elo, MMLU, HumanEval, GSM8k, MT-Bench, SWE-bench. Missing values show "-".

4. **Recent Response Latencies** -- Vertical bar chart of the last 20 responses from Socket.io. Bar height is proportional to `latencyBarMax`. Color coding: green (< 500ms), yellow (500-2000ms), red (> 2000ms). Tooltip shows model name and exact latency.

5. **Self-Awareness Insights** -- Divided into five sub-sections:
   - **Self Report:** Pre-formatted code block with the natural-language summary.
   - **Alerts:** Severity-colored cards (red/amber/green left border, matching icon).
   - **Recommendations:** Lightbulb icon + text items.
   - **Auto-Tune Actions:** Tune icon + bold type + reason.
   - **Performance Trends:** Two rows (Latency, Success Rate) with directional "Improving/Degrading" labels, color-coded green/red.

6. **Historical Comparison** -- Three-column grid: This Week stats, Last Week stats, Trend arrows with delta values. Metrics: Total Requests, Success Rate, Avg Latency, Total Cost. Trend arrows are color-coded (green for improvement, red for degradation; note that for latency and cost, lower is better).

---

## 5. Benchmark Data

**File:** `python/api/model_benchmarks.py`

Static benchmark scores for models used by the system. Sources: LMSYS Chatbot Arena, HuggingFace Open LLM Leaderboard, Artificial Analysis, official model cards.

### Currently tracked models

| Model | Arena Elo | MMLU | HumanEval | GSM8k | MT-Bench | SWE-bench |
|-------|-----------|------|-----------|-------|----------|-----------|
| claude-opus-4-5 | 1320 | 89.1 | 84.9 | 95.8 | 9.4 | 49.0 |
| claude-sonnet-4 | 1285 | 87.4 | 92.0 | 96.4 | 9.2 | 77.2 |
| claude-haiku-3.5 | 1180 | 75.2 | 75.0 | 85.0 | 8.1 | -- |
| gpt-5 | 1350 | 92.0 | 95.0 | 97.5 | 9.5 | -- |
| gpt-5.1-codex | 1330 | 90.5 | 96.0 | 96.0 | 9.3 | -- |
| gpt-4.1 | 1290 | 88.7 | 90.2 | 95.0 | 9.1 | -- |
| gpt-4.1-mini | 1220 | 82.0 | 85.0 | 90.0 | 8.5 | -- |
| gpt-4.1-nano | 1150 | 75.0 | 72.0 | 82.0 | 7.8 | -- |
| gemini-3-pro | 1340 | 91.5 | 93.0 | 97.0 | 9.4 | -- |
| gemini-2.5-pro | 1310 | 90.0 | 91.5 | 96.5 | 9.3 | -- |
| gemini-2.5-flash | 1230 | 83.5 | 82.0 | 91.0 | 8.6 | -- |
| deepseek-v3 | 1280 | 87.1 | 82.6 | 89.3 | 8.8 | -- |
| deepseek-r1 | 1295 | 90.8 | 85.0 | 97.3 | 9.0 | -- |
| qwen3-235b | 1270 | 86.5 | 80.0 | 88.0 | 8.7 | -- |
| qwen3-32b | 1200 | 81.0 | 75.0 | 84.0 | 8.2 | -- |
| llama-4-maverick | 1260 | 85.5 | 81.0 | 87.5 | 8.6 | -- |
| llama-4-scout | 1210 | 80.0 | 76.0 | 83.0 | 8.1 | -- |
| grok-4 | 1300 | 88.5 | 87.0 | 94.0 | 9.1 | -- |
| grok-3 | 1260 | 85.0 | 83.0 | 90.0 | 8.7 | -- |
| mistral-large-3 | 1240 | 84.0 | 79.0 | 86.0 | 8.5 | -- |

### Alias table

| Alias | Maps to |
|-------|---------|
| `claude-opus-4-5-20251101` | `claude-opus-4-5` |
| `claude-sonnet-4-20250514` | `claude-sonnet-4` |
| `claude-3-5-haiku-20241022` | `claude-haiku-3.5` |
| `gpt-5.1-codex-mini` | `gpt-4.1-mini` |
| `codex-mini-latest` | `gpt-4.1-mini` |
| `gemini-3-pro-preview` | `gemini-3-pro` |
| `gemini-2.5-pro-preview` | `gemini-2.5-pro` |
| `deepseek-chat` | `deepseek-v3` |
| `deepseek-reasoner` | `deepseek-r1` |

### Model name resolution order

`get_benchmarks_for_model(name)` resolves names in this order:

1. **Exact match** against `BENCHMARKS` dict keys.
2. **Alias match** via the `_ALIASES` dict.
3. **Provider prefix strip** -- if the name contains `/`, the part after the last `/` is tried recursively (e.g., `"anthropic/claude-opus-4-5"` becomes `"claude-opus-4-5"`).
4. **Fuzzy substring match** -- case-insensitive check: does any benchmark key appear in the name, or vice versa.

### Adding a new model

Add an entry to the `BENCHMARKS` dict in `python/api/model_benchmarks.py`:

```python
BENCHMARKS["new-model-name"] = {
    "arena_elo": 1250,
    "mmlu": 85.0,
    "humaneval": 80.0,
    "gsm8k": 90.0,
    "mt_bench": 8.5,
    # "swe_bench": 50.0,  # optional
}
```

If the model has variant names used in API calls, add aliases:

```python
_ALIASES["new-model-name-20260101"] = "new-model-name"
_ALIASES["provider/new-model-name"] = "new-model-name"
```

---

## 6. Cost Tracking

**File:** `python/helpers/cost_tracker.py`

### Price table (per 1M tokens, USD -- updated 2026-01)

| Model | Input | Output |
|-------|-------|--------|
| claude-opus-4-5 | $15.00 | $75.00 |
| claude-sonnet-4 | $3.00 | $15.00 |
| claude-haiku-3.5 | $0.80 | $4.00 |
| gpt-5 | $5.00 | $15.00 |
| gpt-5-mini | $0.40 | $1.60 |
| gpt-4.1 | $2.00 | $8.00 |
| gpt-4.1-mini | $0.40 | $1.60 |
| gpt-4.1-nano | $0.10 | $0.40 |
| gemini-2.5-pro | $1.25 | $10.00 |
| gemini-2.5-flash | $0.15 | $0.60 |
| gemini-3-pro | $2.00 | $12.00 |
| deepseek-v3 | $0.27 | $1.10 |
| deepseek-r1 | $0.55 | $2.19 |
| qwen-3 | $0.30 | $1.20 |
| llama-4-maverick | $0.20 | $0.60 |
| grok-4 | $3.00 | $15.00 |
| mistral-large-3 | $2.00 | $6.00 |

**Default for unknown models:** $1.00/M input, $3.00/M output.

### `estimate_cost()` API

```python
from python.helpers.cost_tracker import estimate_cost

# Single call estimate
cost = estimate_cost("claude-sonnet-4", tokens_in=2048, tokens_out=512)
# Formula: (2048 / 1_000_000) * 3.00 + (512 / 1_000_000) * 15.00
# Result: 0.013824 (rounded to 6 decimal places)
```

**Model name matching:** Exact match first. If no match, case-insensitive substring check against all `COST_TABLE` keys (either direction).

### `get_cost_summary()` API

```python
from python.helpers.cost_tracker import get_cost_summary

# Aggregate from a list of performance entries
summary = get_cost_summary(entries)
# Returns:
# {
#   "total_usd": 1.2345,
#   "by_model": {
#     "claude-sonnet-4": 0.8432,
#     "gpt-4.1-mini": 0.3913
#   },
#   "entry_count": 150
# }
```

If an entry already has a `cost_estimate` field, that value is used. Otherwise, `estimate_cost()` is called with the entry's model, `tokens_in`, and `tokens_out`. The `by_model` dict is sorted by cost (highest first).

---

## 7. Auto-Tune Reference

Auto-tune runs automatically via two paths:

1. **Self-awareness hook** (`python/helpers/self_awareness_hook.py`): Every 50 responses, with a minimum 5-minute cooldown.
2. **Dashboard refresh** (`SelfAwarenessEngine.refresh()`): Called by `GET /metrics_dashboard`, rate-limited to once every 5 minutes.

### What gets adjusted

| Parameter | Component | Trigger | Adjustment | Safety bounds |
|-----------|-----------|---------|------------|---------------|
| `failure_threshold` | CircuitBreaker | Failure pattern with severity `high` (count >= 10) | Decremented by 1 | Min: 2, Max: 10 |
| Routing priority | ModelRouter | Success rate < 80% over last 10+ calls | `routing_deprioritize` advisory action | N/A (advisory) |

### Circuit breaker tuning detail

```python
# From self_awareness.py -> _tune_circuit_breaker()
cb = get_circuit_breaker(f"model:{model_name}")

# Tightening (on high failure patterns):
if cb.failure_threshold > 2:
    cb.failure_threshold = max(2, cb.failure_threshold - 1)

# Relaxing (when called with tighter=False):
if cb.failure_threshold < 10:
    cb.failure_threshold = min(10, cb.failure_threshold + 1)
```

### Adjustment logging

Every adjustment is:

1. Logged to the performance journal as a `PerformanceEntry` with `task_type="auto_tune"` and `task_description` containing the type and reason.
2. Appended to `SelfAwarenessEngine._auto_tune_history` (capped at 50 entries).
3. Stored in Memory via `store_performance_insight()` (by the hook's background thread).

### Hook configuration constants

| Constant | Value | Description |
|----------|-------|-------------|
| `_TUNE_EVERY_N` | 50 | Auto-tune triggers after every 50th response |
| `_MIN_TUNE_INTERVAL` | 300 | Minimum 5 minutes (300 seconds) between auto-tune cycles |

### Hook execution flow

```python
# Called after each model response:
on_response_complete(model="claude-sonnet-4", latency_ms=420, success=True)

# Internal logic:
# 1. Increment _CALL_COUNT (thread-safe)
# 2. If _CALL_COUNT % 50 == 0 AND time since last tune > 300s:
#    3. Spawn daemon thread -> _run_auto_tune()
#    4. _run_auto_tune() creates new event loop:
#       a. SelfAwarenessEngine().auto_tune()
#       b. engine.generate_self_report()
#       c. store_performance_insight(report)
```

### Inspecting hook state

```python
from python.helpers.self_awareness_hook import get_stats

stats = get_stats()
# Returns:
# {
#   "total_calls": 347,
#   "tune_every_n": 50,
#   "last_tune": 1738281300.0,
#   "min_tune_interval": 300
# }
```

### Disabling auto-tune

To prevent auto-tune from running:

- Set `_TUNE_EVERY_N` to a very large value (e.g., `999999999`).
- Or set `SelfAwarenessEngine._analysis_interval_s` to a very high value to prevent `refresh()` from running.
- Or simply do not call `GET /metrics_dashboard` and do not wire the hook.

---

## 8. Quality Scoring

**File:** `webui/components/chat/feedback/quality-score.html`

Each assistant message displays a thumbs-up / thumbs-down widget below the response.

### How it works

1. The widget is an Alpine.js component with local state: `scored` (boolean) and `score` (null, 0, or 1).
2. On click, it traverses the DOM to find the nearest parent element with a `data-msg-id` attribute.
3. Calls `$store.modelPerformance.submitFeedback(msgId, score)` where `score` is `1` (thumb up) or `0` (thumb down).
4. The store sends `POST /api/performance/feedback` with body `{ "msg_id": msgId, "score": score }`.
5. The buttons are replaced with a "Feedback recorded" confirmation (fade-in transition).

### Data flow

```
User clicks thumb up
    |
    v
quality-score.html -> $store.modelPerformance.submitFeedback(msgId, 1)
    |
    v
POST /api/performance/feedback { msg_id, score }
    |
    v
Backend updates quality_score field in the performance journal entry
    |
    v
SelfAwarenessEngine reads quality_score during analysis
    |
    v
Insights and recommendations reflect quality trends
```

### Visual states

- **Before feedback:** Two semi-transparent buttons (thumb_up, thumb_down) at 45% opacity. On hover, thumb_up turns green (`#22c55e`), thumb_down turns red (`#e40138`).
- **After feedback:** Buttons replaced by the selected icon (green or red) + italic "Feedback recorded" label.

---

## 9. Performance Alerts

**File:** `webui/components/modals/performance/performance-alerts.html`

The alert overlay is a fixed-position container at the top-right corner of the viewport (`z-index: 9999`, max-width 380px).

### Alert lifecycle

1. `SelfAwarenessEngine.refresh()` populates `_alerts` from detected failure patterns with severity `medium` or `high`.
2. `GET /metrics_dashboard` returns alerts in `insights.alerts`.
3. The frontend component polls `$store.modelPerformance.insights.alerts` every 5 seconds (`setInterval`).
4. New alerts (not matching any existing `_uid`) are added with `visible: true`.
5. Each toast auto-dismisses after **10 seconds** via `setTimeout`.
6. Users can manually dismiss by clicking the X button.
7. Dismissed toasts are garbage-collected after **15 seconds**.

### Toast structure

Each toast contains:

- **Icon:** Material Symbols `error` (for critical/high) or `warning` (for medium/low).
- **Title:** `alert.title` or default "Performance Alert".
- **Message:** `alert.message` (e.g., "gpt-5-mini: timeout (12x)").
- **Dismiss button:** X icon in top-right corner.

### Severity levels and styling

| Severity | CSS class | Left border | Background | Icon color |
|----------|-----------|------------|------------|------------|
| `critical` | `perf-toast-critical` | 4px `#e40138` (red) | Red 12% opacity | `#ff6b8a` |
| `high` | `perf-toast-high` | 4px `#e40138` (red) | Red 12% opacity | `#ff6b8a` |
| `medium` | `perf-toast-medium` | 4px `#f5a623` (amber) | Amber 12% opacity | `#f5c96a` |
| `warning` | `perf-toast-warning` | 4px `#f5a623` (amber) | Amber 12% opacity | `#f5c96a` |
| `low` | `perf-toast-low` | 4px `#22c55e` (green) | Green 12% opacity | `#6dd99a` |
| `info` | `perf-toast-info` | 4px `#22c55e` (green) | Green 12% opacity | `#6dd99a` |

### Transitions

- **Enter:** Slide in from right, 300ms ease (`translateX(20px)` to `translateX(0)`), opacity 0 to 1.
- **Leave:** Slide out to right, 300ms ease (`translateX(0)` to `translateX(20px)`), opacity 1 to 0.

---

## 10. Context Metrics

**File:** `python/helpers/context_metrics.py`

`ContextMetrics` is a thread-safe singleton (via `__new__` with lock) that tracks per-conversation performance in memory.

### Recording a metric

```python
from python.helpers.context_metrics import get_context_metrics

cm = get_context_metrics()
cm.record(
    context_id="ctx_abc123",
    model="claude-sonnet-4",
    latency_ms=1400,
    tokens_in=2048,
    tokens_out=512,
    success=True,
    cost=0.0138
)
```

### Per-context data structure (internal)

```python
{
    "created": 1738281600.0,        # time.time() of first record
    "requests": 12,
    "successes": 10,
    "failures": 2,
    "total_latency_ms": 16200.0,
    "total_tokens_in": 24576,
    "total_tokens_out": 6144,
    "total_cost": 0.1656,
    "models_used": {"claude-sonnet-4", "gpt-4.1-mini"},  # set
    "last_activity": 1738285200.0,
}
```

### Querying

```python
# Stats for one context
stats = cm.get_context_stats("ctx_abc123")
# Returns:
# {
#   "context_id": "ctx_abc123",
#   "requests": 12,
#   "success_rate": 0.833,
#   "avg_latency_ms": 1350.0,
#   "total_tokens": 30720,
#   "total_cost": 0.1656,
#   "models_used": ["claude-sonnet-4", "gpt-4.1-mini"],
#   "duration_s": 3600.0,
#   "last_activity": 1738285200.0,
# }

# Stats for all active contexts
all_stats = cm.get_all_stats()  # list of dicts
```

### Cleanup

```python
# Remove contexts with no activity in the last 24 hours (default)
cm.cleanup(max_age_hours=24)

# More aggressive cleanup
cm.cleanup(max_age_hours=1)
```

Context data is held in memory only (not persisted to disk). It provides per-conversation cost and token distribution during a single server session. Data is lost on server restart.

---

## 11. Troubleshooting

### Empty dashboard

**Symptom:** The performance dashboard loads but shows zeros, empty tables, and "No models registered yet."

| Cause | Fix |
|-------|-----|
| No model calls have been made | Send a few messages first. The journal needs at least one entry. |
| `/metrics_dashboard` returns 401 | The endpoint requires authentication. Ensure you are logged in to the web UI. |
| Backend subsystem import failures | Check server logs for messages like `ModelRouter unavailable`, `CircuitBreaker registry unavailable`. These indicate a missing dependency or import error. Restart the server after fixing. |
| `logs/` directory does not exist | The `PerformanceLog` creates the directory on init, but check for permission issues. |

### Stale metrics

**Symptom:** Dashboard numbers do not update despite active conversations.

| Cause | Fix |
|-------|-----|
| Poll timer not running | The store only polls while the performance tab is open. Close and reopen the tab to restart the 15-second poll timer. |
| Self-awareness cache TTL | The engine caches insights for 5 minutes (`_analysis_interval_s = 300`). This is by design to reduce overhead. Wait for the cache to expire, or restart the server. |
| JSONL write failures | Check that `logs/` is writable. Look for `"Failed to write performance entry"` in server logs. |
| Frontend not receiving Socket.io events | Verify that `addResponseMetric()` is wired in `webui/index.js`. Check browser console for Socket.io connection errors. |

### Auto-tune not firing

**Symptom:** The auto-tune history section in the dashboard remains empty.

| Cause | Fix |
|-------|-----|
| Not enough calls | Auto-tune triggers every 50 responses. Check `get_stats()` from the hook module to see current call count. |
| No failure patterns | Auto-tune only acts when it finds failure patterns with severity `high` (count >= 10) or models with < 80% success rate over 10+ calls. Healthy systems produce no adjustments. |
| Hook not wired | Verify that `on_response_complete()` from `self_awareness_hook.py` is called in the post-response pipeline. Check `hooks.py` or wherever the unified call chain invokes callbacks. |
| Background thread silently failing | The auto-tune daemon thread catches all exceptions with `pass`. Add temporary logging inside `_run_auto_tune()` to diagnose. |
| Cooldown not expired | Minimum 5 minutes between auto-tune cycles. Check `get_stats()["last_tune"]`. |

### Feedback not recording

**Symptom:** Clicking thumbs up/down shows "Feedback recorded" but no impact appears in the journal.

| Cause | Fix |
|-------|-----|
| Missing `data-msg-id` attribute | The quality-score widget traverses the DOM for the nearest parent with `data-msg-id`. If the message container lacks this attribute, `msgId` is `undefined` and the POST is silently skipped. |
| `/api/performance/feedback` not registered | Verify the feedback API route exists in the server's API handler registry. |
| `submitFeedback` not called | Check browser console for errors. The optional chaining (`$store.modelPerformance?.submitFeedback?.()`) means the call silently does nothing if the store is not loaded. |

### Log rotation not working

**Symptom:** `performance_journal.jsonl` grows beyond 50 MB.

| Cause | Fix |
|-------|-----|
| File permission issues | Rotation renames the file. Ensure the process has write and rename permissions in `logs/`. |
| No new writes | Rotation only checks size during `log()` calls. If the log is large but dormant, call `plog.rotate()` manually. |
| Rename collision | If a rotated file with the same timestamp already exists, the rename will fail. Check for duplicate files in `logs/`. |

### Missing benchmarks for a model

**Symptom:** A model appears in the Live Model Stats table but has no benchmark data.

| Cause | Fix |
|-------|-----|
| Model name not in `BENCHMARKS` dict | Add the model and its scores to `python/api/model_benchmarks.py`. |
| Name variant not matched | The fuzzy matching may miss unusual name formats. Add an explicit entry to `_ALIASES`. |
| Provider prefix not stripped | Names like `some-provider/model-name` are handled by recursive stripping, but deeply nested prefixes (`a/b/model`) only strip the last segment. Add an alias for the full name. |
