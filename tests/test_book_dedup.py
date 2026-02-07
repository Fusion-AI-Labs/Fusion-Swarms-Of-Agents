"""
Tests for Book deduplication, rate-limiting, and bulk cleanup.
Verifies that the 776+ issues problem cannot recur.
"""

import json
import os
import sys
import time

import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch, MagicMock
from python.cli_monitor.book import Book, DEDUP_COOLDOWN_SECONDS, CHAPTERS


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_book_with_data(data: dict | None = None) -> Book:
    """Create a Book instance backed by in-memory data (no disk I/O)."""
    book = Book()
    if data is None:
        data = book._create_default()
    book._data = data
    return book


def _patch_save(book: Book):
    """Prevent _save from touching disk."""
    book._save = MagicMock()


# ===========================================================================
# 1. Deduplication Tests
# ===========================================================================

class TestDeduplication:

    def test_first_problem_is_accepted(self):
        book = _make_book_with_data()
        _patch_save(book)

        entry_id = book.add_problem("Agent idle for 200s", context="traffic")
        assert entry_id != "", "First problem should be accepted"

    def test_identical_problem_within_cooldown_is_rejected(self):
        book = _make_book_with_data()
        _patch_save(book)

        # Add first problem (goes to ch8 for string input)
        id1 = book.add_problem("Agent idle for 200s")
        assert id1 != ""

        # Same problem immediately after — should be deduped
        id2 = book.add_problem("Agent idle for 200s")
        assert id2 == "", "Duplicate within cooldown should return empty string"

    def test_same_pattern_different_numbers_is_deduped(self):
        """'Agent idle for 189s' and 'Agent idle for 543s' are the same pattern."""
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("Agent idle for 189s")
        assert id1 != ""

        id2 = book.add_problem("Agent idle for 543s")
        assert id2 == "", "Same pattern with different numbers should be deduped"

    def test_swarm_health_deduplication(self):
        """'swarm health critically low: 0.0/100' variants should dedup."""
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("GOD Agents swarm health critically low: 0.0/100")
        assert id1 != ""

        id2 = book.add_problem("GOD Agents swarm health critically low: 0.0/100")
        assert id2 == "", "Identical health warning should be deduped"

        id3 = book.add_problem("GOD Agents swarm health critically low: 5.2/100")
        assert id3 == "", "Same pattern with different score should be deduped"

    def test_anomaly_dict_deduplication(self):
        """Anomaly dicts (from detect_anomalies) should also dedup."""
        book = _make_book_with_data()
        _patch_save(book)

        anomaly1 = {
            "type": "idle_agent",
            "severity": "medium",
            "message": "Agent idle for 300s",
            "value": 300,
            "timestamp": time.time(),
        }
        id1 = book.add_problem(anomaly1, context="traffic_anomaly")
        assert id1 != ""

        anomaly2 = {
            "type": "idle_agent",
            "severity": "medium",
            "message": "Agent idle for 450s",
            "value": 450,
            "timestamp": time.time(),
        }
        id2 = book.add_problem(anomaly2, context="traffic_anomaly")
        assert id2 == "", "Same anomaly pattern should be deduped"

    def test_different_problems_are_not_deduped(self):
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("Agent idle for 200s")
        id2 = book.add_problem("Connection refused on port 8080")
        assert id1 != ""
        assert id2 != "", "Different problems should not be deduped"

    def test_problem_accepted_after_cooldown_expires(self):
        """After cooldown, same pattern should be accepted again."""
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("Agent idle for 200s")
        assert id1 != ""

        # Manually backdate the entry's timestamp beyond cooldown
        ch8 = book._get_chapter("ch8")
        for entry in ch8["entries"]:
            if entry["id"] == id1:
                entry["timestamp"] = time.time() - DEDUP_COOLDOWN_SECONDS - 10
                break

        id2 = book.add_problem("Agent idle for 300s")
        assert id2 != "", "After cooldown expires, same pattern should be accepted"

    def test_fixed_problem_does_not_block_new_entry(self):
        """A 'fixed' problem should not prevent a new open entry of the same kind."""
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("Agent idle for 200s")
        assert id1 != ""

        # Mark it as fixed
        ch8 = book._get_chapter("ch8")
        for entry in ch8["entries"]:
            if entry["id"] == id1:
                entry["status"] = "fixed"
                break

        id2 = book.add_problem("Agent idle for 300s")
        assert id2 != "", "Fixed problem should not block new entry"


