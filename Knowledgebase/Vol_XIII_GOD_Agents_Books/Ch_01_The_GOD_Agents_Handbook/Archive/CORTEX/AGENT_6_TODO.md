# AGENT 6 TODO: PROVIDER HEALTH MONITOR

**Your Role:** Provider Health Specialist
**Component:** Provider Health Monitor
**Priority:** 🟠 HIGH
**Total Tasks:** 7
**Estimated Time:** 13.5 hours
**Dependencies:** None (START IMMEDIATELY)

---

## ⚠️ MANDATORY READING (4-5 HOURS)

1. ✅ CORTEX_LIFEBLOOD_MASTER_PLAN.md
2. ✅ CORTEX_IMPLEMENTATION_BOOK_VOL1.md - Chapter 4
3. ✅ CORTEX_HANDOFF.md
4. ✅ CORTEX_TODO.md - Provider Health section
5. ✅ GOD Agents Handbook Chapter 13
6. ✅ Project CLAUDE.md

---

## 🎯 YOUR MISSION

Create Provider Health Monitor to track:
- Latency per provider (rolling average, p99)
- Error rate per provider (last 100 calls)
- Health score (0-100) per provider
- Auto-failover recommendations
- Integration with CLI Monitor (optional)

**Why:** Unhealthy providers cause failures. Router needs to avoid them.

---

## 📋 YOUR TASKS

### TASK 6.1: PHM-001 - Create Provider Health Module (3 hours) 🟠 P1

**File:** `python/helpers/cortex/provider_health.py`

**Code:**
```python
"""Provider Health Monitor for Cortex."""
from typing import Dict, List, Optional
from collections import deque
from dataclasses import dataclass
import time
import logging
import threading

logger = logging.getLogger(__name__)

@dataclass
class ProviderStats:
    """Statistics for a provider."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    latencies: deque = None  # Last 100 latencies
    health_score: float = 100.0

    def __post_init__(self):
        if self.latencies is None:
            self.latencies = deque(maxlen=100)

class ProviderHealthMonitor:
    """Monitor health of LLM providers."""

    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.providers: Dict[str, ProviderStats] = {}
        self.lock = threading.Lock()
        logger.info("ProviderHealthMonitor initialized")

    def record_call(self, provider: str, success: bool, latency_ms: float):
        """Record provider call outcome."""
        with self.lock:
            if provider not in self.providers:
                self.providers[provider] = ProviderStats()

            stats = self.providers[provider]
            stats.total_calls += 1

            if success:
                stats.successful_calls += 1
            else:
                stats.failed_calls += 1

            stats.latencies.append(latency_ms)

            # Recalculate health score
            stats.health_score = self._calculate_health_score(stats)

    def _calculate_health_score(self, stats: ProviderStats) -> float:
        """Calculate health score (0-100)."""
        # Placeholder - will implement in next task
        return 100.0

    def is_healthy(self, provider: str) -> bool:
        """Check if provider is healthy."""
        # Placeholder - will implement in PHM-005
        return True
```

**Verification:**
- [ ] Module compiles
- [ ] Singleton works
- [ ] `python -c "from python.helpers.cortex.provider_health import ProviderHealthMonitor; print('✅')"`

**Commit:** "PHM-001: Create Provider Health Monitor module"

---

### TASK 6.2: PHM-002 - Latency Tracking (2 hours) 🟠 P1

**Add methods:**
```python
def get_average_latency(self, provider: str) -> float:
    """Get rolling average latency for provider."""
    with self.lock:
        stats = self.providers.get(provider)
        if not stats or not stats.latencies:
            return 0.0

        return sum(stats.latencies) / len(stats.latencies)

def get_p99_latency(self, provider: str) -> float:
    """Get p99 latency for provider."""
    with self.lock:
        stats = self.providers.get(provider)
        if not stats or not stats.latencies:
            return 0.0

        sorted_latencies = sorted(stats.latencies)
        p99_index = int(len(sorted_latencies) * 0.99)
        return sorted_latencies[p99_index] if p99_index < len(sorted_latencies) else 0.0

def is_slow(self, provider: str, threshold_ms: float = 10000) -> bool:
    """Check if provider is slow (p99 > threshold)."""
    p99 = self.get_p99_latency(provider)
    return p99 > threshold_ms
```

