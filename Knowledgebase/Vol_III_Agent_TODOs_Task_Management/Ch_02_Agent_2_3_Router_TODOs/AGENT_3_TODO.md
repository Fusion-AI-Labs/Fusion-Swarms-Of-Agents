# AGENT 3 TODO: CORTEX ROUTER COMPLETION

**Your Role:** Router Completion Specialist
**Component:** Cortex Router (Fallback & Testing)
**Priority:** 🔴 CRITICAL
**Total Tasks:** 4
**Estimated Time:** 11 hours
**Dependencies:** RTR-004 (Agent 2 must complete first)

---

## ⚠️ BEFORE YOU START - MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md (2 hours)
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 2 IN DETAIL (1.5 hours)
3. ✅ CORTEX_HANDOFF.md (30 minutes)
4. ✅ CORTEX_TODO.md - Router section (15 minutes)
5. ✅ GOD Agents Handbook Chapter 13 (30 minutes)
6. ✅ Project CLAUDE.md (20 minutes)

---

## 🎯 YOUR MISSION

Complete the Cortex Router with:
- Fallback selection logic (tier escalation)
- Main route() method (orchestrates everything)
- Emergency fallback (never crash)
- Comprehensive unit tests (>85% coverage)
- Performance benchmarks (<50ms p99)

**Why This Matters:** You're completing the BRAIN. Agent 2 built the foundation, you make it production-ready.

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Start before Agent 2 completes RTR-004
- ❌ Skip testing (>85% coverage required)
- ❌ Skip benchmarks (<50ms p99 required)

### DO:
- ✅ Use FULL CODE from IMPLEMENTATION_BOOK Chapter 2
- ✅ Test every method
- ✅ Run performance benchmarks
- ✅ Handle all errors gracefully

---

## 📋 YOUR TASKS

### TASK 3.1: RTR-005 - Fallback Selection Logic (2 hours) 🟠 P1

**WAIT:** Agent 2 must complete RTR-004 first

**What to do:**
Add `_select_fallback()` method to router.py

**Code (from IMPLEMENTATION_BOOK):**
```python
def _select_fallback(
    self,
    original_selection: str,
    context: RoutingContext
) -> Optional[str]:
    """
    Select fallback model if primary fails or low confidence.
    
    Fallback strategy:
    - translated → assisted
    - assisted → native
    - native → different native model
    """
    original_tier = self._get_target_tier(context.agent_rank)
    
    # Tier escalation
    tier_escalation = {
        "translated": "assisted",
        "assisted": "native",
        "native": "native",
    }
    fallback_tier = tier_escalation.get(original_tier, "native")
    
    # Get fallback candidates (exclude original)
    fallback_candidates = self._get_candidates(
        target_tier=fallback_tier,
        cost_budget=self.rank_to_budget.get(context.agent_rank, 0.10) * 2,
        previous_failures=[original_selection]
    )
    
    if not fallback_candidates:
        return self.tier_defaults.get(fallback_tier)
    
    # Select best fallback
    scored = self._score_candidates(fallback_candidates, fallback_tier, context)
    return scored[0][0]
```

**Verification:**
- [ ] Fallback is from higher tier
- [ ] Fallback excludes original model
- [ ] Returns None gracefully if no options

**Commit:** "RTR-005: Implement fallback selection logic"

---

### TASK 3.2: RTR-006 - Main Route Method (3 hours) 🔴 P0

**What to do:**
Implement the main `route()` method that orchestrates everything