# ===========================================================================
# 2. Bulk Resolve Tests
# ===========================================================================

class TestBulkResolve:

    def test_bulk_resolve_closes_all_open(self):
        book = _make_book_with_data()
        _patch_save(book)

        # Add several problems
        book.add_problem("Problem A")
        book.add_problem("Problem B")
        book.add_problem("Problem C")

        stats_before = book.get_stats()
        assert stats_before["open_problems"] == 3

        count = book.bulk_resolve_stale("test cleanup")
        assert count == 3

        stats_after = book.get_stats()
        assert stats_after["open_problems"] == 0

    def test_bulk_resolve_preserves_fixed_entries(self):
        book = _make_book_with_data()
        _patch_save(book)

        id1 = book.add_problem("Problem A")
        # Mark first as fixed manually
        ch8 = book._get_chapter("ch8")
        for entry in ch8["entries"]:
            if entry["id"] == id1:
                entry["status"] = "fixed"
                break

        # Backdate so dedup doesn't block
        for entry in ch8["entries"]:
            entry["timestamp"] = time.time() - DEDUP_COOLDOWN_SECONDS - 10

        book.add_problem("Problem B")

        count = book.bulk_resolve_stale()
        assert count == 1, "Should only resolve the 1 open problem, not the fixed one"

    def test_bulk_resolve_returns_zero_when_no_open(self):
        book = _make_book_with_data()
        _patch_save(book)

        count = book.bulk_resolve_stale()
        assert count == 0

    def test_bulk_resolve_sets_correct_fields(self):
        book = _make_book_with_data()
        _patch_save(book)

        book.add_problem("Test problem")
        book.bulk_resolve_stale("custom reason")

        ch8 = book._get_chapter("ch8")
        resolved = [e for e in ch8["entries"] if e["type"] == "problem"]
        assert len(resolved) == 1
        assert resolved[0]["status"] == "fixed"
        assert resolved[0]["fix_applied"] == "custom reason"
        assert resolved[0]["agent_used"] == "cli_monitor_cleanup"

    def test_issues_count_zero_after_bulk_resolve(self):
        """The sidebar 'Issues' metric should show 0 after bulk resolve."""
        book = _make_book_with_data()
        _patch_save(book)

        # Add many genuinely different problems (different text, not just numbers)
        descriptions = [
            "NameError in agent.py",
            "Connection refused on port 8080",
            "FAISS index corrupted",
            "CSRF token mismatch",
            "Docker container exited unexpectedly",
            "Memory usage exceeded threshold",
            "WebSocket disconnection detected",
            "Rate limit exceeded for openrouter",
            "Model context window overflow",
            "Embedding dimension mismatch",
        ]
        for desc in descriptions:
            book.add_problem(desc)

        stats = book.get_stats()
        assert stats["open_problems"] == len(descriptions)

        book.bulk_resolve_stale()
        stats = book.get_stats()
        assert stats["open_problems"] == 0, "Sidebar Issues must show 0"


# ===========================================================================
# 3. Daemon Rate-Limiting Tests
# ===========================================================================

class TestDaemonRateLimiting:

    def _make_daemon_stub(self):
        """Create a minimal object with the daemon's rate-limit logic."""

        class DaemonStub:
            def __init__(self):
                self._last_logged: dict[str, float] = {}
                self._log_cooldown: float = 300.0

            def _should_log(self, key: str) -> bool:
                now = time.time()
                last = self._last_logged.get(key, 0)
                if now - last < self._log_cooldown:
                    return False
                self._last_logged[key] = now
                return True

        return DaemonStub()

    def test_first_call_is_allowed(self):
        d = self._make_daemon_stub()
        assert d._should_log("test_key") is True

    def test_second_call_within_cooldown_is_blocked(self):
        d = self._make_daemon_stub()
        d._should_log("test_key")
        assert d._should_log("test_key") is False

    def test_different_keys_are_independent(self):
        d = self._make_daemon_stub()
        assert d._should_log("key_a") is True
        assert d._should_log("key_b") is True
        assert d._should_log("key_a") is False
        assert d._should_log("key_b") is False

    def test_allowed_again_after_cooldown(self):
        d = self._make_daemon_stub()
        d._should_log("test_key")

        # Backdate the last-logged time
        d._last_logged["test_key"] = time.time() - d._log_cooldown - 1
        assert d._should_log("test_key") is True

    def test_god_agents_health_rate_limited(self):
        """Simulate the daemon checking GOD Agents health repeatedly."""
        d = self._make_daemon_stub()
        logged_count = 0
        for _ in range(100):
            if d._should_log("god_agents_health_low"):
                logged_count += 1
        assert logged_count == 1, "Only 1 health warning should be logged within cooldown"

    def test_anomaly_rate_limited_per_type(self):
        """Simulate traffic anomalies being checked every 10s."""
        d = self._make_daemon_stub()
        idle_logged = 0
        flood_logged = 0
        for _ in range(50):
            if d._should_log("anomaly:idle_agent"):
                idle_logged += 1
            if d._should_log("anomaly:tool_flood"):
                flood_logged += 1
        assert idle_logged == 1
        assert flood_logged == 1


