# AGENT 1 TODO: REGISTRY ENHANCEMENTS

**Your Role:** Registry Enhancement Specialist
**Component:** Model Capability Registry
**Priority:** 🔴 CRITICAL
**Total Tasks:** 12
**Estimated Time:** 18 hours
**Dependencies:** None (START IMMEDIATELY)

---

## ⚠️ BEFORE YOU START - MANDATORY READING (4-5 HOURS)

**YOU MUST READ THESE DOCUMENTS IN ORDER:**

1. ✅ **CORTEX_LIFEBLOOD_MASTER_PLAN.md** (2 hours)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Parts 1-5 (Vision, Architecture, Integration, Rollout, TODO)

2. ✅ **CORTEX_IMPLEMENTATION_BOOK_VOL1.md** (1.5 hours)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Chapter 6 (Registry Enhancements) IN DETAIL
   - Skim: Chapters 1-5, 7-11

3. ✅ **CORTEX_HANDOFF.md** (30 minutes)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: ALL sections

4. ✅ **CORTEX_TODO.md** (15 minutes)
   - Location: `docs/Fusion_Swarms_Automation/`
   - Read: Section 1 (Registry Enhancements)

5. ✅ **GOD Agents Handbook - Chapter 13** (30 minutes)
   - File: `docs/Book/BOOK_2_The_GOD_Agents_Handbook.md`
   - Search for: "Chapter 13: Model Cortex"

6. ✅ **Project CLAUDE.md** (20 minutes)
   - File: `/mnt/My_System_Backup/0_Fusion_Swarms_Of_Agents/CLAUDE.md`
   - Read: Build rules and patterns

**CHECKPOINT:** Do NOT proceed until you have read all documents above.

---

## 🎯 YOUR MISSION

You are responsible for enhancing the existing Model Capability Registry with:
- Thread-safe persistence (CRITICAL for multi-agent concurrency)
- Lazy saving (reduce disk I/O by 90%)
- Multi-pyramid support (different profiles per pyramid)
- Confidence score calculation
- Automatic tier reclassification
- Export/import APIs
- Historical performance tracking
- Comprehensive testing (>90% coverage)

**Why This Matters:**
The Registry is the HEART of Cortex. Every other component depends on it. If the Registry has race conditions or data corruption, the entire system fails.

---

## ❌ ABSOLUTE RULES (VIOLATION = REJECTION)

### DO NOT:
- ❌ Work on other agents' tasks
- ❌ Modify files not assigned to you
- ❌ Skip any task
- ❌ Mark tasks complete without tests
- ❌ Freelance or improvise
- ❌ Make architectural changes
- ❌ Continue if blocked

### DO:
- ✅ Follow IMPLEMENTATION_BOOK Chapter 6 EXACTLY
- ✅ Complete ALL 12 tasks in order
- ✅ Write unit tests for everything
- ✅ Achieve >90% test coverage
- ✅ Add docstrings (NumPy style)
- ✅ Report blockers immediately
- ✅ Update progress file after each task

---

## 📋 YOUR TASKS (COMPLETE IN ORDER)

### TASK 1.1: REG-001 - Thread-Safe Persistence (2 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Open `python/helpers/cortex/registry.py`
2. Add `import threading` at top
3. Add `self.lock = threading.Lock()` to `__init__`
4. Wrap ALL `self.profiles` dict access with `with self.lock:`
5. Wrap ALL file I/O with `with self.lock:`
6. Test with 100 concurrent threads

**Code to add:**
```python
import threading

class CapabilityRegistry:
    def __init__(self):
        # ... existing code ...
        self.lock = threading.Lock()

    def record_outcome(self, model_name, outcome):
        with self.lock:
            # existing record_outcome code
            pass

    def get_profile(self, model_name):
        with self.lock:
            # existing get_profile code
            pass

    # Do the same for all methods that access self.profiles
```

**Verification:**
- [ ] Run concurrent test (100 threads)
- [ ] No race conditions detected
- [ ] No data corruption
- [ ] pylint score >9.0

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-001: Add thread-safe persistence to registry"

**Time Taken:** ___ hours

---

### TASK 1.2: REG-002 - Lazy Saving Implementation (1.5 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Open `python/helpers/cortex/registry.py`
2. Add `self._dirty = False` to `__init__`
3. Add `self._last_save = datetime.now(UTC)` to `__init__`
4. Set `self._dirty = True` whenever profiles updated
5. In `_save()`, only save if `self._dirty == True`
6. After save, set `self._dirty = False`
7. Save max every 30 seconds

