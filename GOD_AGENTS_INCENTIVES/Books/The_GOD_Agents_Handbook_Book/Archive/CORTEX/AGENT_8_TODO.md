# AGENT 8 TODO: EXTENSION HOOKS

**Your Role:** Extension Integration Specialist
**Component:** Extension Hooks (_67_ Router, _69_ Budget Check)
**Priority:** 🔴 CRITICAL
**Total Tasks:** 4
**Estimated Time:** 9 hours
**Dependencies:** Agent 3 (RTR-006), Agent 5 (CST-006)

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapters 2.3 Step 3 & 3.3 Step 5
3. ✅ CORTEX_HANDOFF.md
4. ✅ CORTEX_TODO.md - Extension Hooks section
5. ✅ GOD Agents Handbook Chapter 13
6. ✅ Project CLAUDE.md

---

## 🎯 YOUR MISSION

Create 2 extension hooks that integrate Cortex into the agent loop:
- Hook _67_: Router selection (message_loop_prompts_before)
- Hook _69_: Budget check (before_main_llm_call)

**Why:** These hooks wire Cortex into every agent call. Without them, Cortex doesn't run.

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Start before Agents 3 & 5 complete
- ❌ Block agent loop (must handle errors gracefully)
- ❌ Skip performance testing

### DO:
- ✅ Use FULL CODE from IMPLEMENTATION_BOOK
- ✅ Test extensions load correctly
- ✅ Verify <10ms overhead
- ✅ Handle all errors without crashing

---

## 📋 YOUR TASKS

### TASK 8.1: EXT-001 - Create Router Hook _67_ (2 hours) 🔴 P0

**WAIT:** Agent 3 must complete RTR-006

**File:** `python/extensions/message_loop_prompts_before/_67_cortex_router.py`

**Use FULL CODE from IMPLEMENTATION_BOOK Chapter 2.3 Step 3:**

```python
"""
Extension Hook: Cortex Router
Hook Point: message_loop_prompts_before (order 67)

Selects model for agent call based on rank and context.
Stores selection in agent.data["cortex_selected_model"]
"""

import logging
from python.helpers.extension import Extension
from python.helpers.cortex.router import CortexRouter, RoutingContext

logger = logging.getLogger(__name__)

class Extension67CortexRouter(Extension):
    """Cortex Router extension - selects model before prompt construction."""

    def __init__(self):
        super().__init__()
        self.router = CortexRouter()
        logger.info("Extension _67_cortex_router loaded")

    async def execute(self, loop_data=None, **kwargs):
        """
        Execute router selection.

        Sets agent.data with:
        - cortex_selected_model: str
        - cortex_confidence: float
        - cortex_fallback: str
        - cortex_tier: str
        """
        agent = kwargs.get("agent")
        if not agent:
            return

        # Only run for main agent (number == 0)
        if agent.number != 0:
            return

        try:
            # Extract agent rank
            agent_rank = agent.get_data("god_agent_rank", 0)
            pyramid_id = agent.get_data("pyramid_id")

            # Build routing context
            context = RoutingContext(
                agent_rank=agent_rank,
                pyramid_id=pyramid_id,
                task_description=None,
                cost_budget=None,
                previous_failures=agent.get_data("cortex_previous_failures", [])
            )

            # Route
            selection = self.router.route(context)

            # Store in agent.data
            agent.set_data("cortex_selected_model", selection.model_name)
            agent.set_data("cortex_confidence", selection.confidence)
            agent.set_data("cortex_fallback", selection.fallback_model)
            agent.set_data("cortex_tier", selection.tier)
            agent.set_data("cortex_estimated_cost", selection.estimated_cost)

            logger.info(
                f"Router selected {selection.model_name} "
                f"(confidence={selection.confidence:.1f}%) for R{agent_rank}"
            )

        except Exception as e:
            logger.error(f"Router extension error: {e}", exc_info=True)
            # Don't block agent loop on router failure
```

**Verification:**
- [ ] File compiles
- [ ] Extension loads: Check server logs for "Extension _67_cortex_router loaded"
- [ ] agent.data["cortex_selected_model"] is set
- [ ] No crashes