**Code (FULL CODE in IMPLEMENTATION_BOOK Chapter 2.3):**
```python
def route(self, context: RoutingContext) -> ModelSelection:
    """Select best model for the given context."""
    try:
        # Step 1: Determine target tier
        target_tier = self._get_target_tier(context.agent_rank)
        cost_budget = self._get_cost_budget(context.agent_rank, context.cost_budget)
        
        # Step 2: Get candidates
        candidates = self._get_candidates(target_tier, cost_budget, context.previous_failures or [])
        
        if not candidates:
            return self._fallback_selection(target_tier, context)
        
        # Step 3: Score candidates
        scored_candidates = self._score_candidates(candidates, target_tier, context)
        
        # Step 4: Select best
        best_model, confidence = scored_candidates[0]
        
        # Step 5: Determine fallback if needed
        fallback = None
        if confidence < self.confidence_threshold:
            fallback = self._select_fallback(best_model, context)
        
        # Step 6: Estimate cost
        estimated_cost = self._estimate_cost(best_model)
        
        # Step 7: Build selection
        selection = ModelSelection(
            model_name=best_model,
            confidence=confidence,
            reasoning=self._generate_reasoning(best_model, target_tier, confidence, len(candidates)),
            fallback_model=fallback,
            estimated_cost=estimated_cost,
            tier=target_tier
        )
        
        logger.info(f"Selected {best_model} for R{context.agent_rank} (confidence: {confidence:.1f}%)")
        return selection
        
    except Exception as e:
        logger.error(f"Router error: {e}", exc_info=True)
        return self._emergency_fallback(context)

def _estimate_cost(self, model_name: str) -> float:
    """Estimate cost for this model."""
    if self.cost_tracker:
        return self.cost_tracker.get_average_cost(model_name)
    
    profile = self.registry.get_profile(model_name)
    if profile:
        return profile.average_cost
    
    return 0.001

def _generate_reasoning(self, model: str, tier: str, confidence: float, num_candidates: int) -> str:
    """Generate human-readable reasoning."""
    return f"Selected {model} from {tier} tier with {confidence:.1f}% confidence. Evaluated {num_candidates} candidates."

def _fallback_selection(self, target_tier: str, context: RoutingContext) -> ModelSelection:
    """Fallback when no candidates available."""
    default_model = self.tier_defaults.get(target_tier, "anthropic/claude-3-haiku")
    return ModelSelection(
        model_name=default_model,
        confidence=50.0,
        reasoning=f"Fallback to tier default (no candidates available)",
        fallback_model=None,
        estimated_cost=self._estimate_cost(default_model),
        tier=target_tier
    )

def _emergency_fallback(self, context: RoutingContext) -> ModelSelection:
    """Emergency fallback when router fails."""
    emergency_model = "anthropic/claude-3-haiku"
    return ModelSelection(
        model_name=emergency_model,
        confidence=0.0,
        reasoning="Emergency fallback due to router error",
        fallback_model="anthropic/claude-opus-4.6",
        estimated_cost=0.05,
        tier="native"
    )
```

**Verification:**
- [ ] Returns ModelSelection for all ranks R0-R5
- [ ] Never crashes (emergency fallback works)
- [ ] Logs useful debugging info
- [ ] Test manually with different contexts

**Commit:** "RTR-006: Implement main route method with error handling"

---

### TASK 3.3: RTR-007 - Router Unit Tests (4 hours) 🔴 P0

**What to do:**
Create comprehensive unit tests

**File:** `tests/cortex/test_router.py`

