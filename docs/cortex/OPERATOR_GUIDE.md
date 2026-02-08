# Cortex Operator Guide

This guide helps supervisors operate Cortex dashboards and manage costs.

---

## Reading Cortex Dashboards

Use the dashboard endpoints to review health, costs, and model performance.

```bash
curl http://localhost:9009/v1/cortex/dashboard
curl "http://localhost:9009/v1/cortex/pyramids?page=1&per_page=10"
curl "http://localhost:9009/v1/cortex/models?sort_by=compliance"
curl "http://localhost:9009/v1/cortex/costs?days=7&group_by=rank"
```

If authentication is enabled (`AUTH_LOGIN` set), include an API key:

```bash
curl -H "Authorization: Bearer $CORTEX_API_KEY" http://localhost:9009/v1/cortex/dashboard
```

You can also filter by time range using `start` and `end` (ISO 8601 or epoch):

```bash
curl "http://localhost:9009/v1/cortex/costs?start=2026-02-01T00:00:00Z&end=2026-02-08T00:00:00Z&group_by=rank"
```

---

## Setting Pyramid Budgets

Set daily budget for a pyramid using the Cost Tracker.

```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()
tracker.set_pyramid_budget("my_pyramid", 35.0)  # $35/day
```

Budget alerts are logged when thresholds are crossed:

- Warning at 90% of budget
- Critical at 100% of budget

---

## Interpreting Budget Alerts

Budget alerts are emitted via logging. Use your log aggregation to capture:

- `⚠️ BUDGET ALERT` when 90% is reached
- `🚨 BUDGET EXCEEDED` when 100% is reached

If a pyramid is over budget, consider reducing expensive model usage or tightening routing rules for high ranks.

---

## Troubleshooting

**High costs**

1. Review rank breakdown via `group_by=rank`.
2. Check model leaderboard for high-cost models.
3. Confirm Router tier mapping aligns with agent ranks.
4. Use `start`/`end` to isolate spikes by time window.

**Low success rates**

1. Inspect registry compliance for the affected models.
2. Verify Provider Health is not marking providers unhealthy.
3. Confirm Format Booster and Translator are enabled and loading.

**Missing costs**

1. Verify LiteLLM usage is captured in `models.py`.
2. Confirm `python/helpers/cortex/monitor.py` is recording usage.
3. Check that `data/cortex_costs.json` is being created.