**Code to add:**
```python
from datetime import datetime, timedelta

class CapabilityRegistry:
    def __init__(self):
        # ... existing code ...
        self._dirty = False
        self._last_save = datetime.now(UTC)
        self._save_interval = timedelta(seconds=30)

    def record_outcome(self, model_name, outcome):
        with self.lock:
            # ... existing code ...
            self._dirty = True

            # Check if we should save
            if (datetime.now(UTC) - self._last_save) > self._save_interval:
                self._save()

    def _save(self):
        if not self._dirty:
            return

        with self.lock:
            # ... existing save code ...
            self._dirty = False
            self._last_save = datetime.now(UTC)
```

**Verification:**
- [ ] 1000 updates → only 1-2 disk writes
- [ ] I/O reduced by >90%
- [ ] Data persists correctly

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-002: Implement lazy saving with dirty flag"

**Time Taken:** ___ hours

---

### TASK 1.3: REG-003 - Multi-Pyramid Support (2 hours) 🟠 P1

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `pyramid_id: Optional[str] = None` to CapabilityProfile dataclass
2. Modify storage: key becomes `f"{pyramid_id}:{model_name}"` instead of just `model_name`
3. Add `get_profile_for_pyramid(model, pyramid_id)` method
4. Add pyramid filtering to existing query methods

**Code to add:**
```python
@dataclass
class CapabilityProfile:
    # ... existing fields ...
    pyramid_id: Optional[str] = None

class CapabilityRegistry:
    def get_profile_for_pyramid(self, model_name: str, pyramid_id: str) -> Optional[CapabilityProfile]:
        """Get profile for specific pyramid."""
        key = f"{pyramid_id}:{model_name}" if pyramid_id else model_name
        with self.lock:
            return self.profiles.get(key)

    def record_outcome(self, model_name: str, outcome: str, pyramid_id: Optional[str] = None):
        """Record outcome for specific pyramid."""
        key = f"{pyramid_id}:{model_name}" if pyramid_id else model_name
        with self.lock:
            if key not in self.profiles:
                self.profiles[key] = CapabilityProfile(
                    model_name=model_name,
                    pyramid_id=pyramid_id
                )
            # ... rest of existing code ...
```

**Verification:**
- [ ] Can store different profiles for same model in different pyramids
- [ ] `get_profile_for_pyramid()` returns correct profile
- [ ] Existing code still works (backward compatible)

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-003: Add multi-pyramid support to registry"

**Time Taken:** ___ hours

---

### TASK 1.4: REG-004 - Get Models By Tier Method (0.5 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `get_models_by_tier(tier: str) -> List[str]` method
2. Filter `self.profiles` by tier
3. Return list of model names

**Code to add:**
```python
def get_models_by_tier(self, tier: str) -> List[str]:
    """
    Get all models in the specified tier.

    Args:
        tier: One of "native", "assisted", "translated", "hopeless"

    Returns:
        List of model names in that tier
    """
    models = []
    with self.lock:
        for model_name, profile in self.profiles.items():
            if profile.tier == tier:
                models.append(model_name)

    logger.debug(f"Found {len(models)} models in tier {tier}")
    return models
```

**Verification:**
- [ ] Returns correct models for "native" tier
- [ ] Returns correct models for "translated" tier
- [ ] Returns empty list for unknown tier

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-004: Add get_models_by_tier method"

**Time Taken:** ___ hours

---

### TASK 1.5: REG-005 - Confidence Score Calculation (2 hours) 🟠 P1

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `get_confidence_score(model: str) -> float` method
2. Calculate based on: compliance (40%), cost efficiency (30%), recency (20%), tier match (10%)
3. Return 0-100 score

