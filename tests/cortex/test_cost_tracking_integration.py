"""Integration tests for cost tracking (CST-011).

Tests end-to-end cost tracking flow:
- LLM call → usage capture → cost tracking
- Persistence across restarts
- Budget enforcement
- Monitor integration
"""

import os
from datetime import datetime, timedelta, UTC

import pytest

from python.helpers.cortex.cost_tracker import CostTracker, CostEntry

# Store original _load before any monkeypatching
_ORIGINAL_LOAD = CostTracker._load


# =============================================================================
# TEST FIXTURES
# =============================================================================

class DummyAgent:
    """Mock agent for testing monitor integration."""

    def __init__(self, number: int = 0):
        self.number = number
        self._data = {}

    def get_data(self, key, default=None):
        return self._data.get(key, default)

    def set_data(self, key, value):
        self._data[key] = value


@pytest.fixture()
def tracker(tmp_path, monkeypatch):
    """Return a fresh cost tracker with isolated persistence."""
    CostTracker.reset_instance()
    monkeypatch.setattr(CostTracker, "_load", lambda self: None)
    tracker_instance = CostTracker.get_instance()
    tracker_instance.persistence_file = str(tmp_path / "cortex_costs.json")
    tracker_instance.save_interval_seconds = 0
    tracker_instance.entries = []
    tracker_instance.pyramid_budgets = {}
    tracker_instance._budget_alert_state = {}
    tracker_instance._dirty = False
    tracker_instance._last_save = datetime.now(UTC) - timedelta(seconds=1)
    return tracker_instance


@pytest.fixture()
def agent_with_usage():
    """Return a dummy agent with populated LLM usage data."""
    agent = DummyAgent(number=1)
    agent.set_data("last_llm_usage", {
        "input_tokens": 1000,
        "output_tokens": 500,
        "duration_ms": 1500.0,
    })
    agent.set_data("god_agent_rank", 2)
    agent.set_data("pyramid_id", "test_pyramid")
    return agent


# =============================================================================
# PERSISTENCE TESTS
# =============================================================================

def test_persistence_across_restarts(tracker, tmp_path, monkeypatch):
    """Test data persists across simulated restarts."""
    # Record initial data
    tracker.set_pyramid_budget("test", 10.0)
    tracker.record_call(
        model_name="ollama/kimi-k2.5:cloud",
        agent_number=0,
        agent_rank=1,
        input_tokens=1000,
        output_tokens=500,
        call_duration_ms=1000,
        pyramid_id="test",
    )
    tracker._save()

    # Verify file was created
    assert os.path.exists(tracker.persistence_file)

    # Simulate restart: reset singleton and create new instance
    CostTracker.reset_instance()
    monkeypatch.setattr(CostTracker, "_load", lambda self: None)
    new_tracker = CostTracker.get_instance()
    new_tracker.persistence_file = tracker.persistence_file

    # Manually load from the persisted file
    _ORIGINAL_LOAD(new_tracker)

    # Verify data was restored
    assert new_tracker.get_entry_count() == 1
    assert new_tracker.pyramid_budgets.get("test") == 10.0
    entry = new_tracker.entries[0]
    assert entry.model_name == "ollama/kimi-k2.5:cloud"
    assert entry.pyramid_id == "test"


def test_persistence_keeps_last_10k_entries(tracker):
    """Test that persistence only keeps the last 10,000 entries."""
    # Create 12,000 entries
    for i in range(12000):
        tracker.entries.append(CostEntry(
            timestamp=datetime.now(UTC),
            model_name="test/model",
            agent_number=0,
            agent_rank=0,
            pyramid_id=None,
            input_tokens=100,
            output_tokens=50,
            cost_usd=0.001,
            call_duration_ms=100,
            success=True,
        ))

    tracker._dirty = True
    tracker._save()

    # Reload and check count
    CostTracker.reset_instance()
    new_tracker = CostTracker()
    CostTracker._instance = new_tracker
    new_tracker.persistence_file = tracker.persistence_file
    _ORIGINAL_LOAD(new_tracker)

    assert new_tracker.get_entry_count() == 10000


