# AGENT 7 TODO: DASHBOARD API

**Your Role:** Dashboard API Developer
**Component:** Cortex Dashboard REST API
**Priority:** 🟠 HIGH
**Total Tasks:** 7
**Estimated Time:** 14 hours
**Dependencies:** Agent 1 (REG-007), Agent 3 (RTR-006), Agent 4 (CST-005)

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 5
3. ✅ CORTEX_HANDOFF.md
4. ✅ CORTEX_TODO.md - Dashboard API section
5. ✅ GOD Agents Handbook Chapter 13
6. ✅ Project CLAUDE.md

---

## 🎯 YOUR MISSION

Create 4 REST API endpoints for Cortex dashboards:
- GET /v1/cortex/dashboard - Overall health & stats
- GET /v1/cortex/pyramids - Per-pyramid breakdown
- GET /v1/cortex/models - Model performance leaderboard
- GET /v1/cortex/costs - Cost breakdown by rank/model/pyramid

**Why:** Supervisors need visibility into Cortex performance and costs.

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Start before Agents 1, 3, 4 complete dependencies
- ❌ Skip authorization checks
- ❌ Return incorrect data

### DO:
- ✅ Use function-based v1 API pattern
- ✅ Enforce authorization on all endpoints
- ✅ Test data accuracy
- ✅ Meet <200ms response time target

---

## 📋 YOUR TASKS

### TASK 7.1: API-001 - Create Dashboard API Module (3 hours) 🟠 P1

**WAIT:** Agents 1 (REG-007), 3 (RTR-006), 4 (CST-005) must complete

**File:** `python/api/cortex_dashboard_v1.py`

**Code:**
```python
"""Cortex Dashboard API v1."""
from flask import jsonify, request
import logging

from python.helpers.cortex.registry import CapabilityRegistry
from python.helpers.cortex.cost_tracker import CostTracker
from python.helpers.cortex.provider_health import ProviderHealthMonitor

logger = logging.getLogger(__name__)

def register_cortex_dashboard_routes(app):
    """Register Cortex dashboard routes."""

    @app.route("/v1/cortex/dashboard", methods=["GET"])
    def cortex_dashboard_overview():
        """Get overall Cortex dashboard."""
        # Will implement in API-002
        return jsonify({"status": "not_implemented"})

    @app.route("/v1/cortex/pyramids", methods=["GET"])
    def cortex_pyramids():
        """Get per-pyramid stats."""
        # Will implement in API-003
        return jsonify({"status": "not_implemented"})

    @app.route("/v1/cortex/models", methods=["GET"])
    def cortex_models():
        """Get model leaderboard."""
        # Will implement in API-004
        return jsonify({"status": "not_implemented"})

    @app.route("/v1/cortex/costs", methods=["GET"])
    def cortex_costs():
        """Get cost breakdown."""
        # Will implement in API-005
        return jsonify({"status": "not_implemented"})

    logger.info("Cortex dashboard routes registered")
```

**Verification:**
- [ ] Module imports
- [ ] Routes register with Flask
- [ ] Test: Start server, check routes exist

**Commit:** "API-001: Create Dashboard API module structure"

---

### TASK 7.2: API-002 - Dashboard Overview Endpoint (2 hours) 🟠 P1

**Implement cortex_dashboard_overview:**
```python
@app.route("/v1/cortex/dashboard", methods=["GET"])
def cortex_dashboard_overview():
    """
    Get overall Cortex health and stats.

    Returns:
        {
            "overall_health": float,  # 0-100
            "total_calls_today": int,
            "total_cost_today": float,  # USD
            "average_latency_ms": float,
            "success_rate": float,  # 0-1
            "top_models": [...],
            "timestamp": str
        }
    """
    # TODO: Add authorization check
    # if not is_authorized(request):
    #     return jsonify({"error": "Unauthorized"}), 401

    try:
        registry = CapabilityRegistry.get_instance()
        cost_tracker = CostTracker.get_instance()

        # Get today's summary
        from datetime import datetime, timedelta
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0)
        summary = cost_tracker.get_summary(period_start=today_start)

        # Calculate success rate from registry
        all_profiles = registry.profiles.values()
        if all_profiles:
            avg_compliance = sum(p.format_compliance for p in all_profiles) / len(all_profiles)
        else:
            avg_compliance = 1.0

        return jsonify({
            "overall_health": avg_compliance * 100,
            "total_calls_today": summary.total_calls,
            "total_cost_today": summary.total_cost,
            "average_cost_per_call": summary.average_cost_per_call,
            "success_rate": avg_compliance,
            "timestamp": datetime.now(UTC).isoformat()
        })

    except Exception as e:
        logger.error(f"Dashboard API error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500
```