**Code to add:**
```python
def get_confidence_score(self, model_name: str, target_tier: str = None) -> float:
    """
    Calculate confidence score (0-100) for model.

    Components:
    - 40%: Compliance rate
    - 30%: Cost efficiency
    - 20%: Recency (more attempts = more data)
    - 10%: Tier appropriateness
    """
    profile = self.get_profile(model_name)
    if not profile:
        return 0.0

    # Compliance (40%)
    compliance_score = profile.format_compliance * 100

    # Cost efficiency (30%)
    # Lower cost per success = higher score
    if profile.format_compliance > 0:
        cost_per_success = profile.average_cost / profile.format_compliance
    else:
        cost_per_success = profile.average_cost

    # Normalize: $0.0004 = 100%, $0.10 = 0%
    cost_efficiency = max(0, 100 * (1 - (cost_per_success - 0.0004) / (0.10 - 0.0004)))
    cost_efficiency = min(100, cost_efficiency)

    # Recency (20%)
    # More attempts = more recent = higher confidence
    recency = min(100, profile.total_attempts * 10)

    # Tier appropriateness (10%)
    if target_tier:
        tier_match = {
            "translated": {"translated": 100, "assisted": 50, "native": 0},
            "assisted": {"translated": 50, "assisted": 100, "native": 50},
            "native": {"translated": 0, "assisted": 50, "native": 100},
        }
        tier_score = tier_match.get(target_tier, {}).get(profile.tier, 0)
    else:
        tier_score = 100

    # Weighted sum
    confidence = (
        0.4 * compliance_score +
        0.3 * cost_efficiency +
        0.2 * recency +
        0.1 * tier_score
    )

    return min(100.0, max(0.0, confidence))
```

**Verification:**
- [ ] Score always between 0-100
- [ ] Higher compliance → higher score
- [ ] Recent models → higher score

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-005: Add confidence score calculation"

**Time Taken:** ___ hours

---

### TASK 1.6: REG-006 - Model Promotion/Demotion (2 hours) 🟡 P2

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `check_tier_reclassification(model: str)` method
2. Check if compliance crosses tier thresholds
3. Update tier if needed
4. Log tier changes

**Code to add:**
```python
def check_tier_reclassification(self, model_name: str):
    """
    Check if model should be reclassified to different tier.

    Thresholds:
    - ≥85% compliance → native tier
    - ≥40% compliance → assisted tier
    - ≥10% compliance → translated tier
    - <10% compliance → hopeless tier
    """
    profile = self.get_profile(model_name)
    if not profile:
        return

    old_tier = profile.tier
    compliance = profile.format_compliance

    # Determine new tier
    if compliance >= 0.85:
        new_tier = "native"
    elif compliance >= 0.40:
        new_tier = "assisted"
    elif compliance >= 0.10:
        new_tier = "translated"
    else:
        new_tier = "hopeless"

    # Update if changed
    if old_tier != new_tier:
        with self.lock:
            profile.tier = new_tier
            self._dirty = True

        logger.info(
            f"Model {model_name} reclassified: {old_tier} → {new_tier} "
            f"(compliance: {compliance:.1%})"
        )
```

**Verification:**
- [ ] Model promoted after 10 consecutive successes
- [ ] Model demoted after 10 consecutive failures
- [ ] Tier changes logged

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-006: Add automatic tier reclassification"

**Time Taken:** ___ hours

---

### TASK 1.7: REG-007 - Registry Export API (1 hour) 🟡 P2

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `export_registry() -> dict` method
2. Return all profiles as dict
3. Include metadata

**Code to add:**
```python
def export_registry(self) -> dict:
    """Export all profiles as dict."""
    with self.lock:
        return {
            "version": "1.0",
            "exported_at": datetime.now(UTC).isoformat(),
            "profiles": {
                model: {
                    "tier": profile.tier,
                    "format_compliance": profile.format_compliance,
                    "total_attempts": profile.total_attempts,
                    "successful_calls": profile.successful_calls,
                    "average_cost": profile.average_cost,
                    "pyramid_id": profile.pyramid_id,
                }
                for model, profile in self.profiles.items()
            }
        }
```

**Verification:**
- [ ] Export returns valid JSON
- [ ] All profiles included

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-007: Add registry export API"

**Time Taken:** ___ hours

---

### TASK 1.8: REG-008 - Registry Import API (1 hour) 🟡 P2

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `import_registry(data: dict)` method
2. Validate format
3. Merge with existing profiles

**Code to add:**
```python
def import_registry(self, data: dict):
    """Import profiles from dict."""
    if data.get("version") != "1.0":
        logger.warning("Unknown registry version")
        return

    with self.lock:
        for model, profile_data in data.get("profiles", {}).items():
            # Create or update profile
            if model not in self.profiles:
                self.profiles[model] = CapabilityProfile(model_name=model)

            # Update fields
            profile = self.profiles[model]
            profile.tier = profile_data.get("tier", profile.tier)
            profile.format_compliance = profile_data.get("format_compliance", profile.format_compliance)
            # ... update other fields ...

        self._dirty = True

    logger.info(f"Imported {len(data.get('profiles', {}))} profiles")
```