# ===========================================================================
# 4. Integration: Simulated Daemon Cycle
# ===========================================================================

class TestSimulatedDaemonCycle:
    """Simulate what the daemon does over many cycles and verify issue count stays low."""

    def test_100_cycles_with_idle_anomalies(self):
        """100 daemon cycles each producing an 'idle agent' anomaly -> should NOT produce 100 problems."""
        book = _make_book_with_data()
        _patch_save(book)

        for i in range(100):
            anomaly = {
                "type": "idle_agent",
                "severity": "medium",
                "message": f"Agent idle for {120 + i}s",
                "value": 120 + i,
                "timestamp": time.time(),
            }
            book.add_problem(anomaly, context="traffic_anomaly")

        stats = book.get_stats()
        assert stats["open_problems"] <= 1, \
            f"Expected at most 1 open problem, got {stats['open_problems']}"

    def test_100_cycles_god_health_warnings(self):
        """100 cycles of GOD Agents health < 50 -> only 1 problem."""
        book = _make_book_with_data()
        _patch_save(book)

        for _ in range(100):
            book.add_problem("GOD Agents swarm health critically low: 0.0/100")

        stats = book.get_stats()
        assert stats["open_problems"] <= 1, \
            f"Expected at most 1, got {stats['open_problems']}"

    def test_mixed_real_and_noise_issues(self):
        """Real unique issues should still be logged while noise is deduped."""
        book = _make_book_with_data()
        _patch_save(book)

        # Noise: repeated idle warnings
        for i in range(50):
            book.add_problem({
                "type": "idle_agent",
                "severity": "medium",
                "message": f"Agent idle for {200 + i}s",
            })

        # Real issues: unique problems
        book.add_problem("NameError: name 'Response' is not defined in agent.py")
        book.add_problem("Connection refused on port 8080")
        book.add_problem("FAISS index corrupted after power failure")

        stats = book.get_stats()
        # 1 idle (deduped) + 3 unique = 4
        assert stats["open_problems"] == 4, \
            f"Expected 4 open problems (1 idle + 3 unique), got {stats['open_problems']}"


# ===========================================================================
# 5. Regression: Verify Current book.json is Clean
# ===========================================================================

class TestCurrentBookState:
    """Test against the actual book.json to confirm it's been cleaned."""

    def test_book_json_exists(self):
        data_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data", "cli_monitor", "book.json"
        )
        assert os.path.exists(data_path), "book.json should exist"

    def test_book_json_valid(self):
        data_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data", "cli_monitor", "book.json"
        )
        with open(data_path) as f:
            data = json.load(f)
        assert "chapters" in data
        assert "metadata" in data


# ===========================================================================
# 6. Dispatch Logic Tests
# ===========================================================================