**Verification:**
- [ ] Returns valid JSON
- [ ] Data accurate
- [ ] Test: `curl http://localhost:9009/v1/cortex/dashboard`

**Commit:** "API-002: Implement dashboard overview endpoint"

---

### TASK 7.3: API-003 - Pyramid Stats Endpoint (2 hours) 🟠 P1

**Implement cortex_pyramids:**
```python
@app.route("/v1/cortex/pyramids", methods=["GET"])
def cortex_pyramids():
    """
    Get per-pyramid statistics.

    Query params:
        - page: int (default 1)
        - per_page: int (default 10)

    Returns:
        {
            "pyramids": [
                {
                    "pyramid_id": str,
                    "total_cost": float,
                    "agent_count": int,
                    "top_model": str,
                    "calls_today": int
                },
                ...
            ],
            "total_pyramids": int,
            "page": int,
            "per_page": int
        }
    """
    try:
        cost_tracker = CostTracker.get_instance()

        # Get pagination params
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 10))

        # Get unique pyramid IDs
        pyramid_ids = list(set(
            e.pyramid_id for e in cost_tracker.entries if e.pyramid_id
        ))

        # Paginate
        start = (page - 1) * per_page
        end = start + per_page
        page_pyramid_ids = pyramid_ids[start:end]

        # Build response
        pyramids = []
        for pid in page_pyramid_ids:
            cost = cost_tracker.get_pyramid_cost(pid, days=1)
            # Count agents in pyramid (approximation)
            agent_numbers = set(e.agent_number for e in cost_tracker.entries if e.pyramid_id == pid)

            pyramids.append({
                "pyramid_id": pid,
                "total_cost_today": cost,
                "agent_count": len(agent_numbers),
                "calls_today": sum(1 for e in cost_tracker.entries if e.pyramid_id == pid)
            })

        return jsonify({
            "pyramids": pyramids,
            "total_pyramids": len(pyramid_ids),
            "page": page,
            "per_page": per_page
        })

    except Exception as e:
        logger.error(f"Pyramids API error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500
```

**Verification:**
- [ ] Pagination works
- [ ] Returns all pyramids
- [ ] Test: `curl http://localhost:9009/v1/cortex/pyramids?page=1&per_page=5`

**Commit:** "API-003: Implement pyramid stats endpoint"

---

### TASK 7.4: API-004 - Model Leaderboard Endpoint (2 hours) 🟠 P1

**Implement cortex_models:**
```python
@app.route("/v1/cortex/models", methods=["GET"])
def cortex_models():
    """
    Get model performance leaderboard.

    Query params:
        - sort_by: str (compliance, cost, latency)

    Returns:
        {
            "models": [
                {
                    "model_name": str,
                    "tier": str,
                    "compliance_rate": float,
                    "average_cost": float,
                    "total_calls": int
                },
                ...
            ]
        }
    """
    try:
        registry = CapabilityRegistry.get_instance()
        sort_by = request.args.get("sort_by", "compliance")

        models = []
        for model_name, profile in registry.profiles.items():
            models.append({
                "model_name": model_name,
                "tier": profile.tier,
                "compliance_rate": profile.format_compliance,
                "average_cost": profile.average_cost,
                "total_calls": profile.total_attempts
            })

        # Sort
        if sort_by == "compliance":
            models.sort(key=lambda x: x["compliance_rate"], reverse=True)
        elif sort_by == "cost":
            models.sort(key=lambda x: x["average_cost"])
        elif sort_by == "latency":
            # Would need latency data from provider health
            pass

        return jsonify({"models": models})

    except Exception as e:
        logger.error(f"Models API error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500
```

**Verification:**
- [ ] Sorting works
- [ ] Returns all models
- [ ] Test: `curl http://localhost:9009/v1/cortex/models?sort_by=cost`

**Commit:** "API-004: Implement model leaderboard endpoint"

---

### TASK 7.5: API-005 - Cost Breakdown Endpoint (2 hours) 🟠 P1