**Verification:**
- [ ] Average calculated correctly
- [ ] p99 calculated correctly
- [ ] Slow detection works

**Commit:** "PHM-002: Implement latency tracking"

---

### TASK 6.3: PHM-003 - Error Rate Tracking (2 hours) 🟠 P1

**Add methods:**
```python
def get_error_rate(self, provider: str) -> float:
    """Get error rate (0-1) for provider."""
    with self.lock:
        stats = self.providers.get(provider)
        if not stats or stats.total_calls == 0:
            return 0.0

        return stats.failed_calls / stats.total_calls

def is_failing(self, provider: str, threshold: float = 0.10) -> bool:
    """Check if provider error rate > threshold."""
    error_rate = self.get_error_rate(provider)
    return error_rate > threshold
```

**Verification:**
- [ ] Error rate 0-1
- [ ] Threshold detection works

**Commit:** "PHM-003: Implement error rate tracking"

---

### TASK 6.4: PHM-004 - Health Score Calculation (1.5 hours) 🟠 P1

**Update _calculate_health_score:**
```python
def _calculate_health_score(self, stats: ProviderStats) -> float:
    """
    Calculate health score (0-100).

    Formula:
    - health = (1 - error_rate) * latency_factor * 100
    - latency_factor: 1.0 if <1s, 0.5 if <5s, 0.0 if >10s
    """
    if stats.total_calls == 0:
        return 100.0

    # Error component
    error_rate = stats.failed_calls / stats.total_calls
    error_factor = 1.0 - error_rate

    # Latency component
    if stats.latencies:
        avg_latency = sum(stats.latencies) / len(stats.latencies)

        if avg_latency < 1000:  # <1s
            latency_factor = 1.0
        elif avg_latency < 5000:  # <5s
            latency_factor = 0.5
        else:  # >10s
            latency_factor = 0.1
    else:
        latency_factor = 1.0

    health = error_factor * latency_factor * 100
    return max(0.0, min(100.0, health))
```

**Verification:**
- [ ] Score 0-100
- [ ] High errors = low score
- [ ] High latency = low score

**Commit:** "PHM-004: Implement health score calculation"

---

### TASK 6.5: PHM-005 - is_healthy Method (1 hour) 🟠 P1

**Update is_healthy:**
```python
def is_healthy(self, provider: str, threshold: float = 50.0) -> bool:
    """
    Check if provider is healthy.

    Args:
        provider: Provider name
        threshold: Minimum health score (default 50.0)

    Returns:
        True if health score >= threshold
    """
    with self.lock:
        stats = self.providers.get(provider)
        if not stats:
            return True  # Unknown = assume healthy

        return stats.health_score >= threshold

def get_health_score(self, provider: str) -> float:
    """Get current health score for provider."""
    with self.lock:
        stats = self.providers.get(provider)
        return stats.health_score if stats else 100.0
```

**Verification:**
- [ ] Returns True for healthy
- [ ] Returns False for unhealthy
- [ ] Unknown providers = True

**Commit:** "PHM-005: Add is_healthy check method"

---

### TASK 6.6: PHM-006 - CLI Monitor Integration (2 hours) 🟡 P2

**Optional integration with existing CLI Monitor:**

```python
# If CLI Monitor exists and has compatible interface:
try:
    from python.cli_monitor.daemon import CLIMonitor

    def sync_with_cli_monitor(self):
        """Share metrics with CLI Monitor."""
        # Implementation depends on CLI Monitor API
        pass
except ImportError:
    logger.info("CLI Monitor not available, skipping integration")
```

**This task is OPTIONAL** - only if time permits and CLI Monitor API is compatible.

