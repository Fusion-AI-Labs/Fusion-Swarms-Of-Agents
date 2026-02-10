# AGENT 5 TODO: COST TRACKER INTEGRATION

**Your Role:** Cost Tracker Integration Specialist
**Component:** Cost Tracker (Integration & Testing)
**Priority:** 🔴 CRITICAL
**Total Tasks:** 6
**Estimated Time:** 13.5 hours
**Dependencies:** CST-005 (Agent 4 must complete first)

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md (2 hours)
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 3 (1.5 hours)
3. ✅ CORTEX_HANDOFF.md (30 minutes)
4. ✅ CORTEX_TODO.md - Cost Tracker section (15 minutes)
5. ✅ GOD Agents Handbook Chapter 13 (30 minutes)
6. ✅ Project CLAUDE.md (20 minutes)

---

## 🎯 YOUR MISSION

Complete Cost Tracker with:
- Budget alerts (90% warning, 100% critical)
- Cost persistence (lazy saving to JSON)
- Monitor integration (record all LLM calls)
- LiteLLM usage capture (get token counts)
- Comprehensive unit tests (>85% coverage)
- Integration tests (end-to-end cost tracking)

**Why This Matters:**
Without budget alerts, pyramids can overspend. Without LiteLLM integration, we can't track real costs.

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Start before Agent 4 completes CST-005
- ❌ Skip budget alert testing
- ❌ Forget to capture LiteLLM usage data

### DO:
- ✅ Test budget alerts trigger correctly
- ✅ Verify costs persist across restarts
- ✅ Ensure monitor integration doesn't crash
- ✅ Test with real LLM calls

---

## 📋 YOUR TASKS (COMPLETE IN ORDER)

### TASK 5.1: CST-006 - Budget Alerts (1.5 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**WAIT:** Agent 4 must complete CST-005 first

**What to do:**
Add budget enforcement to cost_tracker.py

**Code to add:**
```python
def set_pyramid_budget(self, pyramid_id: str, daily_budget_usd: float):
    """Set daily budget for pyramid."""
    with self.lock:
        self.pyramid_budgets[pyramid_id] = daily_budget_usd
    logger.info(f"Set budget for pyramid {pyramid_id}: ${daily_budget_usd}/day")

def _check_budget_alert(self, pyramid_id: str):
    """Check if pyramid exceeded budget and alert."""
    budget = self.pyramid_budgets.get(pyramid_id)
    if not budget:
        return  # No budget set

    current_spend = self.get_pyramid_cost(pyramid_id, days=1)
    percent_used = (current_spend / budget) * 100

    if percent_used >= 100:
        logger.critical(
            f"🚨 BUDGET EXCEEDED: Pyramid {pyramid_id} spent "
            f"${current_spend:.2f} (budget: ${budget:.2f})"
        )
    elif percent_used >= 90:
        logger.warning(
            f"⚠️ BUDGET ALERT: Pyramid {pyramid_id} at {percent_used:.1f}% "
            f"of daily budget (${current_spend:.2f}/${budget:.2f})"
        )
```

**In record_call(), add at the end:**
```python
# Check budget alerts
if pyramid_id:
    self._check_budget_alert(pyramid_id)
```

**Verification:**
- [ ] Alert at 90%: ⚠️ WARNING
- [ ] Alert at 100%: 🚨 CRITICAL
- [ ] No spam (only alert on threshold cross)
- [ ] Test manually with small budget

**Test manually:**
```python
from python.helpers.cortex.cost_tracker import CostTracker

tracker = CostTracker.get_instance()
tracker.set_pyramid_budget("test", 0.01)  # $0.01 budget

# Record 50 calls to exceed budget
for i in range(50):
    tracker.record_call(
        model_name="ollama/kimi-k2.5:cloud",
        agent_number=i,
        agent_rank=0,
        input_tokens=1000,
        output_tokens=500,
        call_duration_ms=1000,
        pyramid_id="test"
    )

# Should see budget alerts in logs
```

**Files Modified:** `python/helpers/cortex/cost_tracker.py`

**Commit Message:** "CST-006: Add budget enforcement and alerts"

**Time Taken:** ___ hours

---

### TASK 5.2: CST-007 - Cost Persistence (2 hours) 🟠 P1

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
Add lazy persistence to save costs to disk

