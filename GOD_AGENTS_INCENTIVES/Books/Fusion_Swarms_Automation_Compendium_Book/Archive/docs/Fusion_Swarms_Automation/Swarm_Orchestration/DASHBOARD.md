# Swarm Dashboard

WebUI dashboard for monitoring and controlling swarm orchestration.

## Access

**Navigation:** Sidebar > Automation > Swarms
**Page ID:** `swarms`
**Icon:** `hive` (Material Symbols)

## Files

| File | Purpose |
|------|---------|
| `webui/components/swarms/swarms-dashboard.html` | Dashboard HTML (Alpine.js template) |
| `webui/components/swarms/swarms-store.js` | Alpine.js store (state, API calls, computed props) |

## Dashboard Layout

### Stats Bar

Four stat cards at the top:

| Stat | Source |
|------|--------|
| Active Executions | `executions.filter(e => e.status === "executing").length` |
| Completed | `executions.filter(e => e.status === "completed").length` |
| Failed | `executions.filter(e => e.status === "failed").length` |
| Workers Online | Count of workers where `w.available === true` |

### New Plan Form

Input area with:
- Task description textarea
- Priority selector (low / medium / high / critical)
- "Create Plan" button -> calls `POST /swarms/v1/plans`

### Tabs

Three tabs below the form:

#### Executions Tab

List of all executions, most recent first. Each row shows:
- Status badge (color-coded)
- Task description (truncated)
- Execution ID
- Timestamp

Clicking an execution opens the **Execution Detail** panel showing:
- Step-by-step progress with status icons
- Worker type badges (color-coded per worker)
- Error messages for failed steps
- Execution logs

#### Plans Tab

List of all plans. Each shows:
- Task description
- Priority badge
- Number of steps
- Status

Actions per plan:
- **Execute** -> calls `POST /swarms/v1/plans/{id}/execute`
- **Delete** -> calls `DELETE /swarms/v1/plans/{id}`

#### Workers Tab

Two sections:

**Core Workers:**
- Claude (builtin) - always available
- Ollama (local) - shows model list or error
- Gemini (CLI) - shows available models
- OpenCode (CLI) - shows available models

**LLM Providers:**
Grid of all 30+ providers. Each card shows:
- Provider name with color-coded badge
- Available/Unavailable status
- API key status indicator
- Model count

## Store (`swarms-store.js`)

### State

```javascript
{
  plans: [],           // SwarmPlan objects from API
  executions: [],      // SwarmExecution objects from API
  workers: {},         // Worker availability map
  activeTab: "executions",
  loading: true,
  error: null,
  newTask: "",         // New plan form input
  newPriority: "medium",
  creatingPlan: false,
  executingPlan: false,
  selectedPlan: null,
  selectedExecution: null,
}
```

### Computed Properties

| Property | Description |
|----------|-------------|
| `activeCount` | Executions with status "executing" |
| `completedCount` | Executions with status "completed" |
| `failedCount` | Executions with status "failed" |
| `totalWorkers` | Workers where `available === true` |
| `coreWorkers` | claude, ollama, gemini, opencode entries |
| `providerWorkers` | All non-core worker entries |
| `configuredProviderCount` | Providers with API key set |

### Methods

| Method | Description |
|--------|-------------|
| `refresh()` | Fetches plans, executions, workers from API |
| `createPlan()` | POST new plan, adds to list |
| `executePlan(id)` | POST execute, adds execution to list |
| `cancelExecution(id)` | POST cancel |
| `deletePlan(id)` | DELETE plan |
| `stepStatusIcon(status)` | Returns Material icon name |
| `stepStatusColor(status)` | Returns CSS color |
| `workerBadgeColor(type)` | Returns hex color per worker/provider |

### Real-Time Updates

The store listens for `swarm_update` SocketIO events:

```javascript
window._io.on("swarm_update", (data) => {
    // Update or insert execution in the list
});
```

Auto-refresh every 10 seconds as fallback.

## Wiring into the App

### Files Modified

| File | Change |
|------|--------|
| `webui/index.html` | Added `<template x-if>` for swarms page with `<x-component>` |
| `webui/js/dashboard-nav-store.js` | Added `swarms` to `pages` dict and `getComponentPath` map |
| `webui/components/sidebar/dashboard-nav.html` | Added Swarms nav item in Automation group |
| `python/api/socket_io.py` | Added `join_swarm` / `leave_swarm` event handlers |

## Theme

Uses the Desktop Pro Theme CSS variables (`--dp-*`). Key classes:
- `dp-app` - Root container
- `dp-header` - Page header
- `dp-stats-grid` - Stats bar grid
- `dp-stat-card` - Individual stat card
- `dp-card` - Content cards
- `dp-tabs` - Tab bar
- `dp-table` - Data tables