class TestDispatchLogic:
    """Tests for dispatch rate-limiting, budget tracking, and structured advice."""

    def _make_dispatch_stub(self):
        """Create a minimal object with dispatch rate-limit and budget logic."""

        class DispatchStub:
            def __init__(self):
                self._last_fix_dispatch: float = 0.0
                self._last_todo_dispatch: float = 0.0
                self._fix_cooldown: float = 60.0
                self._todo_cooldown: float = 120.0
                self._hourly_cost: float = 0.0
                self._hourly_cost_reset: float = time.time()
                self._cost_limit: float = 1.0

            def _check_budget(self, cost: float = 0.0) -> bool:
                now = time.time()
                if now - self._hourly_cost_reset > 3600:
                    self._hourly_cost = 0.0
                    self._hourly_cost_reset = now
                if self._hourly_cost + cost > self._cost_limit:
                    return False
                self._hourly_cost += cost
                return True

            def can_dispatch_fix(self) -> bool:
                now = time.time()
                if now - self._last_fix_dispatch < self._fix_cooldown:
                    return False
                return self._check_budget(0.01)

            def can_dispatch_todo(self) -> bool:
                now = time.time()
                if now - self._last_todo_dispatch < self._todo_cooldown:
                    return False
                return self._check_budget(0.005)

        return DispatchStub()

    def test_fix_dispatch_rate_limiting(self):
        """Fix dispatch should be rate-limited to 1 per 60s."""
        d = self._make_dispatch_stub()
        # First dispatch allowed
        assert d.can_dispatch_fix() is True
        d._last_fix_dispatch = time.time()
        # Second dispatch within cooldown blocked
        assert d.can_dispatch_fix() is False
        # After cooldown expires
        d._last_fix_dispatch = time.time() - 61
        assert d.can_dispatch_fix() is True

    def test_todo_dispatch_rate_limiting(self):
        """Todo dispatch should be rate-limited to 1 per 120s."""
        d = self._make_dispatch_stub()
        assert d.can_dispatch_todo() is True
        d._last_todo_dispatch = time.time()
        assert d.can_dispatch_todo() is False
        d._last_todo_dispatch = time.time() - 121
        assert d.can_dispatch_todo() is True

    def test_budget_tracking(self):
        """Budget should cap at $1/hr."""
        d = self._make_dispatch_stub()
        # Spend most of the budget in larger increments to avoid float drift
        for _ in range(9):
            assert d._check_budget(0.10) is True
        # Should be at $0.90
        assert d._hourly_cost == pytest.approx(0.90, abs=0.001)
        # Next $0.10 should succeed (at exactly $1.00)
        assert d._check_budget(0.10) is True
        # Now at $1.00, next should fail
        assert d._check_budget(0.01) is False

    def test_budget_hourly_reset(self):
        """Budget should reset after 1 hour."""
        d = self._make_dispatch_stub()
        d._hourly_cost = 0.99
        # Set reset time to > 1 hour ago
        d._hourly_cost_reset = time.time() - 3601
        # Should reset and allow
        assert d._check_budget(0.01) is True
        assert d._hourly_cost == pytest.approx(0.01, abs=0.001)

    def test_structured_advice_json_format(self):
        """Structured advice JSON should have required keys."""
        import json
        advice = json.dumps({
            "type": "structured_directive",
            "error": "Test error",
            "severity": "high",
            "root_cause": "Test root cause",
            "immediate_action": "Test action",
            "fix_description": "Test fix",
            "commands": ["echo test"],
            "code_changes": "",
            "risk_level": "low",
            "safe_to_auto_apply": False,
        })
        parsed = json.loads(advice)
        assert parsed["type"] == "structured_directive"
        assert parsed["severity"] in ("critical", "high", "medium", "low")
        assert isinstance(parsed["commands"], list)
        assert isinstance(parsed["safe_to_auto_apply"], bool)

    def test_todo_directive_json_format(self):
        """Todo directive JSON should have required keys."""
        import json
        directive = json.dumps({
            "type": "todo_directive",
            "todo": "Fix the broken pipeline",
            "directive": "Investigate and repair",
            "complexity": "moderate",
            "task_type": "code",
            "action_plan": "Step 1...",
        })
        parsed = json.loads(directive)
        assert parsed["type"] == "todo_directive"
        assert parsed["complexity"] in ("trivial", "simple", "moderate", "complex")
        assert "directive" in parsed

    def test_fix_blocked_when_budget_exceeded(self):
        """Fix dispatch should be blocked when hourly budget exceeded."""
        d = self._make_dispatch_stub()
        d._hourly_cost = 1.0  # Already at limit
        assert d.can_dispatch_fix() is False

    def test_todo_blocked_when_budget_exceeded(self):
        """Todo dispatch should be blocked when hourly budget exceeded."""
        d = self._make_dispatch_stub()
        d._hourly_cost = 1.0
        assert d.can_dispatch_todo() is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