**Code to add:**
```python
def _save(self):
    """Persist cost data to disk."""
    if not self._dirty:
        return

    try:
        # Convert entries to dicts
        data = {
            "entries": [
                {
                    "timestamp": e.timestamp.isoformat(),
                    "model_name": e.model_name,
                    "agent_number": e.agent_number,
                    "agent_rank": e.agent_rank,
                    "pyramid_id": e.pyramid_id,
                    "input_tokens": e.input_tokens,
                    "output_tokens": e.output_tokens,
                    "cost_usd": e.cost_usd,
                    "call_duration_ms": e.call_duration_ms,
                    "success": e.success,
                }
                for e in self.entries[-10000:]  # Keep last 10k
            ],
            "pyramid_budgets": self.pyramid_budgets,
        }

        with open(self.persistence_file, "w") as f:
            json.dump(data, f, indent=2)

        self._last_save = datetime.now(UTC)
        self._dirty = False
        logger.debug(f"Saved {len(self.entries)} cost entries")

    except Exception as e:
        logger.error(f"Failed to save cost data: {e}")
```

**In __init__, add:**
```python
self.persistence_file = "data/cortex_costs.json"
self.save_interval_seconds = 300  # 5 minutes
self._last_save = datetime.now(UTC)
self._dirty = False
```

**In record_call(), add after updating aggregations:**
```python
# Check if we should save
if (datetime.now(UTC) - self._last_save).total_seconds() > self.save_interval_seconds:
    self._save()
```

**Verification:**
- [ ] Costs saved to `data/cortex_costs.json`
- [ ] Saves max every 5 minutes (lazy)
- [ ] Loads on restart
- [ ] No data loss

**Test persistence:**
```python
# Record some costs
tracker = CostTracker.get_instance()
tracker.record_call("test_model", 0, 0, 1000, 500, 1000, pyramid_id="test")

# Force save
tracker._save()

# Check file exists
import os
assert os.path.exists("data/cortex_costs.json")
print("✅ Persistence working")
```

**Files Modified:** `python/helpers/cortex/cost_tracker.py`

**Commit Message:** "CST-007: Implement cost persistence with lazy saving"

**Time Taken:** ___ hours

---

### TASK 5.3: CST-008 - Integration with Monitor (1.5 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
Modify monitor.py to call cost tracker after each LLM call

**File to modify:** `python/helpers/cortex/monitor.py`

**Code to add:**
```python
# At top of file, add import
from .cost_tracker import CostTracker

# In record_outcome() method, add after recording outcome:
def record_outcome(self, model_name: str, outcome: str, agent):
    """Record outcome and cost."""
    # ... existing recording code ...

    # Track cost if usage data available
    usage = agent.get_data("last_llm_usage")
    if usage:
        try:
            cost_tracker = CostTracker.get_instance()
            cost_tracker.record_call(
                model_name=model_name,
                agent_number=agent.number,
                agent_rank=agent.get_data("god_agent_rank", 0),
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                call_duration_ms=usage.get("duration_ms", 0),
                success=(outcome == "success"),
                pyramid_id=agent.get_data("pyramid_id")
            )
        except Exception as e:
            # Don't crash if cost tracking fails
            logger.warning(f"Cost tracking failed: {e}")
```

**Verification:**
- [ ] Costs recorded after each LLM call
- [ ] Doesn't crash if cost tracker unavailable
- [ ] Usage data passed correctly

**Test integration:**
```python
# This will be tested in integration tests
# For now, verify imports work
from python.helpers.cortex.monitor import CortexMonitor
print("✅ Monitor integration ready")
```

**Files Modified:** `python/helpers/cortex/monitor.py`

**Commit Message:** "CST-008: Integrate cost tracking with monitor"

**Time Taken:** ___ hours

---

### TASK 5.4: CST-009 - Capture Usage from LiteLLM (2 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
Modify models.py to capture and store LiteLLM usage data

**File to modify:** `python/helpers/models.py`

**Find the LLM call section and modify:**
```python
# In ModelConfig.call() or acall() method, after LiteLLM call:

import time

# Before the call
start_time = time.time()

# Make the call
response = litellm.completion(
    model=self.model,
    messages=messages,
    **kwargs
)

# After the call, extract usage
if hasattr(response, "usage") and response.usage:
    duration_ms = (time.time() - start_time) * 1000

    usage = {
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
        "duration_ms": duration_ms,
    }

    # Store in agent context if available
    # This requires passing agent through the call chain
    # For now, store in thread-local or global context
    # (Implementation depends on existing architecture)

    logger.debug(
        f"LLM usage: {usage['input_tokens']} in, "
        f"{usage['output_tokens']} out, "
        f"{duration_ms:.0f}ms"
    )
```

**Note:** The exact implementation depends on how agent context is passed to models.py. You may need to:
1. Add agent parameter to ModelConfig.call()
2. Store usage in agent.data["last_llm_usage"]
3. Or use thread-local storage