**Code (FULL CODE in IMPLEMENTATION_BOOK Chapter 2.4):**
```python
"""Unit tests for Cortex Router."""
import pytest
from python.helpers.cortex.router import CortexRouter, RoutingContext, ModelSelection
from python.helpers.cortex.registry import CapabilityRegistry

class TestCortexRouter:
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        registry = CapabilityRegistry.get_instance()
        registry.record_outcome("ollama/phi3:mini", "success")
        registry.record_outcome("ollama/kimi-k2.5:cloud", "success")
        registry.record_outcome("anthropic/claude-3-haiku", "success")
        return registry
    
    def test_router_initialization(self, router):
        assert router is not None
        assert router.registry is not None
        assert router.confidence_threshold == 60.0
    
    def test_rank_to_tier_mapping(self, router):
        assert router._get_target_tier(0) == "translated"
        assert router._get_target_tier(5) == "native"
    
    def test_rank_to_budget_mapping(self, router):
        assert router._get_cost_budget(0, None) == 0.001
        assert router._get_cost_budget(5, None) == 0.10
    
    def test_custom_budget_override(self, router):
        assert router._get_cost_budget(0, 0.05) == 0.05
    
    def test_route_r0_selects_translated(self, router, mock_registry):
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        assert selection.tier == "translated"
    
    def test_route_r5_selects_native(self, router, mock_registry):
        context = RoutingContext(agent_rank=5)
        selection = router.route(context)
        assert selection.tier == "native"
    
    def test_confidence_between_0_100(self, router, mock_registry):
        confidence = router._calculate_confidence("ollama/phi3:mini", "translated", 0)
        assert 0 <= confidence <= 100
    
    def test_previous_failures_excluded(self, router, mock_registry):
        context = RoutingContext(agent_rank=0, previous_failures=["ollama/phi3:mini"])
        selection = router.route(context)
        assert selection.model_name != "ollama/phi3:mini"
    
    def test_emergency_fallback(self, router):
        context = RoutingContext(agent_rank=999)  # Invalid
        selection = router.route(context)
        assert selection.model_name is not None
        assert selection.confidence <= 50

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.router"])
```

**Verification:**
- [ ] All tests passing
- [ ] Coverage >85%
- [ ] Run: `pytest tests/cortex/test_router.py -v --cov`

**Commit:** "RTR-007: Add comprehensive router unit tests"

---

### TASK 3.4: RTR-008 - Performance Benchmarks (2 hours) 🟠 P1

**What to do:**
Create performance benchmark suite

**File:** `tests/cortex/benchmark_router.py`

**Code (from IMPLEMENTATION_BOOK Chapter 2.5):**
```python
"""Performance benchmarks for Router."""
import time
import statistics
from python.helpers.cortex.router import CortexRouter, RoutingContext

def benchmark_routing_latency():
    """Measure routing latency for 1000 calls."""
    router = CortexRouter()
    latencies = []
    
    for i in range(1000):
        context = RoutingContext(agent_rank=i % 6)
        
        start = time.perf_counter()
        selection = router.route(context)
        end = time.perf_counter()
        
        latencies.append((end - start) * 1000)  # ms
    
    p50 = statistics.median(latencies)
    p99 = statistics.quantiles(latencies, n=100)[98]
    mean = statistics.mean(latencies)
    
    print("Router Latency Benchmarks:")
    print(f"  Mean: {mean:.2f}ms")
    print(f"  p50:  {p50:.2f}ms")
    print(f"  p99:  {p99:.2f}ms")
    
    assert p99 < 50.0, f"p99 {p99:.2f}ms exceeds 50ms"
    print("✅ Performance targets met")

if __name__ == "__main__":
    benchmark_routing_latency()
```

**Verification:**
- [ ] p99 latency <50ms
- [ ] Run: `python tests/cortex/benchmark_router.py`

**Commit:** "RTR-008: Add router performance benchmarks"

---

## ✅ COMPLETION CHECKLIST

- [ ] All 4 tasks completed
- [ ] Router complete and functional
- [ ] All unit tests passing (>85% coverage)
- [ ] Performance: p99 <50ms
- [ ] No crashes (emergency fallback works)
- [ ] Code quality: pylint >9.0

**Run:**
```bash
python -m py_compile python/helpers/cortex/router.py
pytest tests/cortex/test_router.py -v --cov
python tests/cortex/benchmark_router.py
pylint python/helpers/cortex/router.py
```

---

## 📦 DELIVERABLES

1. `python/helpers/cortex/router.py` - COMPLETE router
2. `tests/cortex/test_router.py` - Unit tests
3. `tests/cortex/benchmark_router.py` - Benchmarks
4. Progress file + handoff to Agent 10

---

## 🎯 SUCCESS CRITERIA

- ✅ Router production-ready
- ✅ All agents (2,7,8) can use it
- ✅ Performance validated
- ✅ Never crashes

**The BRAIN is complete. Good work!**
