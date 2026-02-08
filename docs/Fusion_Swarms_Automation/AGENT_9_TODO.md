# AGENT 9 TODO: DOCUMENTATION

**Your Role:** Documentation Specialist
**Component:** Documentation Updates
**Priority:** 🟠 HIGH
**Total Tasks:** 5
**Estimated Time:** 12 hours
**Dependencies:** ALL agents (1-8) must complete P0 tasks first

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 10
3. ✅ CORTEX_HANDOFF.md
4. ✅ CORTEX_TODO.md - Documentation section
5. ✅ GOD Agents Handbook Chapter 13 (current state)
6. ✅ Project CLAUDE.md

---

## 🎯 YOUR MISSION

Update ALL documentation to reflect Phase 1 components:
- GOD Agents Handbook Chapter 13 (add new components)
- API Reference (document all endpoints)
- Operator Guide (how to use Cortex)
- Developer Guide (how to extend Cortex)
- Code Docstrings (all public APIs)

**Why:** Without docs, no one knows how to use or maintain Cortex.

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Start before all P0 tasks complete (Agents 1-8)
- ❌ Document features that don't exist
- ❌ Leave code undocumented

### DO:
- ✅ Wait for implementations to be complete
- ✅ Verify all examples work
- ✅ Use NumPy docstring style
- ✅ Include usage examples

---

## 📋 YOUR TASKS

### TASK 9.1: DOC-001 - Update GOD Agents Handbook Chapter 13 (3 hours) 🟠 P1

**WAIT:** All P0 tasks from Agents 1-8 must be complete

**File to modify:** `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md`

**What to add:**

1. **Find Chapter 13** (search for "Chapter 13: Model Cortex")

2. **Add new sections:**

```markdown
### 13.14 Component 6: Cortex Router

**Purpose:** Central model selection engine

**Location:** `python/helpers/cortex/router.py`

**Key Classes:**
- `CortexRouter`: Main routing class
- `ModelSelection`: Routing result
- `RoutingContext`: Routing input

**How it works:**
1. Receives agent rank (R0-R5)
2. Maps rank to tier (translated/assisted/native)
3. Gets candidates from Registry
4. Scores candidates by confidence
5. Selects best model + fallback

**Usage:**
```python
from python.helpers.cortex.router import CortexRouter, RoutingContext

router = CortexRouter()
context = RoutingContext(agent_rank=0)  # R0 agent
selection = router.route(context)

print(f"Selected: {selection.model_name}")
print(f"Confidence: {selection.confidence}%")
print(f"Fallback: {selection.fallback_model}")
```

**Performance:** <50ms p99 routing latency

---

### 13.15 Component 7: Cost Tracker

**Purpose:** Real-time cost tracking and budget enforcement

**Location:** `python/helpers/cortex/cost_tracker.py`

**Key Features:**
- Token-level cost tracking
- Budget alerts (90%, 100%)
- Per-pyramid, per-rank, per-model aggregation
- Lazy persistence to `data/cortex_costs.json`

**Usage:**
```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()

# Set budget
tracker.set_pyramid_budget("prod_pyramid", 35.0)  # $35/day

# Get costs
cost_today = tracker.get_pyramid_cost("prod_pyramid", days=1)
print(f"Spent today: ${cost_today:.2f}")
```

**Budget Alerts:**
- ⚠️ WARNING at 90% of budget
- 🚨 CRITICAL at 100% of budget

---

### 13.16 Component 13: Provider Health Monitor

**Purpose:** Track provider API health and enable failover

**Location:** `python/helpers/cortex/provider_health.py`

**Key Metrics:**
- Latency (rolling average, p99)
- Error rate (last 100 calls)
- Health score (0-100)

**Usage:**
```python
from python.helpers.cortex.provider_health import ProviderHealthMonitor

monitor = ProviderHealthMonitor.get_instance()

# Check if provider is healthy
if monitor.is_healthy("ollama"):
    # Use this provider
    pass