**Verification:**
- [ ] Import from export works
- [ ] No data loss

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-008: Add registry import API"

**Time Taken:** ___ hours

---

### TASK 1.9: REG-009 - Model Comparison API (1.5 hours) 🟢 P3

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `compare_models(model1, model2) -> dict` method
2. Return side-by-side comparison

**Code to add:**
```python
def compare_models(self, model1: str, model2: str) -> dict:
    """Compare two models side-by-side."""
    p1 = self.get_profile(model1)
    p2 = self.get_profile(model2)

    return {
        "model1": model1,
        "model2": model2,
        "comparison": {
            "tier": (p1.tier if p1 else "unknown", p2.tier if p2 else "unknown"),
            "compliance": (p1.format_compliance if p1 else 0, p2.format_compliance if p2 else 0),
            "avg_cost": (p1.average_cost if p1 else 0, p2.average_cost if p2 else 0),
            "attempts": (p1.total_attempts if p1 else 0, p2.total_attempts if p2 else 0),
        },
        "winner": self._determine_winner(p1, p2)
    }

def _determine_winner(self, p1, p2):
    """Determine which model is better overall."""
    if not p1:
        return "model2"
    if not p2:
        return "model1"

    # Higher compliance wins
    if p1.format_compliance > p2.format_compliance:
        return "model1"
    elif p2.format_compliance > p1.format_compliance:
        return "model2"

    # If tied, lower cost wins
    if p1.average_cost < p2.average_cost:
        return "model1"
    else:
        return "model2"
```

**Verification:**
- [ ] Comparison includes all metrics
- [ ] Winner determination logical

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-009: Add model comparison API"

**Time Taken:** ___ hours

---

### TASK 1.10: REG-010 - Historical Performance Tracking (3 hours) 🟡 P2

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Add `recent_outcomes: List[str]` field to CapabilityProfile (max 100)
2. Store last 100 outcomes per model
3. Add `get_recent_outcomes(model, limit)` method

**Code to add:**
```python
from collections import deque

@dataclass
class CapabilityProfile:
    # ... existing fields ...
    recent_outcomes: deque = field(default_factory=lambda: deque(maxlen=100))

class CapabilityRegistry:
    def record_outcome(self, model_name, outcome):
        with self.lock:
            # ... existing code ...

            # Store outcome
            profile.recent_outcomes.append(outcome)

            # Calculate rolling compliance
            if len(profile.recent_outcomes) > 0:
                successes = sum(1 for o in profile.recent_outcomes if o == "success")
                profile.format_compliance = successes / len(profile.recent_outcomes)

    def get_recent_outcomes(self, model_name: str, limit: int = 100) -> List[str]:
        """Get recent outcomes for model."""
        profile = self.get_profile(model_name)
        if not profile:
            return []

        with self.lock:
            return list(profile.recent_outcomes)[-limit:]
```

**Verification:**
- [ ] 100 outcomes stored per model
- [ ] Oldest outcomes dropped when limit reached
- [ ] Rolling compliance calculated correctly

**Files Modified:** `python/helpers/cortex/registry.py`

**Commit Message:** "REG-010: Add historical performance tracking"

**Time Taken:** ___ hours

---

### TASK 1.11: REG-011 - Registry Unit Tests (4 hours) 🔴 P0

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Create `tests/cortex/test_registry_enhanced.py`
2. Write comprehensive unit tests
3. Target: >90% coverage

