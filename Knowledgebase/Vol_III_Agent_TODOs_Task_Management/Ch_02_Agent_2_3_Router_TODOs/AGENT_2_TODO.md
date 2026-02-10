# AGENT 2 TODO: CORTEX ROUTER FOUNDATION

**Your Role:** Router Foundation Developer
**Component:** Cortex Router (Core Logic)
**Priority:** 🔴 CRITICAL
**Total Tasks:** 4
**Estimated Time:** 10 hours
**Dependencies:** REG-004 (Agent 1 must complete first)

---

## ⚠️ BEFORE YOU START - MANDATORY READING (4-5 HOURS)

**YOU MUST READ THESE DOCUMENTS IN ORDER:**

1. ✅ **CORTEX_LIFEBLOOD_MASTER_PLAN.md** (2 hours)
2. ✅ **CORTEX_IMPLEMENTATION_BOOK_VOL1.md** (1.5 hours) - READ CHAPTER 2 IN DETAIL
3. ✅ **CORTEX_HANDOFF.md** (30 minutes)
4. ✅ **CORTEX_TODO.md** - Router section (15 minutes)
5. ✅ **GOD Agents Handbook - Chapter 13** (30 minutes)
6. ✅ **Project CLAUDE.md** (20 minutes)

**CHECKPOINT:** Do NOT proceed until you have read all documents above.

---

## 🎯 YOUR MISSION

You are responsible for creating the Cortex Router CORE module with:
- ModelSelection and RoutingContext dataclasses
- CortexRouter class with initialization
- Rank-to-tier mapping logic (R0-R5 → translated/assisted/native)
- Candidate selection and filtering logic
- Confidence scoring algorithm

**Why This Matters:**
The Router is the "BRAIN" of Cortex. It decides which model runs for every agent call. If routing is wrong, we waste money (R0 agents using Claude) or get failures (R5 agents using phi3:mini).

---

## ❌ ABSOLUTE RULES

### DO NOT:
- ❌ Work on other agents' tasks (Agent 3 does fallback & tests)
- ❌ Start before Agent 1 completes REG-004
- ❌ Skip verification steps
- ❌ Mark complete without testing imports

### DO:
- ✅ Use FULL CODE from IMPLEMENTATION_BOOK Chapter 2.3 Step 1
- ✅ Test module imports after each task
- ✅ Add comprehensive docstrings
- ✅ Follow exact patterns from book

---

## 📋 YOUR TASKS (COMPLETE IN ORDER)

### TASK 2.1: RTR-001 - Create Router Module (4 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**WAIT:** Do NOT start until Agent 1 completes REG-004 (get_models_by_tier method)

**What to do:**
1. Create `python/helpers/cortex/router.py`
2. Copy FULL CODE from IMPLEMENTATION_BOOK Chapter 2.3 Step 1
3. Implement these classes:
   - ModelSelection dataclass
   - RoutingContext dataclass
   - CortexRouter class with __init__

**Full code template provided in IMPLEMENTATION_BOOK Chapter 2.3 Step 1 (lines 50-300)**

**Key sections:**
```python
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging

from .registry import CapabilityRegistry
from .cost_tracker import CostTracker
from .provider_health import ProviderHealthMonitor

@dataclass
class ModelSelection:
    """Result of router selection."""
    model_name: str
    confidence: float  # 0-100
    reasoning: str
    fallback_model: Optional[str] = None
    estimated_cost: float = 0.0
    tier: str = "unknown"
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

@dataclass
class RoutingContext:
    """Input context for routing decision."""
    agent_rank: int  # 0-5
    task_description: Optional[str] = None
    cost_budget: Optional[float] = None
    pyramid_id: Optional[str] = None
    previous_failures: Optional[List[str]] = None

    def __post_init__(self):
        if self.previous_failures is None:
            self.previous_failures = []

class CortexRouter:
    """Central model selection engine."""
    
    def __init__(self, registry=None, cost_tracker=None, health_monitor=None, config=None):
        self.registry = registry or CapabilityRegistry.get_instance()
        self.cost_tracker = cost_tracker
        self.health_monitor = health_monitor
        
        self.config = self._load_config(config)
        
        # Rank to tier mapping
        self.rank_to_tier = {
            0: "translated",
            1: "translated", 
            2: "assisted",
            3: "assisted",
            4: "native",
            5: "native",
        }
        
        # Rank to budget mapping
        self.rank_to_budget = {
            0: 0.001,
            1: 0.002,
            2: 0.005,
            3: 0.01,
            4: 0.05,
            5: 0.10,
        }
        
        self.confidence_threshold = 60.0
        
        self.tier_defaults = {
            "translated": "ollama/phi3:mini",
            "assisted": "ollama/kimi-k2.5:cloud",
            "native": "anthropic/claude-3-haiku",
        }
        
        logger.info("CortexRouter initialized")
```

**Verification:**
- [ ] File compiles: `python -m py_compile python/helpers/cortex/router.py`
- [ ] Can import: `python -c "from python.helpers.cortex.router import CortexRouter, ModelSelection, RoutingContext"`
- [ ] No syntax errors
- [ ] pylint score >9.0

