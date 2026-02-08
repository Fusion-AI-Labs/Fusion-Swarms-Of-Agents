"""Unit tests for Cost Tracker."""

from datetime import datetime, timedelta, UTC
import os

import pytest

from python.helpers.cortex import cost_tracker as cost_tracker_module
from python.helpers.cortex.cost_tracker import CostTracker

_ORIGINAL_LOAD = CostTracker._load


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


def test_cost_calculation_free_model(tracker):
    """Test free local models."""
    cost = tracker.calculate_cost("ollama/phi3:mini", 1000, 500)
    assert cost == 0.0


def test_cost_calculation_cloud_model(tracker):
    """Test cloud model pricing."""
    cost = tracker.calculate_cost("ollama/kimi-k2.5:cloud", 1000, 500)
    expected = (1000 * 0.4 + 500 * 1.2) / 1_000_000
    assert abs(cost - expected) < 0.000001


def test_cost_calculation_claude(tracker):
    """Test expensive model."""
    cost = tracker.calculate_cost("anthropic/claude-opus-4.6", 1000, 500)
    expected = (1000 * 15.0 + 500 * 75.0) / 1_000_000
    assert abs(cost - expected) < 0.000001


def test_record_call(tracker):
    """Test recording a call."""
    cost = tracker.record_call(
        model_name="ollama/kimi-k2.5:cloud",
        agent_number=0,
        agent_rank=0,
        input_tokens=1000,
        output_tokens=500,
        call_duration_ms=1000,
        success=True,
        pyramid_id="test",
    )

    assert cost > 0
    assert len(tracker.entries) == 1


def test_get_summary_empty(tracker):
    """Test summary with no entries."""
    summary = tracker.get_summary()
    assert summary.total_calls == 0
    assert summary.total_cost == 0.0


def test_get_summary(tracker):
    """Test summary with entries."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)

    summary = tracker.get_summary()
    assert summary.total_calls == 1
    assert summary.total_cost > 0


def test_pyramid_cost_aggregation(tracker):
    """Test per-pyramid costs."""
    tracker.record_call(
        "ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000, pyramid_id="p1"
    )
    tracker.record_call(
        "ollama/kimi-k2.5:cloud", 1, 1, 1000, 500, 1000, pyramid_id="p2"
    )

    cost_p1 = tracker.get_pyramid_cost("p1", days=1)
    cost_p2 = tracker.get_pyramid_cost("p2", days=1)

    assert cost_p1 > 0
    assert cost_p2 > 0
    assert abs(cost_p1 - cost_p2) < 0.000001


def test_budget_alerts(tracker, caplog):
    """Test budget alert triggering without spamming."""
    tracker.set_pyramid_budget("test", 0.01)

    with caplog.at_level("WARNING"):
        for _ in range(9):
            tracker.record_call(
                "ollama/kimi-k2.5:cloud",
                agent_number=0,
                agent_rank=0,
                input_tokens=1000,
                output_tokens=500,
                call_duration_ms=1000,
                pyramid_id="test",
            )

    warnings = [record for record in caplog.records if "BUDGET ALERT" in record.message]
    assert len(warnings) == 1

    with caplog.at_level("CRITICAL"):
        tracker.record_call(
            "ollama/kimi-k2.5:cloud",
            agent_number=0,
            agent_rank=0,
            input_tokens=1000,
            output_tokens=500,
            call_duration_ms=1000,
            pyramid_id="test",
        )

    criticals = [record for record in caplog.records if "BUDGET EXCEEDED" in record.message]
    assert len(criticals) == 1


def test_persistence(tracker, tmp_path, monkeypatch):
    """Test saving and loading."""
    tracker.set_pyramid_budget("test", 0.01)
    tracker.record_call("test_model", 0, 0, 1000, 500, 1000, pyramid_id="test")
    tracker._save()

    assert os.path.exists(tracker.persistence_file)

    CostTracker.reset_instance()
    monkeypatch.setattr(CostTracker, "_load", lambda self: None)
    new_tracker = CostTracker.get_instance()
    new_tracker.persistence_file = tracker.persistence_file
    _ORIGINAL_LOAD(new_tracker)

    assert new_tracker.get_entry_count() == 1
    assert new_tracker.pyramid_budgets.get("test") == 0.01


def test_cost_entry_and_summary_to_dict(tracker):
    """Test serialization helpers."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 1, 10, 5, 1000)
    stored = tracker.entries[0].to_dict()
    assert stored["model_name"] == "ollama/kimi-k2.5:cloud"

    summary = tracker.get_summary()
    summary_dict = summary.to_dict()
    assert summary_dict["total_calls"] == 1


def test_singleton_guard(monkeypatch):
    """CostTracker should prevent direct instantiation when singleton exists."""
    CostTracker.reset_instance()
    monkeypatch.setattr(CostTracker, "_load", lambda self: None)
    tracker_instance = CostTracker.get_instance()
    assert tracker_instance is not None
    with pytest.raises(RuntimeError):
        CostTracker()


def test_rank_model_costs_and_daily_breakdown(tracker):
    """Cover rank/model/daily aggregations."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 2, 1000, 500, 1000, pyramid_id="p1")
    tracker.record_call("anthropic/claude-3-haiku", 1, 3, 1000, 500, 1000, pyramid_id="p2")

    assert tracker.get_rank_cost(2, days=1) > 0
    assert tracker.get_model_cost("ollama/kimi-k2.5:cloud", days=1) > 0

    daily = tracker.get_daily_costs(days=7)
    assert daily

    top_models = tracker.get_top_models(limit=1, days=1)
    assert top_models and top_models[0][1] > 0


def test_total_cost_and_clear_entries(tracker):
    """Cover total cost and clearing entries."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)
    tracker.record_call("ollama/kimi-k2.5:cloud", 1, 0, 1000, 500, 1000)

    total = tracker.get_total_cost()
    assert total > 0

    with tracker.lock:
        tracker.entries[0].timestamp = datetime.now(UTC) - timedelta(days=60)

    tracker.clear_entries()
    assert tracker.get_entry_count() == 1