**Tests to write:**
```python
"""Unit tests for enhanced Registry."""
import pytest
import threading
from python.helpers.cortex.registry import CapabilityRegistry

class TestRegistryEnhancements:

    def test_thread_safe_concurrent_access(self):
        """Test registry with 100 concurrent threads."""
        registry = CapabilityRegistry.get_instance()

        def worker():
            for i in range(100):
                registry.record_outcome(f"model_{i % 10}", "success")

        threads = [threading.Thread(target=worker) for _ in range(100)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Verify no corruption
        assert len(registry.profiles) > 0

    def test_lazy_saving_reduces_io(self):
        """Test that lazy saving reduces disk I/O."""
        registry = CapabilityRegistry.get_instance()

        # Record 1000 outcomes
        for i in range(1000):
            registry.record_outcome("test_model", "success")

        # Verify only saved 1-2 times (not 1000 times)
        # Check _last_save timestamp
        assert True  # Implement verification logic

    def test_multi_pyramid_support(self):
        """Test different profiles for different pyramids."""
        registry = CapabilityRegistry.get_instance()

        # Record for pyramid 1
        registry.record_outcome("model", "success", pyramid_id="pyramid_1")

        # Record for pyramid 2
        registry.record_outcome("model", "failure", pyramid_id="pyramid_2")

        # Verify different profiles
        p1 = registry.get_profile_for_pyramid("model", "pyramid_1")
        p2 = registry.get_profile_for_pyramid("model", "pyramid_2")

        assert p1.format_compliance != p2.format_compliance

    def test_get_models_by_tier(self):
        """Test tier filtering."""
        registry = CapabilityRegistry.get_instance()

        models = registry.get_models_by_tier("native")
        assert isinstance(models, list)

    def test_confidence_score_calculation(self):
        """Test confidence score is 0-100."""
        registry = CapabilityRegistry.get_instance()
        registry.record_outcome("test_model", "success")

        score = registry.get_confidence_score("test_model")
        assert 0 <= score <= 100

    def test_tier_reclassification(self):
        """Test automatic tier promotion/demotion."""
        registry = CapabilityRegistry.get_instance()

        # Record 10 successes
        for _ in range(10):
            registry.record_outcome("test_model", "success")

        registry.check_tier_reclassification("test_model")
        profile = registry.get_profile("test_model")

        # Should be promoted to native tier
        assert profile.tier in ["native", "assisted"]

    def test_export_import(self):
        """Test export/import preserves data."""
        registry = CapabilityRegistry.get_instance()
        registry.record_outcome("test_model", "success")

        # Export
        data = registry.export_registry()
        assert "profiles" in data

        # Clear and import
        registry.profiles.clear()
        registry.import_registry(data)

        # Verify restored
        assert "test_model" in registry.profiles

    def test_historical_outcomes(self):
        """Test recent outcomes tracking."""
        registry = CapabilityRegistry.get_instance()

        # Record 100 outcomes
        for i in range(100):
            registry.record_outcome("test_model", "success" if i % 2 == 0 else "failure")

        outcomes = registry.get_recent_outcomes("test_model")
        assert len(outcomes) == 100

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.registry"])
```

**Verification:**
- [ ] All tests passing
- [ ] Coverage >90%
- [ ] Run: `pytest tests/cortex/test_registry_enhanced.py -v --cov`

**Files Created:** `tests/cortex/test_registry_enhanced.py`

**Commit Message:** "REG-011: Add comprehensive registry unit tests"

**Time Taken:** ___ hours

---

### TASK 1.12: REG-012 - Registry Integration Tests (2 hours) 🟠 P1

**Status:** [ ] Not Started / [ ] In Progress / [ ] Complete

**What to do:**
1. Create `tests/cortex/test_registry_integration.py`
2. Test persistence across restarts
3. Test performance under load