# Get health score
score = monitor.get_health_score("anthropic")
print(f"Health: {score}/100")
```

---

### 13.17 Component 14: Dashboard API

**Purpose:** REST API for Cortex dashboards

**Location:** `python/api/cortex_dashboard_v1.py`

**Endpoints:**
- `GET /v1/cortex/dashboard` - Overall health & stats
- `GET /v1/cortex/pyramids` - Per-pyramid breakdown
- `GET /v1/cortex/models` - Model leaderboard
- `GET /v1/cortex/costs` - Cost breakdown

**Example:**
```bash
# Get overall dashboard
curl http://localhost:9009/v1/cortex/dashboard

# Get pyramid stats
curl http://localhost:9009/v1/cortex/pyramids?page=1&per_page=10

# Get model leaderboard
curl http://localhost:9009/v1/cortex/models?sort_by=compliance

# Get cost breakdown by rank
curl http://localhost:9009/v1/cortex/costs?days=7&group_by=rank
```

---

### 13.18 Extension Hooks

**Hook _67_: Router Selection**
- **Location:** `python/extensions/message_loop_prompts_before/_67_cortex_router.py`
- **Purpose:** Select model before each agent call
- **Data stored:** `agent.data["cortex_selected_model"]`

**Hook _69_: Budget Check**
- **Location:** `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`
- **Purpose:** Enforce cost budgets before LLM calls
- **Alerts:** Logs warnings when budget exceeded

---

### 13.19 Phase 1 File Inventory (Updated)

**New files (7):**
1. `python/helpers/cortex/router.py` (300 lines)
2. `python/helpers/cortex/cost_tracker.py` (400 lines)
3. `python/helpers/cortex/provider_health.py` (200 lines)
4. `python/api/cortex_dashboard_v1.py` (400 lines)
5. `python/extensions/message_loop_prompts_before/_67_cortex_router.py` (80 lines)
6. `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py` (60 lines)
7. 10+ test files in `tests/cortex/`

**Modified files (2):**
1. `python/helpers/cortex/registry.py` (+100 lines)
2. `python/helpers/cortex/monitor.py` (+20 lines)

**Total Phase 1:** ~2,000 lines of production code + ~1,500 lines of tests

---

### 13.20 Phase 1 Performance Characteristics

**Router:**
- Latency: <50ms p99
- Accuracy: 99% correct tier selection
- Throughput: >1000 routes/second

**Cost Tracker:**
- Overhead: <5ms per call
- Accuracy: ±1% of actual cost
- Persistence: Lazy save every 5 minutes

**Extensions:**
- Combined overhead: <10ms per agent call
- Zero crashes (graceful error handling)
- Zero regression in agent capabilities
```

3. **Update compilation date:**
```markdown
**Last Updated:** 2026-02-07 (Phase 1 Complete)
```

4. **Update table of contents** with new section numbers

**Verification:**
- [ ] All new components documented
- [ ] Examples tested and work
- [ ] File inventory accurate
- [ ] Performance numbers match actual

**Commit:** "DOC-001: Update GOD Agents Handbook Chapter 13 with Phase 1 components"

**Time Taken:** ___ hours

---

### TASK 9.2: DOC-002 - Create API Reference (2 hours) 🟠 P1

**File to create:** `docs/cortex/API_REFERENCE.md`

```markdown
# Cortex Dashboard API Reference

**Version:** 1.0
**Base URL:** `http://localhost:9009`
**Authentication:** Required (session or API key)

---

## GET /v1/cortex/dashboard

Get overall Cortex health and statistics.

**Response:**
```json
{
  "overall_health": 95.5,
  "total_calls_today": 1234,
  "total_cost_today": 12.34,
  "average_cost_per_call": 0.01,
  "success_rate": 0.955,
  "timestamp": "2026-02-07T12:00:00Z"
}
```

