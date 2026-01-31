# Self-Awareness & Metrics Dashboard

## Architecture Overview

The self-awareness system creates a feedback loop where the agent monitors its own performance, detects patterns, and autonomously adjusts behavior.

```
unified_call() ──> PerformanceLog (JSONL)
      │                    │
      │                    ▼
      │            SelfAwarenessEngine
      │                    │
      │         ┌──────────┼──────────┐
      │         ▼          ▼          ▼
      │    Pattern     Auto-Tune   Self-Report
      │    Detection   (CB, Router) (Memory)
      │         │          │          │
      ▼         ▼          ▼          ▼
ModelRouter  CircuitBreaker  AgentRouter  Memory System
      │
      ▼
GET /metrics_dashboard ──> Frontend Dashboard
      │
      ▼
Socket.io (log_update + model_metrics) ──> Real-time UI
```

## Performance Journal

### Location
`logs/performance_journal.jsonl`

### Entry Format
Each line is a JSON object:
```json
{
  "timestamp": "2026-01-31T12:00:00+00:00",
  "model": "claude-sonnet-4",
  "provider": "anthropic",
  "task_type": "chat",
  "task_description": "",
  "latency_ms": 420.5,
  "tokens_in": 1200,
  "tokens_out": 350,
  "cost_estimate": 0.003,
  "success": true,
  "error_type": "",
  "quality_score": -1.0,
  "circuit_state": "",
  "retry_count": 0,
  "fallback_used": false,
  "context_id": ""
}
```

### Fields
| Field | Type | Description |
|-------|------|-------------|
| timestamp | ISO 8601 | When the call was made |
| model | string | Model name |
| provider | string | Provider name |
| task_type | string | "chat", "tool_call", "verification", "routing", "auto_tune" |
| latency_ms | float | Round-trip time |
| tokens_in/out | int | Token counts |
| cost_estimate | float | Estimated cost in USD |
| success | bool | Whether the call succeeded |
| error_type | string | Exception class name if failed |
| quality_score | float | -1 (not assessed) or 0-1 |
| circuit_state | string | Circuit breaker state at call time |
| retry_count | int | Number of retries needed |
| fallback_used | bool | Whether a fallback model was used |
| context_id | string | Agent context for correlation |

### Query API
```python
from python.helpers.performance_log import get_performance_log

plog = get_performance_log()
plog.query(last_n=100, model="claude-sonnet-4", success=True)
plog.get_summary(hours=24)
plog.get_model_report("claude-sonnet-4")
plog.get_failure_patterns(last_n=200)
plog.get_improvement_trends()
```

### Rotation
- Max size: 50 MB
- On rotation, the current file is renamed with a timestamp suffix
- Old files are preserved in `logs/`

## Self-Awareness Engine

### Pattern Detection
The engine runs every 5 minutes (configurable) and detects:
- **Failure clustering**: Groups errors by model, type, and task type
- **Latency regression**: Compares recent vs older performance
- **Cost waste**: Identifies expensive models used for simple tasks
- **Retry waste**: Flags excessive retries before circuit opens

### Auto-Tune
Based on patterns, the engine adjusts:
1. **Circuit breaker thresholds** — tighter for consistently failing models
2. **Model routing** — deprioritize models with low success rates

All adjustments are logged to the performance journal with `task_type: "auto_tune"`.

### Self-Report
Natural language summary generated from performance data:
```
Session Performance Summary (last 24h):
- 847 total model calls, 97.2% success rate
- Average latency: 380ms
- Estimated cost: $2.47
- Latency trend: improving (-12.3%)
- Models active: claude-sonnet-4, claude-haiku-3.5
```

## Metrics Dashboard

### API Endpoint
`GET /metrics_dashboard` — returns aggregated JSON:
```json
{
  "models": [...],           // ModelRouter.list_models()
  "circuit_breakers": [...], // CB registry stats
  "agent_bus": {...},        // Bus stats
  "agent_router": {...},     // Router cache stats
  "route_cache": {...},      // Model router cache
  "benchmarks": {...},       // Static benchmark scores
  "performance_summary": {...}, // 24h summary
  "performance_trends": {...},  // Improvement trends
  "performance_entry_count": 0, // Total log entries
  "insights": {...},         // Self-awareness insights
  "self_report": "..."       // Natural language report
}
```

### Frontend Store
`webui/components/modals/performance/performance-store.js`
- Alpine.js store named `modelPerformance`
- Polls `/metrics_dashboard` every 15 seconds when the modal is open
- Receives per-response metrics via Socket.io `log_update` events

### Socket.io Integration
Response-type `log_update` events include a `model_metrics` field:
```json
{
  "model": "claude-sonnet-4",
  "provider": "claude",
  "avg_latency_ms": 420.5,
  "error_rate": 0.02,
  "total_requests": 150
}
```
Wired in `webui/index.js` to feed `modelPerformance.addResponseMetric()`.

## Benchmark Data

### Source References
- [LMSYS Chatbot Arena](https://chat.lmsys.org/) — Arena Elo
- [HuggingFace Open LLM Leaderboard](https://huggingface.co/spaces/open-llm-leaderboard/open_llm_leaderboard) — MMLU, GSM8k
- [Artificial Analysis](https://artificialanalysis.ai/) — Speed benchmarks
- Official model cards from Anthropic, OpenAI, Google, etc.

### Adding New Models
Edit `python/api/model_benchmarks.py`:
```python
BENCHMARKS["new-model-name"] = {
    "arena_elo": 1250,
    "mmlu": 85.0,
    "humaneval": 80.0,
    "gsm8k": 90.0,
    "mt_bench": 8.5,
}
```

Add aliases for variant names:
```python
_ALIASES["new-model-variant"] = "new-model-name"
```

## Auto-Tune Reference

### Parameters Adjusted
| Parameter | Component | Safety Bounds |
|-----------|-----------|---------------|
| failure_threshold | CircuitBreaker | min 2, max 10 |
| routing priority | ModelRouter | Deprioritize only, no disabling |

### Override
Auto-tune runs only when `SelfAwarenessEngine.refresh()` is called (via the dashboard endpoint or explicit invocation). To disable:
- Don't call the `/metrics_dashboard` endpoint
- Or set `_analysis_interval_s` to a very high value

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Empty dashboard | Check that `logs/` directory exists and is writable |
| Stale metrics | Verify the dashboard modal polls are reaching the backend |
| No self-report | Need 20+ logged entries for meaningful analysis |
| Auto-tune not firing | Need 10+ failures from a single model to trigger |
| Missing benchmarks | Check model name matches or add an alias |

## File Map

| File | Purpose |
|------|---------|
| `python/api/model_benchmarks.py` | Static benchmark data |
| `python/api/metrics_dashboard.py` | Unified GET endpoint |
| `python/helpers/performance_log.py` | JSONL performance journal |
| `python/helpers/self_awareness.py` | Pattern detection + auto-tune |
| `webui/components/modals/performance/performance-store.js` | Alpine store |
| `webui/components/modals/performance/performance-dashboard.html` | Dashboard UI |
| `models.py` | Instrumented unified_call() |
| `python/helpers/log.py` | Enriched Socket.io events |
| `python/helpers/model_router.py` | Added get_cache_stats() |
| `webui/components/sidebar/right-sidebar.html` | Performance button |
| `webui/index.js` | Socket.io model_metrics wiring |