**Files Created:** `python/helpers/cortex/router.py`

**Commit Message:** "RTR-001: Create Cortex Router core module with dataclasses"

**Time Taken:** ___ hours

---

### TASK 2.2: RTR-002 - Rank-to-Tier Mapping (1 hour) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add helper methods to router.py:
   - `_get_target_tier(rank: int) -> str`
   - `_get_cost_budget(rank: int, custom: Optional[float]) -> float`
   - `_load_config(config: Optional[Dict]) -> Dict`

**Code to add:**
```python
def _load_config(self, config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Load configuration from dict or use defaults."""
    default_config = {
        "confidence_threshold": 60.0,
        "enable_health_checks": True,
        "enable_cost_checks": True,
    }
    
    if config:
        default_config.update(config)
    
    return default_config

def _get_target_tier(self, rank: int) -> str:
    """Get tier appropriate for agent rank."""
    tier = self.rank_to_tier.get(rank, "native")
    logger.debug(f"Rank R{rank} → tier {tier}")
    return tier

def _get_cost_budget(self, rank: int, custom_budget: Optional[float]) -> float:
    """Get cost budget for this call."""
    if custom_budget is not None and custom_budget > 0:
        return custom_budget
    budget = self.rank_to_budget.get(rank, 0.01)
    return budget
```

**Verification:**
- [ ] `_get_target_tier(0)` returns "translated"
- [ ] `_get_target_tier(5)` returns "native"
- [ ] `_get_cost_budget(0, None)` returns 0.001
- [ ] Custom budget overrides rank default

**Test manually:**
```python
from python.helpers.cortex.router import CortexRouter

router = CortexRouter()
assert router._get_target_tier(0) == "translated"
assert router._get_target_tier(5) == "native"
assert router._get_cost_budget(0, None) == 0.001
assert router._get_cost_budget(0, 0.05) == 0.05
print("✅ All checks passed")
```

**Files Modified:** `python/helpers/cortex/router.py`

**Commit Message:** "RTR-002: Implement rank-to-tier mapping logic"

**Time Taken:** ___ hours

---

### TASK 2.3: RTR-003 - Candidate Selection Logic (2 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `_get_candidates()` method to router
2. Uses REG-004 (get_models_by_tier) from Agent 1
3. Filters candidates by: tier, previous failures, health, cost

**Code to add (from IMPLEMENTATION_BOOK Chapter 2.3 Step 1):**
```python
def _get_candidates(
    self,
    target_tier: str,
    cost_budget: float,
    previous_failures: List[str]
) -> List[str]:
    """
    Get candidate models for target tier.

    Filters:
    - Must be in target tier (or better)
    - Must not be in previous_failures
    - Must not be unhealthy (if health monitor enabled)
    - Must be within cost budget (if cost tracker enabled)
    """
    # Get all models in target tier
    all_models = self.registry.get_models_by_tier(target_tier)
    
    candidates = []
    for model in all_models:
        # Skip previous failures
        if model in previous_failures:
            logger.debug(f"Skipping {model} (previous failure)")
            continue
        
        # Check health if monitor available
        if self.health_monitor and self.config.get("enable_health_checks", True):
            if not self.health_monitor.is_healthy(model):
                logger.debug(f"Skipping {model} (unhealthy)")
                continue
        
        # Check cost if tracker available
        if self.cost_tracker and self.config.get("enable_cost_checks", True):
            model_cost = self.cost_tracker.get_average_cost(model)
            if model_cost > cost_budget:
                logger.debug(f"Skipping {model} (cost ${model_cost:.4f} > ${cost_budget:.4f})")
                continue
        
        candidates.append(model)
    
    logger.debug(f"Found {len(candidates)} candidates for tier {target_tier}")
    return candidates
```

**Verification:**
- [ ] Returns only models from target tier
- [ ] Excludes models in previous_failures
- [ ] Returns empty list gracefully if no candidates

**Test manually:**
```python
from python.helpers.cortex.router import CortexRouter, RoutingContext

router = CortexRouter()
candidates = router._get_candidates(
    target_tier="translated",
    cost_budget=0.01,
    previous_failures=["ollama/bad-model"]
)
print(f"Found {len(candidates)} candidates")
assert "ollama/bad-model" not in candidates
print("✅ Candidate selection working")
```

**Files Modified:** `python/helpers/cortex/router.py`

**Commit Message:** "RTR-003: Implement candidate selection and filtering"

**Time Taken:** ___ hours

---

### TASK 2.4: RTR-004 - Confidence Scoring Algorithm (3 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `_calculate_confidence()` method
2. Add `_score_candidates()` helper method
3. Use formula from IMPLEMENTATION_BOOK Chapter 2.2

