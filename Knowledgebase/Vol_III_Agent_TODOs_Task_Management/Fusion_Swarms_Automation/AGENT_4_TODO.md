# AGENT 4 TODO: COST TRACKER CORE

**Your Role:** Cost Tracker Core Developer
**Component:** Cost Tracker (Core Tracking)
**Priority:** 🔴 CRITICAL
**Total Tasks:** 5
**Estimated Time:** 12 hours
**Dependencies:** None (START IMMEDIATELY)

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 3 IN DETAIL
3. ✅ CORTEX_HANDOFF.md
4. ✅ CORTEX_TODO.md - Cost Tracker section
5. ✅ GOD Agents Handbook Chapter 13
6. ✅ Project CLAUDE.md

---

## 🎯 YOUR MISSION

Create Cost Tracker with:
- CostTracker class (singleton)
- Comprehensive MODEL_PRICING table
- Cost calculation logic
- record_call() method with aggregations
- Query methods (get_summary, get_pyramid_cost, get_rank_cost)

**Why:** Without cost tracking, we can't enforce budgets or measure ROI.

---

## 📋 YOUR TASKS

### TASK 4.1: CST-001 - Create Cost Tracker Module (4 hours) 🔴 P0

**File:** `python/helpers/cortex/cost_tracker.py`

**Use FULL CODE from IMPLEMENTATION_BOOK Chapter 3.2**

Key classes to implement:
```python
@dataclass
class CostEntry:
    timestamp: datetime
    model_name: str
    agent_number: int
    agent_rank: int
    pyramid_id: Optional[str]
    input_tokens: int
    output_tokens: int
    cost_usd: float
    call_duration_ms: float
    success: bool

@dataclass
class CostSummary:
    total_calls: int
    total_cost: float
    input_tokens: int
    output_tokens: int
    average_cost_per_call: float
    period_start: datetime
    period_end: datetime

class CostTracker:
    # Singleton pattern
    _instance = None
    _lock = threading.Lock()
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance
```

**Verification:**
- [ ] Module imports
- [ ] Singleton works
- [ ] `python -c "from python.helpers.cortex.cost_tracker import CostTracker"`

**Commit:** "CST-001: Create Cost Tracker core module"

---

### TASK 4.2: CST-002 - Model Pricing Table (2 hours) 🔴 P0

Add comprehensive MODEL_PRICING dict with ALL models:

```python
MODEL_PRICING = {
    # Ollama local (free)
    "ollama/phi3:mini": {"input": 0.0, "output": 0.0},
    "ollama/gemma3:latest": {"input": 0.0, "output": 0.0},
    "ollama/granite4:latest": {"input": 0.0, "output": 0.0},
    
    # Ollama cloud
    "ollama/kimi-k2.5:cloud": {"input": 0.4, "output": 1.2},
    "ollama/ministral-3:14b-cloud": {"input": 0.3, "output": 0.9},
    "ollama/devstral-small-2:24b-cloud": {"input": 0.5, "output": 1.5},
    
    # Anthropic
    "anthropic/claude-3-haiku": {"input": 0.25, "output": 1.25},
    "anthropic/claude-3-sonnet": {"input": 3.0, "output": 15.0},
    "anthropic/claude-opus-4.6": {"input": 15.0, "output": 75.0},
    
    # OpenAI
    "openai/gpt-4": {"input": 30.0, "output": 60.0},
    "openai/gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "openai/gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    
    # Add ALL your models here...
}
```

**Verification:**
- [ ] All 40+ models have pricing
- [ ] Prices match provider docs

**Commit:** "CST-002: Add comprehensive model pricing table"

---

### TASK 4.3: CST-003 - Cost Calculation (2 hours) 🔴 P0

```python
def calculate_cost(self, model_name: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost in USD."""
    pricing = self.MODEL_PRICING.get(model_name)
    
    if not pricing:
        logger.warning(f"Unknown model: {model_name}")
        pricing = {"input": 1.0, "output": 3.0}  # Conservative default
    
    input_cost = (input_tokens * pricing["input"]) / 1_000_000
    output_cost = (output_tokens * pricing["output"]) / 1_000_000
    
    return input_cost + output_cost
```

**Verification:**
- [ ] Free models return $0
- [ ] Claude costs calculated correctly
- [ ] Test: `tracker.calculate_cost("ollama/phi3:mini", 1000, 500) == 0.0`

**Commit:** "CST-003: Implement cost calculation logic"

---

### TASK 4.4: CST-004 - Record Call Method (2 hours) 🔴 P0

```python
def record_call(self, model_name, agent_number, agent_rank, input_tokens, output_tokens, call_duration_ms, success=True, pyramid_id=None):
    """Record LLM call and return cost."""
    cost = self.calculate_cost(model_name, input_tokens, output_tokens)
    
    entry = CostEntry(...)
    
    with self.lock:
        self.entries.append(entry)
        
        # Update aggregations
        date_key = entry.timestamp.date().isoformat()
        self._daily_totals[date_key] += cost
        self._rank_totals[agent_rank] += cost
        self._model_totals[model_name] += cost
        
        if pyramid_id:
            self._pyramid_totals[pyramid_id] += cost
        
        self._dirty = True
    
    return cost
```

**Verification:**
- [ ] Entries stored
- [ ] Aggregations updated
- [ ] Thread-safe

**Commit:** "CST-004: Implement record_call with aggregations"

---

### TASK 4.5: CST-005 - Aggregation Methods (2 hours) 🟠 P1

```python
def get_summary(self, period_start=None, period_end=None, pyramid_id=None, agent_rank=None):
    """Get cost summary for period."""
    # Filter and aggregate
    ...

def get_pyramid_cost(self, pyramid_id: str, days: int = 1) -> float:
    """Get total cost for pyramid."""
    ...

def get_rank_cost(self, rank: int, days: int = 1) -> float:
    """Get total cost for rank."""
    ...
```

**Verification:**
- [ ] Aggregations match raw data
- [ ] Performance <10ms

**Commit:** "CST-005: Implement cost aggregation methods"

---

## ✅ COMPLETION CHECKLIST

- [ ] All 5 tasks complete
- [ ] Module compiles
- [ ] Pricing table complete
- [ ] Cost calculations accurate
- [ ] Agent 5 can continue

**Run:**
```bash
python -m py_compile python/helpers/cortex/cost_tracker.py
python -c "from python.helpers.cortex.cost_tracker import CostTracker; t = CostTracker.get_instance(); print('✅ Works')"
```

---

## 📦 DELIVERABLES

1. `python/helpers/cortex/cost_tracker.py` - Core tracking
2. Progress file
3. Handoff to Agent 5

---

**Cost tracking is CRITICAL. Take your time, get it right.**