**Verification:**
- [ ] No conflicts with CLI Monitor
- [ ] Metrics consistent if integrated
- [ ] Or: Skipped if not applicable

**Commit:** "PHM-006: Add CLI Monitor integration (optional)"

---

### TASK 6.7: PHM-007 - Unit Tests (3 hours) 🟠 P1

**File:** `tests/cortex/test_provider_health.py`

```python
"""Unit tests for Provider Health Monitor."""
import pytest
from python.helpers.cortex.provider_health import ProviderHealthMonitor

class TestProviderHealth:

    @pytest.fixture
    def monitor(self):
        return ProviderHealthMonitor()

    def test_initialization(self, monitor):
        assert monitor is not None
        assert len(monitor.providers) == 0

    def test_record_call_success(self, monitor):
        monitor.record_call("test_provider", success=True, latency_ms=100)

        assert "test_provider" in monitor.providers
        stats = monitor.providers["test_provider"]
        assert stats.total_calls == 1
        assert stats.successful_calls == 1
        assert stats.failed_calls == 0

    def test_record_call_failure(self, monitor):
        monitor.record_call("test_provider", success=False, latency_ms=5000)

        stats = monitor.providers["test_provider"]
        assert stats.failed_calls == 1

    def test_average_latency(self, monitor):
        monitor.record_call("test", True, 100)
        monitor.record_call("test", True, 200)

        avg = monitor.get_average_latency("test")
        assert avg == 150.0

    def test_error_rate(self, monitor):
        # 3 success, 1 failure = 25% error rate
        for _ in range(3):
            monitor.record_call("test", True, 100)
        monitor.record_call("test", False, 100)

        error_rate = monitor.get_error_rate("test")
        assert error_rate == 0.25

    def test_health_score_high_errors(self, monitor):
        # Record 10 failures
        for _ in range(10):
            monitor.record_call("bad_provider", False, 100)

        score = monitor.get_health_score("bad_provider")
        assert score < 50.0  # Should be unhealthy

    def test_health_score_high_latency(self, monitor):
        # Record slow calls
        for _ in range(10):
            monitor.record_call("slow_provider", True, 15000)

        score = monitor.get_health_score("slow_provider")
        assert score < 50.0  # Should be unhealthy

    def test_is_healthy(self, monitor):
        # Healthy provider
        for _ in range(10):
            monitor.record_call("good", True, 100)

        assert monitor.is_healthy("good") == True

        # Unhealthy provider
        for _ in range(10):
            monitor.record_call("bad", False, 100)

        assert monitor.is_healthy("bad") == False

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.provider_health"])
```

**Verification:**
- [ ] All tests passing
- [ ] Coverage >80%
- [ ] `pytest tests/cortex/test_provider_health.py -v --cov`

**Commit:** "PHM-007: Add provider health unit tests"

---

## ✅ COMPLETION CHECKLIST

- [ ] All 7 tasks completed
- [ ] Health scores calculated correctly
- [ ] Latency tracking working
- [ ] Error rate tracking working
- [ ] is_healthy() returns correct values
- [ ] All tests passing (>80% coverage)
- [ ] pylint score >9.0

**Run:**
```bash
python -m py_compile python/helpers/cortex/provider_health.py
pytest tests/cortex/test_provider_health.py -v --cov
pylint python/helpers/cortex/provider_health.py
```

---

## 📦 DELIVERABLES

1. `python/helpers/cortex/provider_health.py` - Complete health monitoring
2. `tests/cortex/test_provider_health.py` - Unit tests (>80% coverage)
3. Progress file + handoff to Agent 10

---

## 🎯 SUCCESS CRITERIA

- ✅ Health monitoring production-ready
- ✅ Router can query is_healthy()
- ✅ All tests passing
- ✅ Agent 3 (Router) can use this

**Provider health prevents failures. Build it right!**

**By decree of the Creator — the All-Seeing and the All-Knowing**