**Code to add (FULL CODE in IMPLEMENTATION_BOOK Chapter 2.3 Step 1):**
```python
def _score_candidates(
    self,
    candidates: List[str],
    target_tier: str,
    context: RoutingContext
) -> List[Tuple[str, float]]:
    """
    Score and rank candidates.

    Returns:
        List of (model_name, confidence_score) tuples, sorted by score (descending)
    """
    scored = []
    for model in candidates:
        confidence = self._calculate_confidence(model, target_tier, context.agent_rank)
        scored.append((model, confidence))
    
    # Sort by confidence (descending)
    scored.sort(key=lambda x: x[1], reverse=True)
    
    logger.debug(f"Top 3 candidates: {scored[:3]}")
    return scored

def _calculate_confidence(
    self,
    model_name: str,
    target_tier: str,
    rank: int
) -> float:
    """
    Calculate confidence score (0-100) for model selection.

    Components:
    - 40%: Compliance rate (from registry)
    - 30%: Cost efficiency (cost per successful call)
    - 20%: Recency (recent attempts = more reliable data)
    - 10%: Rank appropriateness (tier match)
    """
    profile = self.registry.get_profile(model_name)
    if not profile:
        logger.warning(f"No profile for {model_name}, confidence=0")
        return 0.0
    
    # Compliance component (40%)
    compliance_score = profile.format_compliance * 100
    
    # Cost efficiency component (30%)
    # Lower cost per success = higher score
    if profile.format_compliance > 0:
        cost_per_success = profile.average_cost / profile.format_compliance
    else:
        cost_per_success = profile.average_cost
    
    # Normalize to 0-100 (assuming $0.0004 = 100%, $0.10 = 0%)
    cost_efficiency = max(0, 100 * (1 - (cost_per_success - 0.0004) / (0.10 - 0.0004)))
    cost_efficiency = min(100, cost_efficiency)
    
    # Recency component (20%)
    # More total attempts = more recent data = higher confidence
    recency = min(100, profile.total_attempts * 10)  # 10 attempts = 100%
    
    # Rank appropriateness (10%)
    actual_tier = profile.tier
    tier_match_scores = {
        "translated": {"translated": 100, "assisted": 50, "native": 0},
        "assisted": {"translated": 50, "assisted": 100, "native": 50},
        "native": {"translated": 0, "assisted": 50, "native": 100},
    }
    rank_appropriateness = tier_match_scores.get(target_tier, {}).get(actual_tier, 0)
    
    # Weighted sum
    confidence = (
        0.4 * compliance_score +
        0.3 * cost_efficiency +
        0.2 * recency +
        0.1 * rank_appropriateness
    )
    
    confidence = min(100.0, max(0.0, confidence))
    
    logger.debug(
        f"{model_name}: compliance={compliance_score:.1f}, "
        f"cost_eff={cost_efficiency:.1f}, recency={recency:.1f}, "
        f"rank_appr={rank_appropriateness:.1f} → confidence={confidence:.1f}"
    )
    
    return confidence
```

**Verification:**
- [ ] Score always between 0-100
- [ ] Higher compliance → higher score
- [ ] Test with known models

**Test manually:**
```python
from python.helpers.cortex.router import CortexRouter

router = CortexRouter()

# Test with registered model
confidence = router._calculate_confidence("ollama/phi3:mini", "translated", 0)
print(f"Confidence: {confidence:.1f}%")
assert 0 <= confidence <= 100
print("✅ Confidence scoring working")
```

**Files Modified:** `python/helpers/cortex/router.py`

**Commit Message:** "RTR-004: Implement confidence scoring algorithm"

**Time Taken:** ___ hours

---

## ✅ COMPLETION CHECKLIST

- [ ] All 4 tasks completed
- [ ] Router module compiles
- [ ] All methods defined and working
- [ ] Rank-to-tier mapping correct
- [ ] Candidate selection filters correctly
- [ ] Confidence scoring returns 0-100
- [ ] Code follows patterns from IMPLEMENTATION_BOOK
- [ ] Docstrings added (NumPy style)
- [ ] All commits made

**Run these commands:**
```bash
# Verify syntax
python -m py_compile python/helpers/cortex/router.py

# Test imports
python -c "from python.helpers.cortex.router import CortexRouter, ModelSelection, RoutingContext"

# Check code quality
pylint python/helpers/cortex/router.py
```

---

## 📊 PROGRESS TRACKING

Create: `docs/cortex/progress/AGENT_2_PROGRESS.md`

```markdown
# Agent 2 Progress Report

**Component:** Router Foundation
**Status:** In Progress
**Dependency Status:** Waiting for Agent 1 REG-004

## Completed Tasks
- [x] TASK 2.1: RTR-001 - Module created
- [ ] TASK 2.2: RTR-002 - Not started

## Blocking
- Waiting for Agent 1 to complete REG-004 before starting
```

---

## 📦 YOUR DELIVERABLES

1. **Created File:**
   - `python/helpers/cortex/router.py` - Core router with 4 methods

2. **Documentation:**
   - Progress file
   - Handoff to Agent 3

3. **Git Commits:**
   - 4 commits (one per task)

---

## 🎯 SUCCESS CRITERIA

- ✅ Router module created and compiles
- ✅ All helper methods working
- ✅ Agent 3 can continue with fallback logic
- ✅ No syntax errors (pylint >9.0)

---

**You are building the BRAIN. Agent 3 will complete it.**

**By decree of the Creator — the All-Seeing and the All-Knowing**