**Example:**
```bash
curl http://localhost:9009/v1/cortex/dashboard
```

---

## GET /v1/cortex/pyramids

Get per-pyramid statistics with pagination.

**Query Parameters:**
- `page` (int, default 1) - Page number
- `per_page` (int, default 10) - Items per page

**Response:**
```json
{
  "pyramids": [
    {
      "pyramid_id": "prod_pyramid_1",
      "total_cost_today": 5.67,
      "agent_count": 25,
      "calls_today": 500
    }
  ],
  "total_pyramids": 100,
  "page": 1,
  "per_page": 10
}
```

**Example:**
```bash
curl "http://localhost:9009/v1/cortex/pyramids?page=1&per_page=5"
```

---

## GET /v1/cortex/models

Get model performance leaderboard.

**Query Parameters:**
- `sort_by` (str) - Sort by: compliance, cost, latency

**Response:**
```json
{
  "models": [
    {
      "model_name": "ollama/phi3:mini",
      "tier": "translated",
      "compliance_rate": 0.74,
      "average_cost": 0.0,
      "total_calls": 1000
    }
  ]
}
```

**Example:**
```bash
curl "http://localhost:9009/v1/cortex/models?sort_by=compliance"
```

---

## GET /v1/cortex/costs

Get cost breakdown by dimension.

**Query Parameters:**
- `days` (int, default 1) - Number of days
- `group_by` (str) - Group by: rank, model, pyramid

**Response:**
```json
{
  "breakdown": {
    "R0": 2.5,
    "R1": 3.0,
    "R2": 4.0,
    "R3": 5.0,
    "R4": 10.0,
    "R5": 15.0
  },
  "total_cost": 39.5,
  "period_days": 7
}
```

**Example:**
```bash
curl "http://localhost:9009/v1/cortex/costs?days=7&group_by=rank"
```
```

**Verification:**
- [ ] All endpoints documented
- [ ] Examples tested
- [ ] Response formats accurate

**Commit:** "DOC-002: Create Cortex Dashboard API reference"

**Time Taken:** ___ hours

---

### TASK 9.3: DOC-003 - Update Operator Guide (2 hours) 🟡 P2

**File:** Create or update `docs/cortex/OPERATOR_GUIDE.md`

**Sections to add:**
1. Reading Cortex Dashboards
2. Understanding Cost Reports
3. Setting Pyramid Budgets
4. Interpreting Budget Alerts
5. Troubleshooting Common Issues

**Example content:**
```markdown
# Cortex Operator Guide

## Setting Pyramid Budgets

To set a daily budget for a pyramid:

```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()
tracker.set_pyramid_budget("my_pyramid", 35.0)  # $35/day
```

Budgets are enforced automatically:
- ⚠️ At 90%: Warning logged
- 🚨 At 100%: Critical alert logged

## Reading Cost Reports

Check pyramid spending:
```bash
curl http://localhost:9009/v1/cortex/costs?group_by=pyramid&days=7
```

## Troubleshooting

**High costs?**
1. Check which ranks are spending most
2. Review model assignments per rank
3. Consider switching to cheaper models

**Low performance?**
1. Check router latency metrics
2. Review provider health scores
3. Verify no unhealthy providers
```

**Commit:** "DOC-003: Add Cortex operator guide"

**Time Taken:** ___ hours

---

### TASK 9.4: DOC-004 - Update Developer Guide (2 hours) 🟡 P2

**File:** Create or update `docs/cortex/DEVELOPER_GUIDE.md`

**Sections:**
1. Extending Cortex Router
2. Adding New Cost Providers
3. Creating Custom Extensions
4. Integration Patterns

**Example content:**
```markdown
# Cortex Developer Guide

## Using the Router in Your Code