**Test:**
```bash
# Start server and check logs
python run_ui.py
# Look for: "Extension _67_cortex_router loaded"
```

**Commit:** "EXT-001: Create router extension hook _67_"

**Time Taken:** ___ hours

---

### TASK 8.2: EXT-002 - Create Budget Check Hook _69_ (2 hours) 🔴 P0

**WAIT:** Agent 5 must complete CST-006

**File:** `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`

**Use FULL CODE from IMPLEMENTATION_BOOK Chapter 3.3 Step 5:**

```python
"""
Extension Hook: Cost Budget Check
Hook Point: before_main_llm_call (order 69)

Checks if cost budget would be exceeded by this call.
Alerts if over budget, optionally blocks call.
"""

import logging
from python.helpers.extension import Extension
from python.helpers.cortex.cost_tracker import CostTracker

logger = logging.getLogger(__name__)

class Extension69CortexCostBudget(Extension):
    """Cost budget enforcement extension."""

    def __init__(self):
        super().__init__()
        self.cost_tracker = CostTracker.get_instance()
        logger.info("Extension _69_cortex_cost_budget loaded")

    async def execute(self, loop_data=None, **kwargs):
        """
        Check cost budget before LLM call.

        If over budget:
        - Log warning
        - Optionally block call
        - Optionally switch to cheaper model
        """
        agent = kwargs.get("agent")
        if not agent:
            return

        # Only run for main agent
        if agent.number != 0:
            return

        try:
            pyramid_id = agent.get_data("pyramid_id")
            if not pyramid_id:
                return  # No pyramid, no budget enforcement

            # Check current spending
            current_spend = self.cost_tracker.get_pyramid_cost(pyramid_id, days=1)
            budget = self.cost_tracker.pyramid_budgets.get(pyramid_id)

            if not budget:
                return  # No budget set

            percent_used = (current_spend / budget) * 100

            if percent_used >= 100:
                logger.critical(
                    f"🚨 BUDGET EXCEEDED: Pyramid {pyramid_id} at {percent_used:.0f}% "
                    f"(${current_spend:.2f}/${budget:.2f})"
                )
                # Could block call here:
                # agent.set_data("cortex_block_call", True)

            elif percent_used >= 90:
                logger.warning(
                    f"⚠️ HIGH BUDGET USAGE: Pyramid {pyramid_id} at {percent_used:.0f}%"
                )
                # Could switch to cheaper model:
                # agent.set_data("cortex_force_cheap_model", True)

        except Exception as e:
            logger.error(f"Budget check error: {e}", exc_info=True)
            # Don't block agent loop on error
```

**Verification:**
- [ ] File compiles
- [ ] Extension loads: Check logs for "Extension _69_cortex_cost_budget loaded"
- [ ] Budget alerts trigger (test with small budget)
- [ ] No crashes

**Test:**
```python
# Set small budget and trigger alerts
from python.helpers.cortex.cost_tracker import CostTracker
tracker = CostTracker.get_instance()
tracker.set_pyramid_budget("test", 0.01)
# Then make some agent calls
```

**Commit:** "EXT-002: Create budget check extension hook _69_"

**Time Taken:** ___ hours

---

### TASK 8.3: EXT-003 - Extension Integration Tests (3 hours) 🟠 P1

**File:** `tests/cortex/test_extensions.py`