def test_budget_alert_state_reset(tracker, monkeypatch):
    """Ensure budget alert state resets when spend drops below threshold."""
    tracker.set_pyramid_budget("p1", 1.0)
    tracker._budget_alert_state["p1"] = "warning"
    monkeypatch.setattr(tracker, "get_pyramid_cost", lambda _pid, days=1: 0.0)
    tracker._check_budget_alert("p1")
    assert tracker._budget_alert_state["p1"] == "ok"


def test_maybe_save_and_error_paths(tracker, monkeypatch):
    """Cover _maybe_save early exit and persistence error handling."""
    tracker._dirty = False
    tracker._maybe_save()

    tracker._dirty = True
    tracker._last_save = datetime.now(UTC) - timedelta(seconds=10)
    monkeypatch.setattr(tracker, "_save", lambda: None)
    tracker._maybe_save()

    def boom(*_args, **_kwargs):
        raise OSError("boom")

    monkeypatch.setattr(CostTracker, "_load", _ORIGINAL_LOAD)
    monkeypatch.setattr(cost_tracker_module.files, "get_abs_path", boom)
    tracker._save()
    tracker._load()


def test_convenience_functions(tracker):
    """Cover get_tracker and record_llm_call helper."""
    from python.helpers.cortex.cost_tracker import get_tracker, record_llm_call

    assert get_tracker() is tracker
    record_llm_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)
    assert tracker.get_entry_count() >= 1


def test_get_average_cost_with_history(tracker):
    """Test get_average_cost returns correct average from historical data."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)
    tracker.record_call("ollama/kimi-k2.5:cloud", 1, 0, 2000, 1000, 1500)

    avg = tracker.get_average_cost("ollama/kimi-k2.5:cloud")
    # Average of two different cost entries
    cost1 = tracker.calculate_cost("ollama/kimi-k2.5:cloud", 1000, 500)
    cost2 = tracker.calculate_cost("ollama/kimi-k2.5:cloud", 2000, 1000)
    expected_avg = (cost1 + cost2) / 2
    assert abs(avg - expected_avg) < 0.000001


def test_get_average_cost_no_history(tracker):
    """Test get_average_cost returns estimate when no history available."""
    avg = tracker.get_average_cost("ollama/kimi-k2.5:cloud")
    # Should estimate from pricing table with 1000 input, 500 output
    expected = tracker.calculate_cost("ollama/kimi-k2.5:cloud", 1000, 500)
    assert abs(avg - expected) < 0.000001


def test_get_average_cost_free_model(tracker):
    """Test get_average_cost returns 0 for free models."""
    avg = tracker.get_average_cost("ollama/phi3:mini")
    assert avg == 0.0


def test_force_save(tracker):
    """Test force_save persists data immediately."""
    tracker.record_call("ollama/kimi-k2.5:cloud", 0, 0, 1000, 500, 1000)
    result = tracker.force_save()
    assert result is True
    assert os.path.exists(tracker.persistence_file)


def test_force_save_error(tracker, monkeypatch):
    """Test force_save handles errors gracefully."""
    def boom(*args, **kwargs):
        raise OSError("disk full")
    monkeypatch.setattr(cost_tracker_module.files, "get_abs_path", boom)
    result = tracker.force_save()
    assert result is False


def test_new_ollama_models_pricing(tracker):
    """Test that newly added Ollama local models are free."""
    new_models = [
        "ollama/deepseek-r1:latest",
        "ollama/deepseek-r1:14b",
        "ollama/qwen2.5-coder:latest",
        "ollama/qwen2.5-coder:14b",
        "ollama/llama3.1:latest",
        "ollama/llama3.3:latest",
        "ollama/phi4:latest",
        "ollama/gemma3:4b",
        "ollama/nomic-embed-text:latest",
        "ollama/starcoder2:latest",
        "ollama/granite4:2b",
    ]
    for model in new_models:
        cost = tracker.calculate_cost(model, 10000, 5000)
        assert cost == 0.0, f"{model} should be free but cost={cost}"


def test_new_cloud_models_pricing(tracker):
    """Test that newly added cloud models have correct pricing."""
    # claude-3.5-haiku: $0.80/$4.0 per 1M tokens
    cost = tracker.calculate_cost("anthropic/claude-3.5-haiku", 1_000_000, 1_000_000)
    assert abs(cost - (0.80 + 4.0)) < 0.01

    # o3-mini: $1.10/$4.40 per 1M tokens
    cost = tracker.calculate_cost("openai/o3-mini", 1_000_000, 1_000_000)
    assert abs(cost - (1.10 + 4.40)) < 0.01

    # gemini-2.0-flash-lite: $0.075/$0.30 per 1M tokens
    cost = tracker.calculate_cost("gemini/gemini-2.0-flash-lite", 1_000_000, 1_000_000)
    assert abs(cost - (0.075 + 0.30)) < 0.01


def test_unknown_model_conservative_default(tracker):
    """Test that unknown models use conservative default pricing."""
    cost = tracker.calculate_cost("unknown/model-x", 1000, 500)
    # Conservative default: $1.0/$3.0 per 1M tokens
    expected = (1000 * 1.0 + 500 * 3.0) / 1_000_000
    assert abs(cost - expected) < 0.000001
    assert cost > 0  # Must not be free