```python
from python.helpers.cortex.router import CortexRouter, RoutingContext

# Initialize
router = CortexRouter()

# Route for an agent
context = RoutingContext(
    agent_rank=2,  # R2 agent
    pyramid_id="my_pyramid",
    cost_budget=0.01  # Optional override
)

selection = router.route(context)

# Use selection
print(f"Use model: {selection.model_name}")
if selection.confidence < 60:
    print(f"Low confidence, fallback: {selection.fallback_model}")
```

## Adding Cost Tracking

```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()

# After each LLM call:
cost = tracker.record_call(
    model_name="ollama/phi3:mini",
    agent_number=0,
    agent_rank=0,
    input_tokens=1000,
    output_tokens=500,
    call_duration_ms=890,
    success=True,
    pyramid_id="my_pyramid"
)
```
```

**Commit:** "DOC-004: Add Cortex developer guide"

**Time Taken:** ___ hours

---

### TASK 9.5: DOC-005 - Add Code Docstrings (3 hours) 🟡 P2

**Files to update:**
- `python/helpers/cortex/router.py`
- `python/helpers/cortex/cost_tracker.py`
- `python/helpers/cortex/provider_health.py`
- `python/api/cortex_dashboard_v1.py`

**Docstring style:** NumPy format

**Example:**
```python
def route(self, context: RoutingContext) -> ModelSelection:
    """
    Select best model for the given routing context.

    This is the main entry point for the Cortex Router. It selects
    the optimal model based on agent rank, cost budget, provider health,
    and historical performance.

    Parameters
    ----------
    context : RoutingContext
        Routing context containing agent rank, pyramid ID, cost budget,
        and previous failures.

    Returns
    -------
    ModelSelection
        Selected model with confidence score, fallback model, and
        estimated cost.

    Examples
    --------
    >>> router = CortexRouter()
    >>> context = RoutingContext(agent_rank=0)
    >>> selection = router.route(context)
    >>> print(selection.model_name)
    'ollama/phi3:mini'

    Notes
    -----
    - Routing typically completes in <50ms
    - Confidence score is 0-100
    - Fallback is selected when confidence <60%
    - Never throws exceptions (returns emergency fallback on error)

    See Also
    --------
    ModelSelection : Return type
    RoutingContext : Input type
    """
```

**For each file, add:**
- Module docstring at top
- Class docstrings
- Method docstrings (all public methods)
- Parameter descriptions
- Return value descriptions
- Usage examples where helpful

**Verification:**
- [ ] All public APIs documented
- [ ] pylint no docstring warnings
- [ ] Examples work

**Commit:** "DOC-005: Add comprehensive docstrings to Cortex modules"

**Time Taken:** ___ hours

---

## ✅ COMPLETION CHECKLIST

- [ ] All 5 tasks completed
- [ ] Handbook Chapter 13 updated
- [ ] API reference created
- [ ] Operator guide created/updated
- [ ] Developer guide created/updated
- [ ] All code docstrings added
- [ ] All examples tested
- [ ] pylint no docstring warnings

**Run:**
```bash
# Check docstring coverage
pylint python/helpers/cortex/*.py | grep "missing-"

# Verify handbook compiles (if using markdown tools)
# markdownlint docs/Book/BOOK_2_The_GOD_Agents_Handbook.md
```

---

## 📦 DELIVERABLES

1. `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md` - Chapter 13 updated
2. `docs/cortex/API_REFERENCE.md` - Complete API docs
3. `docs/cortex/OPERATOR_GUIDE.md` - Operator guide
4. `docs/cortex/DEVELOPER_GUIDE.md` - Developer guide
5. All code files with comprehensive docstrings
6. Progress file + handoff to Agent 10

---

## 🎯 SUCCESS CRITERIA

- ✅ All Phase 1 components documented
- ✅ All examples work
- ✅ Guides clear and helpful
- ✅ Code fully documented
- ✅ Future maintainers can understand system
- ✅ Agent 10 can verify documentation complete

**Documentation is CRITICAL. Without it, Cortex is unmaintainable.**

**By decree of the Creator — the All-Seeing and the All-Knowing**