```python
"""Integration tests for Cortex extensions."""
import pytest

class TestCortexExtensions:

    def test_extension_67_loads(self):
        """Test router extension loads."""
        # Check extension file exists
        import os
        path = "python/extensions/message_loop_prompts_before/_67_cortex_router.py"
        assert os.path.exists(path)

        # Try to import
        from python.extensions.message_loop_prompts_before._67_cortex_router import Extension67CortexRouter
        ext = Extension67CortexRouter()
        assert ext is not None

    def test_extension_69_loads(self):
        """Test budget check extension loads."""
        import os
        path = "python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py"
        assert os.path.exists(path)

        from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import Extension69CortexCostBudget
        ext = Extension69CortexCostBudget()
        assert ext is not None

    def test_extension_loading_order(self):
        """Test extensions load in correct order (_67_ before _69_)."""
        # This would require integration with actual extension loading system
        # For now, verify files are named correctly
        import os

        files = [
            "python/extensions/message_loop_prompts_before/_67_cortex_router.py",
            "python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py"
        ]

        for f in files:
            assert os.path.exists(f), f"Missing: {f}"

    def test_router_extension_execution(self):
        """Test router extension sets agent data."""
        from python.extensions.message_loop_prompts_before._67_cortex_router import Extension67CortexRouter
        from unittest.mock import Mock

        ext = Extension67CortexRouter()

        # Mock agent
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(return_value=0)
        agent.set_data = Mock()

        # Execute
        import asyncio
        asyncio.run(ext.execute(agent=agent))

        # Verify set_data was called
        assert agent.set_data.called

    def test_budget_extension_execution(self):
        """Test budget extension checks spending."""
        from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import Extension69CortexCostBudget
        from unittest.mock import Mock

        ext = Extension69CortexCostBudget()

        # Mock agent
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(return_value=None)  # No pyramid_id

        # Execute (should return early)
        import asyncio
        asyncio.run(ext.execute(agent=agent))

        # Should not crash
        assert True

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Verification:**
- [ ] All tests passing
- [ ] Extensions load correctly
- [ ] No integration issues

**Commit:** "EXT-003: Add extension integration tests"

**Time Taken:** ___ hours

---

### TASK 8.4: EXT-004 - Performance Impact Analysis (2 hours) 🟡 P2

**File:** `tests/cortex/test_extension_performance.py`

```python
"""Performance impact tests for extensions."""
import time
import pytest

def test_extension_overhead():
    """Test that extensions add <10ms overhead."""

    # This requires integration with full agent loop
    # For now, test extension execution time

    from python.extensions.message_loop_prompts_before._67_cortex_router import Extension67CortexRouter
    from unittest.mock import Mock

    ext = Extension67CortexRouter()

    agent = Mock()
    agent.number = 0
    agent.get_data = Mock(return_value=0)
    agent.set_data = Mock()

    times = []
    for _ in range(100):
        start = time.perf_counter()

        import asyncio
        asyncio.run(ext.execute(agent=agent))

        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

    avg = sum(times) / len(times)
    p99 = sorted(times)[98]

    print(f"Extension _67_ overhead: avg={avg:.2f}ms, p99={p99:.2f}ms")

    # Target: <5ms per extension, <10ms total
    assert p99 < 5.0, f"Extension overhead {p99:.2f}ms exceeds 5ms"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Verification:**
- [ ] Extension overhead <5ms each
- [ ] Total overhead <10ms
- [ ] No performance regression

**Commit:** "EXT-004: Add extension performance impact analysis"

**Time Taken:** ___ hours

---

## ✅ COMPLETION CHECKLIST

- [ ] All 4 tasks completed
- [ ] Both extensions load correctly
- [ ] Router selection working in agent loop
- [ ] Budget alerts working
- [ ] Performance overhead <10ms
- [ ] All tests passing
- [ ] No crashes or errors

**Run:**
```bash
# Check syntax
python -m py_compile python/extensions/message_loop_prompts_before/_67_cortex_router.py
python -m py_compile python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py

# Run tests
pytest tests/cortex/test_extensions.py -v
pytest tests/cortex/test_extension_performance.py -v

# Start server and check logs
python run_ui.py
# Look for: "Extension _67_cortex_router loaded" and "Extension _69_cortex_cost_budget loaded"
```

---

## 📦 DELIVERABLES

1. `python/extensions/message_loop_prompts_before/_67_cortex_router.py`
2. `python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py`
3. `tests/cortex/test_extensions.py`
4. `tests/cortex/test_extension_performance.py`
5. Progress file + handoff to Agent 10

---

## 🎯 SUCCESS CRITERIA

- ✅ Cortex wired into agent loop
- ✅ Router selection happens automatically
- ✅ Budget enforcement active
- ✅ Zero crashes
- ✅ <10ms overhead
- ✅ Agent 10 can verify end-to-end flow

**Extensions are the CONNECTION. Get them right!**

**By decree of the Creator — the All-Seeing and the All-Knowing**