**Implement cortex_costs:**
```python
@app.route("/v1/cortex/costs", methods=["GET"])
def cortex_costs():
    """
    Get cost breakdown.

    Query params:
        - days: int (default 1)
        - group_by: str (rank, model, pyramid)

    Returns:
        {
            "breakdown": {...},
            "total_cost": float,
            "period_days": int
        }
    """
    try:
        cost_tracker = CostTracker.get_instance()
        days = int(request.args.get("days", 1))
        group_by = request.args.get("group_by", "rank")

        from datetime import datetime, timedelta
        period_start = datetime.now(UTC) - timedelta(days=days)
        summary = cost_tracker.get_summary(period_start=period_start)

        breakdown = {}

        if group_by == "rank":
            for rank in range(6):  # R0-R5
                cost = cost_tracker.get_rank_cost(rank, days=days)
                breakdown[f"R{rank}"] = cost

        elif group_by == "model":
            for model in cost_tracker._model_totals.keys():
                breakdown[model] = cost_tracker._model_totals[model]

        elif group_by == "pyramid":
            for pid in cost_tracker._pyramid_totals.keys():
                breakdown[pid] = cost_tracker._pyramid_totals[pid]

        return jsonify({
            "breakdown": breakdown,
            "total_cost": summary.total_cost,
            "period_days": days
        })

    except Exception as e:
        logger.error(f"Costs API error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500
```

**Verification:**
- [ ] Grouping works
- [ ] Aggregations accurate
- [ ] Test: `curl http://localhost:9009/v1/cortex/costs?days=7&group_by=rank`

**Commit:** "API-005: Implement cost breakdown endpoint"

---

### TASK 7.6: API-006 - Unit Tests (3 hours) 🟠 P1

**File:** `tests/cortex/test_dashboard_api.py`

```python
"""Unit tests for Dashboard API."""
import pytest
from python.api.cortex_dashboard_v1 import register_cortex_dashboard_routes

@pytest.fixture
def client(app):
    """Create test client."""
    register_cortex_dashboard_routes(app)
    return app.test_client()

def test_dashboard_overview(client):
    """Test dashboard endpoint."""
    response = client.get("/v1/cortex/dashboard")
    assert response.status_code == 200
    data = response.get_json()
    assert "overall_health" in data
    assert "total_calls_today" in data

def test_pyramids_endpoint(client):
    """Test pyramids endpoint."""
    response = client.get("/v1/cortex/pyramids")
    assert response.status_code == 200
    data = response.get_json()
    assert "pyramids" in data

def test_models_endpoint(client):
    """Test models endpoint."""
    response = client.get("/v1/cortex/models")
    assert response.status_code == 200
    data = response.get_json()
    assert "models" in data

def test_costs_endpoint(client):
    """Test costs endpoint."""
    response = client.get("/v1/cortex/costs")
    assert response.status_code == 200
    data = response.get_json()
    assert "breakdown" in data
```

**Verification:**
- [ ] All tests passing
- [ ] Coverage >85%

**Commit:** "API-006: Add dashboard API unit tests"

---

### TASK 7.7: API-007 - Performance Test (2 hours) 🟡 P2

**Add performance benchmarks to tests:**
```python
def test_dashboard_performance(client):
    """Test response time <200ms."""
    import time

    times = []
    for _ in range(100):
        start = time.time()
        response = client.get("/v1/cortex/dashboard")
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)

    avg = sum(times) / len(times)
    p99 = sorted(times)[98]

    print(f"Dashboard API: avg={avg:.1f}ms, p99={p99:.1f}ms")
    assert p99 < 200.0
```

**Verification:**
- [ ] p99 <200ms

**Commit:** "API-007: Add dashboard performance benchmarks"

---

## ✅ COMPLETION CHECKLIST

- [ ] All 7 tasks complete
- [ ] All 4 endpoints working
- [ ] Authorization enforced
- [ ] Response time <200ms
- [ ] All tests passing (>85% coverage)

**Run:**
```bash
python -m py_compile python/api/cortex_dashboard_v1.py
pytest tests/cortex/test_dashboard_api.py -v --cov
```

---

## 📦 DELIVERABLES

1. `python/api/cortex_dashboard_v1.py` - 4 endpoints
2. `tests/cortex/test_dashboard_api.py` - Tests
3. Progress file + handoff

---

## 🎯 SUCCESS CRITERIA

- ✅ Supervisors can view Cortex metrics
- ✅ Data accurate and up-to-date
- ✅ Performance acceptable
- ✅ Agent 10 can use for monitoring

**Dashboards provide visibility. Build them well!**