**Tests to write:**
```python
"""Integration tests for Registry."""
import pytest
import time
from python.helpers.cortex.registry import CapabilityRegistry

class TestRegistryIntegration:

    def test_persistence_across_restarts(self):
        """Test registry persists and loads correctly."""
        # Record outcome
        registry = CapabilityRegistry.get_instance()
        registry.record_outcome("test_model", "success")

        # Force save
        registry._save()

        # Simulate restart by creating new instance
        CapabilityRegistry._instance = None
        new_registry = CapabilityRegistry.get_instance()

        # Verify data loaded
        profile = new_registry.get_profile("test_model")
        assert profile is not None

    def test_concurrent_load(self):
        """Test registry performance under concurrent load."""
        registry = CapabilityRegistry.get_instance()

        import threading

        def worker():
            for i in range(1000):
                registry.record_outcome(f"model_{i % 10}", "success")
                registry.get_profile(f"model_{i % 10}")

        start = time.time()
        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        elapsed = time.time() - start

        # Should complete in reasonable time
        assert elapsed < 10.0  # 10 seconds max

    def test_no_data_corruption_under_stress(self):
        """Test no data corruption under high concurrency."""
        registry = CapabilityRegistry.get_instance()

        # Heavy concurrent writes
        import threading

        def writer():
            for i in range(100):
                registry.record_outcome("stress_model", "success")

        threads = [threading.Thread(target=writer) for _ in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Verify data integrity
        profile = registry.get_profile("stress_model")
        assert profile.total_attempts == 5000  # 50 threads * 100 calls

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

**Verification:**
- [ ] All tests passing
- [ ] No data loss on restart
- [ ] No corruption under load

**Files Created:** `tests/cortex/test_registry_integration.py`

**Commit Message:** "REG-012: Add registry integration tests"

**Time Taken:** ___ hours

---

## ✅ COMPLETION CHECKLIST

Before marking your work complete, verify:

- [ ] All 12 tasks completed
- [ ] All code compiles (no syntax errors)
- [ ] All unit tests passing (>90% coverage)
- [ ] All integration tests passing
- [ ] pylint score >9.0
- [ ] All docstrings added (NumPy style)
- [ ] All commits made with clear messages
- [ ] Progress file updated
- [ ] No blockers remaining

**Run these commands:**
```bash
# Verify syntax
python -m py_compile python/helpers/cortex/registry.py

# Run tests
pytest tests/cortex/test_registry_enhanced.py -v --cov
pytest tests/cortex/test_registry_integration.py -v

# Check coverage
pytest tests/cortex/test_registry_*.py --cov=python.helpers.cortex.registry --cov-report=term-missing

# Check code quality
pylint python/helpers/cortex/registry.py

# Run all tests
pytest tests/cortex/ -v
```

---

## 📊 PROGRESS TRACKING

**Create this file:** `docs/cortex/progress/AGENT_1_PROGRESS.md`

**Update after each task:**
```markdown
# Agent 1 Progress Report

**Component:** Registry Enhancements
**Status:** In Progress
**Last Updated:** [Date/Time]

## Completed Tasks
- [x] TASK 1.1: REG-001 - Thread-Safe Persistence - 2.1 hours
- [ ] TASK 1.2: REG-002 - Lazy Saving - Not started

## In Progress
- [ ] TASK 1.2: REG-002 - Lazy Saving - Started [Date/Time]

## Time Tracking
- Total time spent: ___ hours
- Estimated remaining: ___ hours

## Issues Encountered
- None / [List issues]

## Notes for Agent 10 (Supervisor)
- [Any important notes]
```

---

## 🚨 IF YOU GET BLOCKED

**STOP IMMEDIATELY and create:**
`docs/cortex/blockers/AGENT_1_BLOCKER_[DATE].md`

```markdown
# Blocker Report - Agent 1

**Date:** [Date/Time]
**Task:** [Task ID]
**Severity:** P0 Critical / P1 High / P2 Medium

## Description
[What is blocking you?]

## Impact
[How does this affect your work?]

## Attempted Solutions
[What have you tried?]

## Required Resolution
[What needs to happen?]

**@Agent10 (Supervisor) - Please review ASAP**
```

---

## 📦 YOUR DELIVERABLES

When complete, you will hand off to Agent 10:

1. **Modified File:**
   - `python/helpers/cortex/registry.py` - Enhanced with all 10 features

2. **Test Files Created:**
   - `tests/cortex/test_registry_enhanced.py` - Unit tests (>90% coverage)
   - `tests/cortex/test_registry_integration.py` - Integration tests

3. **Documentation:**
   - Progress file with completion summary
   - Handoff document for Agent 10

4. **Git Commits:**
   - 12 commits (one per task)
   - Clear commit messages
   - Include "Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>"

---

## 🎯 SUCCESS CRITERIA

Your work is successful when:

- ✅ All 12 tasks completed
- ✅ Thread safety verified (no race conditions)
- ✅ Lazy saving working (90% I/O reduction measured)
- ✅ Multi-pyramid support working
- ✅ All tests passing (>90% coverage)
- ✅ No syntax errors (pylint >9.0)
- ✅ Registry can be used by Agents 2, 3, 7 (Router, Dashboard API)

---

**Remember:** You are the FOUNDATION. Every other agent depends on your work. Take your time, test thoroughly, and do it right.

**Good luck, Agent 1! The Registry is in your hands.**

---

**By decree of the Creator — the All-Seeing and the All-Knowing**