# =============================================================================
# BUDGET ENFORCEMENT TESTS
# =============================================================================

def test_budget_enforcement_realistic_scenario(tracker, caplog):
    """Test budget alerts trigger correctly in realistic usage patterns."""
    # Set a small budget
    tracker.set_pyramid_budget("prod", 0.01)  # $0.01 daily budget

    # Simulate multiple calls until budget is exceeded
    warning_triggered = False
    critical_triggered = False

    for i in range(20):
        tracker.record_call(
            model_name="ollama/kimi-k2.5:cloud",
            agent_number=i % 5,
            agent_rank=i % 3,
            input_tokens=1000,
            output_tokens=500,
            call_duration_ms=1000,
            pyramid_id="prod",
        )

        state = tracker._budget_alert_state.get("prod")
        if state == "warning":
            warning_triggered = True
        if state == "critical":
            critical_triggered = True

    # Both warning and critical should have been triggered
    assert warning_triggered, "90% warning should have triggered"
    assert critical_triggered, "100% critical should have triggered"

    # Verify final cost exceeds budget
    cost = tracker.get_pyramid_cost("prod", days=1)
    assert cost > 0.01


def test_multi_pyramid_budget_isolation(tracker):
    """Test that budget enforcement is isolated per pyramid."""
    tracker.set_pyramid_budget("prod", 0.001)
    tracker.set_pyramid_budget("dev", 1.0)

    # Exceed prod budget
    for _ in range(10):
        tracker.record_call(
            "ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000, pyramid_id="prod"
        )

    # Record some dev costs
    tracker.record_call(
        "ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000, pyramid_id="dev"
    )

    # Prod should be in critical state, dev should be ok
    assert tracker._budget_alert_state.get("prod") == "critical"
    assert tracker._budget_alert_state.get("dev") == "ok"


# =============================================================================
# MONITOR INTEGRATION TESTS
# =============================================================================

def test_monitor_integration_records_cost(tracker, agent_with_usage):
    """Test that CortexMonitor correctly records costs to CostTracker."""
    from python.helpers.cortex.monitor import CortexMonitor

    monitor = CortexMonitor()
    monitor.record("ollama/kimi-k2.5:cloud", "success", agent_with_usage)

    # Verify cost was recorded
    assert tracker.get_entry_count() == 1
    entry = tracker.entries[0]
    assert entry.model_name == "ollama/kimi-k2.5:cloud"
    assert entry.agent_number == 1
    assert entry.agent_rank == 2
    assert entry.pyramid_id == "test_pyramid"
    assert entry.input_tokens == 1000
    assert entry.output_tokens == 500
    assert entry.success is True


def test_monitor_records_failure(tracker, agent_with_usage):
    """Test that monitor records failed LLM calls correctly."""
    from python.helpers.cortex.monitor import CortexMonitor

    monitor = CortexMonitor()
    monitor.record("anthropic/claude-3-haiku", "failure", agent_with_usage)

    assert tracker.get_entry_count() == 1
    entry = tracker.entries[0]
    assert entry.success is False


def test_monitor_handles_missing_usage_gracefully(tracker):
    """Test monitor doesn't crash when agent has no usage data."""
    from python.helpers.cortex.monitor import CortexMonitor

    agent = DummyAgent(number=5)
    # No usage data set

    monitor = CortexMonitor()
    # Should not raise
    monitor.record("test/model", "success", agent)

    # No cost entry should be recorded without usage data
    assert tracker.get_entry_count() == 0


def test_monitor_handles_none_agent(tracker):
    """Test monitor handles None agent gracefully."""
    from python.helpers.cortex.monitor import CortexMonitor

    monitor = CortexMonitor()
    # Should not raise
    monitor.record("test/model", "success", agent=None)

    # No cost entry should be recorded without agent
    assert tracker.get_entry_count() == 0


# =============================================================================
# END-TO-END SIMULATION TESTS
# =============================================================================

