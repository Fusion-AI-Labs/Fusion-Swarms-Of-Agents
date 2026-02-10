# Cortex Dashboard API Reference

**Version:** 1.0
**Base URL:** `http://localhost:9009`
**Authentication:** Required when `AUTH_LOGIN` is configured. Uses WebUI session auth or API keys via `CORTEX_API_KEYS` (comma-separated). Send `Authorization: Bearer <key>` or `X-API-Key: <key>`.

---

## GET `/v1/cortex/dashboard`

Get overall Cortex health and statistics.

**Query Parameters:** None

**Response Fields**

| Field | Type | Description |
| --- | --- | --- |
| `overall_health` | float | Average compliance across registry profiles (0-100). |
| `total_calls` | int | Total calls recorded since UTC midnight. |
| `total_calls_today` | int | Total calls recorded since UTC midnight. |
| `total_cost` | float | Total cost in USD since UTC midnight. |
| `total_cost_today` | float | Total cost in USD since UTC midnight. |
| `average_cost_per_call` | float | Average cost per call in USD. |
| `avg_latency_ms` | float | Average call latency in milliseconds. |
| `average_latency_ms` | float | Alias for `avg_latency_ms`. |
| `success_rate` | float | Average compliance across registry profiles (0-1). |
| `timestamp` | string | ISO 8601 timestamp (UTC). |
| `period_start` | string | ISO 8601 UTC timestamp for the summary window. |
| `period_end` | string | ISO 8601 UTC timestamp for the summary window. |

**Example**

```bash
curl http://localhost:9009/v1/cortex/dashboard
```

---

## GET `/v1/cortex/pyramids`

Get per-pyramid statistics with pagination.

**Query Parameters**

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `days` | int | 1 | Number of days to include. |
| `start` | string | — | Optional ISO 8601 or epoch seconds (overrides `days`). |
| `end` | string | — | Optional ISO 8601 or epoch seconds (overrides `days`). |
| `page` | int | 1 | Page number. |
| `per_page` | int | 10 | Items per page. |

**Response Fields**

| Field | Type | Description |
| --- | --- | --- |
| `pyramids` | array | List of pyramid objects. |
| `total_pyramids` | int | Total pyramid IDs found in cost entries. |
| `page` | int | Page number returned. |
| `per_page` | int | Items per page returned. |
| `period_days` | int | Number of days included. |
| `period_start` | string | ISO 8601 UTC timestamp for the summary window. |
| `period_end` | string | ISO 8601 UTC timestamp for the summary window. |

**Pyramid Object Fields**

| Field | Type | Description |
| --- | --- | --- |
| `pyramid_id` | string | Pyramid identifier. |
| `total_cost` | float | Total cost in USD for the period. |
| `total_cost_today` | float | Total cost in USD over the last day. |
| `agent_count` | int | Unique agent count for the pyramid. |
| `calls_today` | int | Count of recorded calls for the pyramid. |
| `model_usage` | object | Mapping of model name to call count. |
| `avg_latency_ms` | float | Average latency for calls in this pyramid. |

**Example**

```bash
curl "http://localhost:9009/v1/cortex/pyramids?page=1&per_page=5"
```

---

## GET `/v1/cortex/models`

Get model performance leaderboard.

**Query Parameters**

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `sort_by` | string | `compliance` | Sort by `compliance`, `cost`, `cost_efficiency`, or `latency`. |

**Response Fields**

| Field | Type | Description |
| --- | --- | --- |
| `models` | array | List of model objects. |

**Model Object Fields**

| Field | Type | Description |
| --- | --- | --- |
| `model_name` | string | Model identifier. |
| `tier` | string | Registry tier (`translated`, `assisted`, `native`, `hopeless`). |
| `compliance_rate` | float | Format compliance (0-1). |
| `average_cost` | float | Average cost in USD. |
| `total_calls` | int | Total attempts recorded. |
| `avg_latency_ms` | float | Average latency in milliseconds (from tracker or provider health). |
| `p95_latency_ms` | float | P95 latency in milliseconds (from tracker or provider health). |

**Notes**

`sort_by=latency` uses average latency; if no latency data exists, it falls back to 0.0 values.

**Example**

```bash
curl "http://localhost:9009/v1/cortex/models?sort_by=compliance"
```

---

## GET `/v1/cortex/costs`

Get cost breakdown by rank, model, or pyramid.

**Query Parameters**

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `days` | int | 1 | Number of days to include in totals. |
| `start` | string | — | Optional ISO 8601 or epoch seconds (overrides `days`). |
| `end` | string | — | Optional ISO 8601 or epoch seconds (overrides `days`). |
| `group_by` | string | `rank` | Group by `rank`, `model`, or `pyramid`. |

**Response Fields**

| Field | Type | Description |
| --- | --- | --- |
| `breakdown` | object | Mapping of group to cost in USD. |
| `total_cost` | float | Total cost in USD for the requested period. |
| `period_days` | int | Number of days used for the summary. |
| `period_start` | string | ISO 8601 UTC timestamp for the summary window. |
| `period_end` | string | ISO 8601 UTC timestamp for the summary window. |
| `daily_totals` | object | Mapping of date string to total cost. |
| `weekly_total` | float | Total cost for last 7 days. |
| `monthly_total` | float | Total cost for last 30 days. |

**Notes**

All groupings respect the requested time window (via `days` or `start`/`end`).

**Example**

```bash
curl "http://localhost:9009/v1/cortex/costs?days=7&group_by=rank"
```