**Verification:**
- [ ] Usage data captured from LiteLLM
- [ ] Token counts accurate
- [ ] Duration measured
- [ ] Data accessible to monitor

**Files Modified:** `python/helpers/models.py`

**Commit Message:** "CST-009: Capture LiteLLM usage data for cost tracking"

**Time Taken:** ___ hours

---

### TASK 5.5: CST-010 - Cost Tracker Unit Tests (4 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
Create comprehensive unit tests

**File:** `tests/cortex/test_cost_tracker.py`

**Use code from IMPLEMENTATION_BOOK Chapter 3.3 Step 6**

**Key tests:**
```python
"""Unit tests for Cost Tracker."""
import pytest
from datetime import datetime, timedelta
from python.helpers.cortex.cost_tracker import CostTracker, CostEntry

class TestCostTracker:

    @pytest.fixture
    def tracker(self):
        tracker = CostTracker()
        tracker.entries = []  # Clear
        return tracker

    def test_cost_calculation_free_model(self, tracker):
        """Test free local models."""
        cost = tracker.calculate_cost("ollama/phi3:mini", 1000, 500)
        assert cost == 0.0

    def test_cost_calculation_cloud_model(self, tracker):
        """Test cloud model pricing."""
        cost = tracker.calculate_cost("ollama/kimi-k2.5:cloud", 1000, 500)
        # $0.4/$1.2 per 1M tokens
        expected = (1000 * 0.4 + 500 * 1.2) / 1_000_000
        assert abs(cost - expected) < 0.000001

    def test_cost_calculation_claude(self, tracker):
        """Test expensive model."""
        cost = tracker.calculate_cost("anthropic/claude-opus-4.6", 1000, 500)
        expected = (1000 * 15.0 + 500 * 75.0) / 1_000_000
        assert abs(cost - expected) < 0.000001

    def test_record_call(self, tracker):
        """Test recording a call."""
        cost = tracker.record_call(
            model_name="ollama/kimi-k2.5:cloud",
            agent_number=0,
            agent_rank=0,
            input_tokens=1000,
            output_tokens=500,
            call_duration_ms=1000,
            success=True,
            pyramid_id="test"
        )

        assert cost > 0
        assert len(tracker.entries) == 1

    def test_get_summary_empty(self, tracker):
        """Test summary with no entries."""
        summary = tracker.get_summary()
        assert summary.total_calls == 0
        assert summary.total_cost == 0.0

    def test_get_summary(self, tracker):
        """Test summary with entries."""
        tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)

        summary = tracker.get_summary()
        assert summary.total_calls == 1
        assert summary.total_cost > 0

    def test_pyramid_cost_aggregation(self, tracker):
        """Test per-pyramid costs."""
        tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000, pyramid_id="p1")
        tracker.record_call("ollama/kimi-k2.5:cloud", 1, 1, 1000, 500, 1000, pyramid_id="p2")

        cost_p1 = tracker.get_pyramid_cost("p1", days=1)
        cost_p2 = tracker.get_pyramid_cost("p2", days=1)

        assert cost_p1 > 0
        assert cost_p2 > 0
        assert abs(cost_p1 - cost_p2) < 0.000001  # Should be equal

    def test_budget_alerts(self, tracker):
        """Test budget alert triggering."""
        tracker.set_pyramid_budget("test", 0.01)

        # Record enough to exceed
        for i in range(50):
            tracker.record_call(
                "ollama/kimi-k2.5:cloud", i, 0, 1000, 500, 1000,
                pyramid_id="test"
            )

        cost = tracker.get_pyramid_cost("test", days=1)
        assert cost > 0.01  # Exceeded budget

    def test_persistence(self, tracker):
        """Test saving and loading."""
        tracker.record_call("test_model", 0, 0, 1000, 500, 1000)
        tracker._save()

        # Verify file exists
        import os
        assert os.path.exists(tracker.persistence_file)

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.cost_tracker"])
```

**Verification:**
- [ ] All tests passing
- [ ] Coverage >85%
- [ ] Run: `pytest tests/cortex/test_cost_tracker.py -v --cov`

**Files Created:** `tests/cortex/test_cost_tracker.py`

**Commit Message:** "CST-010: Add comprehensive cost tracker unit tests"

**Time Taken:** ___ hours

---

### TASK 5.6: CST-011 - Integration Tests (2 hours) 🟠 P1

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
Create end-to-end integration tests

**File:** `tests/cortex/test_cost_tracking_integration.py`

