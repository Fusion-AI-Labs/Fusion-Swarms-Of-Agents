# Cortex Developer Guide

This guide explains how to integrate with Cortex components and extend routing and cost tracking.

---

## Using the Router

```python
from python.helpers.cortex.router import CortexRouter, RoutingContext

router = CortexRouter()
context = RoutingContext(
    agent_rank=2,  # R2 agent
    pyramid_id="my_pyramid",
    cost_budget=0.01,  # Optional override
)

selection = router.route(context)
print(selection.model_name)
print(selection.confidence)
print(selection.fallback_model)
```

Selection metadata is also stored in `agent.data` by the Router extension hook:
- `cortex_selected_model`
- `cortex_confidence`
- `cortex_fallback`
- `cortex_tier`
- `cortex_estimated_cost`

---

## Recording Costs

```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()

cost = tracker.record_call(
    model_name="ollama/kimi-k2.5:cloud",
    agent_number=0,
    agent_rank=2,
    input_tokens=1000,
    output_tokens=500,
    call_duration_ms=1200,
    success=True,
    pyramid_id="my_pyramid",
)

print(f"Cost: ${cost:.6f}")
```

### Budget Alerts

```python
tracker.set_pyramid_budget("my_pyramid", 35.0)
# Alerts logged at 90% (warning) and 100% (critical)
```

---

## Provider Health Integration

```python
from python.helpers.cortex.provider_health import ProviderHealthMonitor

monitor = ProviderHealthMonitor.get_instance()
monitor.record_call("anthropic", success=True, latency_ms=350)

if monitor.is_healthy("anthropic"):
    pass
```

---

## Creating Custom Extensions

Extensions live under `python/extensions/<hook_point>/` and run in file name order.

```python
from python.helpers.extension import Extension

class Extension99Example(Extension):
    async def execute(self, loop_data=None, **kwargs):
        agent = kwargs.get("agent")
        if not agent or agent.number != 0:
            return
        agent.set_data("custom_flag", True)
```

Use `_NN_` filename prefixes to control ordering.

---

## Integration Patterns

- Use Router results stored in `agent.data` to drive model selection.
- Use Cost Tracker to enforce budgets per pyramid.
- Use Provider Health to avoid unhealthy providers.
- Keep extensions fail-safe with `try/except` to avoid blocking the agent loop.

## Dashboard API Usage

The Cortex Dashboard API is available under `/v1/cortex/*`. If `AUTH_LOGIN`
is configured, requests must carry a session cookie or API key.

```bash
curl -H "Authorization: Bearer $CORTEX_API_KEY" \
  "http://localhost:9009/v1/cortex/costs?days=7&group_by=rank"
```

Time windows can be specified with `start`/`end` (ISO 8601 or epoch seconds):

```bash
curl "http://localhost:9009/v1/cortex/pyramids?start=2026-02-01T00:00:00Z&end=2026-02-08T00:00:00Z"
```