def test_end_to_end_llm_usage_to_cost(tracker):
    """Simulate full end-to-end flow from LLM usage to cost tracking."""
    from python.helpers.cortex.monitor import CortexMonitor

    # Step 1: Set up pyramid budget
    tracker.set_pyramid_budget("production", 100.0)

    # Step 2: Simulate LLM calls from multiple agents in a pyramid
    monitor = CortexMonitor()

    for agent_num in range(5):
        agent = DummyAgent(number=agent_num)
        agent.set_data("last_llm_usage", {
            "input_tokens": 500 + agent_num * 100,
            "output_tokens": 200 + agent_num * 50,
            "duration_ms": 1000 + agent_num * 200,
        })
        agent.set_data("god_agent_rank", agent_num % 3)
        agent.set_data("pyramid_id", "production")

        model = "anthropic/claude-3-haiku" if agent_num % 2 == 0 else "openai/gpt-4o-mini"
        outcome = "success" if agent_num != 3 else "failure"
        monitor.record(model, outcome, agent)

    # Step 3: Verify aggregations
    assert tracker.get_entry_count() == 5

    summary = tracker.get_summary(pyramid_id="production")
    assert summary.total_calls == 5
    assert summary.total_cost > 0

    # Check by-model breakdown
    assert "anthropic/claude-3-haiku" in summary.by_model
    assert "openai/gpt-4o-mini" in summary.by_model

    # Check by-rank breakdown
    assert len(summary.by_rank) > 0

    # Check pyramid cost
    pyramid_cost = tracker.get_pyramid_cost("production", days=1)
    assert pyramid_cost == summary.total_cost


def test_aggregation_by_model_rank_and_time(tracker):
    """Test aggregation queries for reporting."""
    # Record calls from different models and ranks
    models = [
        ("ollama/phi3:mini", 0.0),  # Free
        ("anthropic/claude-3-haiku", 0.25),  # Cheap cloud
        ("openai/gpt-4o", 5.0),  # Expensive
    ]

    for model, _ in models:
        for rank in range(3):
            tracker.record_call(
                model_name=model,
                agent_number=rank,
                agent_rank=rank,
                input_tokens=1000,
                output_tokens=500,
                call_duration_ms=1000,
                pyramid_id="test",
            )

    # Check model costs
    free_cost = tracker.get_model_cost("ollama/phi3:mini", days=1)
    assert free_cost == 0.0

    expensive_cost = tracker.get_model_cost("openai/gpt-4o", days=1)
    assert expensive_cost > 0

    # Check rank costs
    rank0_cost = tracker.get_rank_cost(0, days=1)
    assert rank0_cost > 0

    # Check daily breakdown
    daily = tracker.get_daily_costs(days=7)
    assert len(daily) == 1  # All entries are today
    today = datetime.now(UTC).date().isoformat()
    assert daily.get(today, 0) > 0

    # Check top models
    top = tracker.get_top_models(limit=10, days=1)
    assert len(top) == 3
    # Most expensive should be first (gpt-4o)
    assert top[0][0] == "openai/gpt-4o"


def test_summary_filtering(tracker):
    """Test summary with various filters."""
    # Record diverse entries
    for i in range(10):
        tracker.record_call(
            model_name="ollama/kimi-k2.5:cloud" if i % 2 == 0 else "anthropic/claude-3-haiku",
            agent_number=i,
            agent_rank=i % 4,
            input_tokens=1000,
            output_tokens=500,
            call_duration_ms=1000,
            pyramid_id=f"pyramid_{i % 3}",
        )

    # Filter by pyramid
    summary_p0 = tracker.get_summary(pyramid_id="pyramid_0")
    summary_p1 = tracker.get_summary(pyramid_id="pyramid_1")
    assert summary_p0.total_calls + summary_p1.total_calls < 10

    # Filter by rank
    summary_r0 = tracker.get_summary(agent_rank=0)
    assert summary_r0.total_calls == 3  # i=0,4,8

    # Combined filter
    summary_combined = tracker.get_summary(pyramid_id="pyramid_0", agent_rank=0)
    assert summary_combined.total_calls > 0