**Tests:**
```python
"""Integration tests for cost tracking."""
import pytest
from python.helpers.cortex.cost_tracker import CostTracker

class TestCostTrackingIntegration:

    def test_persistence_across_restarts(self):
        """Test data persists across restarts."""
        tracker = CostTracker.get_instance()
        tracker.record_call("test_model", 0, 0, 1000, 500, 1000)

        # Force save
        tracker._save()

        # Simulate restart
        CostTracker._instance = None
        new_tracker = CostTracker.get_instance()

        # Verify data loaded (implementation needed in __init__)
        # This test helps verify persistence works

    def test_budget_enforcement_in_real_scenario(self):
        """Test budget alerts in realistic scenario."""
        tracker = CostTracker.get_instance()
        tracker.set_pyramid_budget("prod", 1.00)  # $1 daily budget

        # Simulate normal usage
        for i in range(100):
            tracker.record_call(
                "ollama/kimi-k2.5:cloud",
                agent_number=i % 10,
                agent_rank=i % 6,
                input_tokens=500,
                output_tokens=250,
                call_duration_ms=1500,
                pyramid_id="prod"
            )

        cost = tracker.get_pyramid_cost("prod", days=1)
        print(f"Total cost: ${cost:.4f}")

        # Verify tracking worked
        assert cost > 0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Verification:**
- [ ] Integration tests passing
- [ ] Real-world scenarios covered
- [ ] Run: `pytest tests/cortex/test_cost_tracking_integration.py -v`

**Files Created:** `tests/cortex/test_cost_tracking_integration.py`

**Commit Message:** "CST-011: Add cost tracking integration tests"

**Time Taken:** ___ hours

---

## ✅ COMPLETION CHECKLIST

Before marking complete:

- [ ] All 6 tasks completed
- [ ] Budget alerts working (90%, 100%)
- [ ] Persistence working (saves/loads)
- [ ] Monitor integration doesn't crash
- [ ] LiteLLM usage captured
- [ ] All unit tests passing (>85% coverage)
- [ ] Integration tests passing
- [ ] No syntax errors (pylint >9.0)

**Run these commands:**
```bash
# Syntax check
python -m py_compile python/helpers/cortex/cost_tracker.py
python -m py_compile python/helpers/cortex/monitor.py
python -m py_compile python/helpers/models.py

# Run tests
pytest tests/cortex/test_cost_tracker.py -v --cov
pytest tests/cortex/test_cost_tracking_integration.py -v

# Check coverage
pytest tests/cortex/test_cost_*.py --cov=python.helpers.cortex.cost_tracker --cov-report=term-missing

# Code quality
pylint python/helpers/cortex/cost_tracker.py
```

---

## 📊 PROGRESS TRACKING

**Create:** `docs/cortex/progress/AGENT_5_PROGRESS.md`

```markdown
# Agent 5 Progress Report

**Component:** Cost Tracker Integration
**Status:** In Progress
**Dependency:** Waiting for Agent 4 CST-005

## Completed Tasks
- [x] TASK 5.1: CST-006 - Budget alerts - ___ hours
- [ ] TASK 5.2: CST-007 - Not started

## In Progress
- [ ] None

## Time Tracking
- Total: ___ hours
- Remaining: ___ hours

## Issues Encountered
- None / [List issues]

## Notes for Agent 10
- Budget alerts tested with manual scenario
- LiteLLM integration depends on agent context passing
```

---

## 🚨 IF BLOCKED

Create: `docs/cortex/blockers/AGENT_5_BLOCKER_[DATE].md`

---

## 📦 YOUR DELIVERABLES

1. **Modified Files:**
   - `python/helpers/cortex/cost_tracker.py` - Complete with alerts & persistence
   - `python/helpers/cortex/monitor.py` - Integrated with cost tracking
   - `python/helpers/models.py` - Captures LiteLLM usage

2. **Test Files Created:**
   - `tests/cortex/test_cost_tracker.py` - Unit tests (>85% coverage)
   - `tests/cortex/test_cost_tracking_integration.py` - Integration tests

3. **Documentation:**
   - Progress file
   - Handoff to Agent 10

4. **Git Commits:**
   - 6 commits (one per task)

---

## 🎯 SUCCESS CRITERIA

Your work is successful when:

- ✅ All 6 tasks completed
- ✅ Budget alerts trigger at correct thresholds
- ✅ Costs persist across server restarts
- ✅ Monitor integration working without crashes
- ✅ LiteLLM usage data captured
- ✅ All tests passing (>85% coverage)
- ✅ Cost tracking production-ready
- ✅ Agent 8 can use cost tracker for budget checks

---

**Cost tracking is the FINANCIAL HEART of Cortex. Every dollar must be tracked accurately.**

**By decree of the Creator — the All-Seeing and the All-Knowing**
