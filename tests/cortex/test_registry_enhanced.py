"""Unit tests for enhanced Registry."""

import json
import os
from datetime import datetime, timedelta, UTC
import threading

import pytest

from python.helpers.cortex import registry as registry_module


@pytest.fixture()
def registry(tmp_path, monkeypatch):
    """Provide a fresh registry instance with an isolated persistence path."""
    monkeypatch.setattr(
        registry_module, "PERSIST_PATH", str(tmp_path / "cortex_registry.json")
    )
    registry_module.ModelCapabilityRegistry._instance = None
    return registry_module.get_registry()


def test_thread_safe_concurrent_access(registry):
    """Test registry with 100 concurrent threads."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    def worker():
        for i in range(100):
            registry.record_outcome(f"model_{i % 10}", "success")

    threads = [threading.Thread(target=worker) for _ in range(100)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    stats = registry.stats()
    assert stats["total_attempts"] == 10000
    assert stats["total_models"] == 10


def test_lazy_saving_reduces_io(registry, monkeypatch):
    """Test that lazy saving reduces disk I/O."""
    calls = {"count": 0}

    def fake_save_locked():
        calls["count"] += 1
        registry._dirty = False
        registry._last_save = datetime.now(UTC)

    monkeypatch.setattr(registry, "_save_locked", fake_save_locked)
    registry._last_save = datetime.now(UTC) - registry._save_interval - timedelta(seconds=1)

    for _ in range(1000):
        registry.record_outcome("test_model", "success")

    assert calls["count"] == 1


def test_multi_pyramid_support(registry):
    """Test different profiles for different pyramids."""
    registry.record_outcome("model", "success", pyramid_id="pyramid_1")
    registry.record_outcome("model", "failure", pyramid_id="pyramid_2")

    p1 = registry.get_profile_for_pyramid("model", "pyramid_1")
    p2 = registry.get_profile_for_pyramid("model", "pyramid_2")

    assert p1 is not None
    assert p2 is not None
    assert p1.format_compliance != p2.format_compliance
    assert registry.get_profile_for_pyramid("missing", "pyramid_1") is None


def test_get_models_by_tier(registry):
    """Test tier filtering."""
    for _ in range(10):
        registry.record_outcome("native_model", "success")
    for _ in range(10):
        registry.record_outcome("hopeless_model", "failure")

    native = registry.get_models_by_tier("native")
    hopeless = registry.get_models_by_tier("hopeless")

    assert "native_model" in native
    assert "hopeless_model" in hopeless
    assert registry.get_models_by_tier("unknown_tier") == []


def test_confidence_score_calculation(registry):
    """Test confidence score is 0-100 and sensitive to compliance."""
    registry.record_outcome("good_model", "success")
    registry.record_outcome("bad_model", "failure")

    registry.get_profile("good_model").average_cost = 0.0004
    registry.get_profile("bad_model").average_cost = 0.0004

    good = registry.get_confidence_score("good_model")
    bad = registry.get_confidence_score("bad_model")

    assert 0 <= good <= 100
    assert 0 <= bad <= 100
    assert good > bad


def test_tier_reclassification(registry):
    """Test automatic tier promotion/demotion."""
    for _ in range(10):
        registry.record_outcome("promote_model", "success")
    for _ in range(10):
        registry.record_outcome("demote_model", "failure")

    assert registry.get_profile("promote_model").tier == "native"
    assert registry.get_profile("demote_model").tier == "hopeless"


def test_export_import(registry):
    """Test export/import preserves data."""
    registry.record_outcome("test_model", "success", pyramid_id="pyramid_1")

    data = registry.export_registry()
    registry_module.ModelCapabilityRegistry._instance = None
    new_registry = registry_module.get_registry()
    new_registry.import_registry(data)

    profile = new_registry.get_profile_for_pyramid("test_model", "pyramid_1")
    assert profile is not None
    assert profile.total_attempts == 1


def test_historical_outcomes(registry):
    """Test recent outcomes tracking."""
    for i in range(110):
        registry.record_outcome(
            "history_model", "success" if i % 2 == 0 else "failure"
        )

    outcomes = registry.get_recent_outcomes("history_model")
    assert len(outcomes) == 100
    assert outcomes[-1] == "failure"

    profile = registry.get_profile("history_model")
    assert profile.format_compliance == pytest.approx(0.5)


def test_compare_models(registry):
    """Test model comparison output."""
    registry.record_outcome("model1", "success")
    registry.record_outcome("model2", "failure")

    comparison = registry.compare_models("model1", "model2")
    assert comparison["winner"] == "model1"
    assert "comparison" in comparison


def test_profile_helpers_and_heuristics():
    """Cover profile helpers and heuristic tier mapping."""
    profile = registry_module.CapabilityProfile(model="alpha")
    assert profile.model_name == "alpha"

    profile.total_attempts = 2
    profile.successes = 1
    profile.recent_outcomes.clear()
    profile.update_compliance()
    assert profile.format_compliance == 0.5

    profile.format_compliance = 0.2
    assert profile._classify() == ("translated", "heavy")

    profile.record_outcome("translated")
    assert profile.translated == 1

    assert registry_module._heuristic_tier("claude-3-opus")[0] == "native"
    assert registry_module._heuristic_tier("kimi-k2.5")[0] == "assisted"
    assert registry_module._heuristic_tier("phi3:mini")[0] == "translated"
    assert registry_module._heuristic_tier("unknown-model")[0] == "unknown"


def test_get_tier_is_native_and_all_profiles_filter(registry):
    """Cover get_tier, is_native, and pyramid filtering in all_profiles."""
    for _ in range(10):
        registry.record_outcome("native_p1", "success", pyramid_id="p1")
    for _ in range(10):
        registry.record_outcome("native_p2", "success", pyramid_id="p2")

    assert registry.get_tier("native_p1", pyramid_id="p1") == "native"
    assert registry.is_native("native_p1", pyramid_id="p1") is True

    profiles_p1 = registry.all_profiles(pyramid_id="p1")
    assert "p1:native_p1" in profiles_p1
    assert "p2:native_p2" not in profiles_p1


def test_confidence_score_missing_profile_and_target_tier(registry):
    """Cover missing profile and target tier matching for confidence score."""
    assert registry.get_confidence_score("missing_model") == 0.0

    registry.record_outcome("tiered_model", "success")
    score = registry.get_confidence_score("tiered_model", target_tier="translated")
    assert 0 <= score <= 100


def test_check_tier_reclassification_missing_profile(registry):
    """Cover check_tier_reclassification early return when missing profile."""
    registry.check_tier_reclassification("missing_model")


def test_import_registry_version_mismatch(registry):
    """Cover import_registry version mismatch handling."""
    registry.import_registry({"version": "2.0", "profiles": {}})
    assert registry.stats()["total_models"] == 0


def test_import_registry_conflict_and_key_parsing(registry):
    """Cover import registry key parsing and conflict resolution."""
    for _ in range(2):
        registry.record_outcome("conflict_model", "success", pyramid_id="p1")

    data = {
        "version": "1.0",
        "profiles": {
            "p1:conflict_model": {
                "model": "conflict_model",
                "total_attempts": 1,
                "successes": 1,
            },
            "p2:conflict_model": {
                "model": "conflict_model",
                "total_attempts": 1,
                "successes": 0,
                "recent_outcomes": ["failure"],
            },
        },
    }

    registry.import_registry(data)

    profile_p1 = registry.get_profile_for_pyramid("conflict_model", "p1")
    profile_p2 = registry.get_profile_for_pyramid("conflict_model", "p2")

    assert profile_p1.total_attempts >= 2
    assert profile_p2 is not None
    assert profile_p2.format_compliance == 0.0


def test_get_recent_outcomes_missing_profile(registry):
    """Cover empty recent outcomes for missing profile."""
    assert registry.get_recent_outcomes("unknown_model") == []


def test_determine_winner_branches(registry):
    """Cover winner determination branches and cost tiebreaker."""
    profile1 = registry.get_profile("winner_model")
    profile2 = registry.get_profile("loser_model")

    profile1.format_compliance = 0.5
    profile2.format_compliance = 0.5
    profile1.average_cost = 0.001
    profile2.average_cost = 0.01

    assert registry._determine_winner(profile1, profile2) == "model1"
    assert registry._determine_winner(None, profile2) == "model2"
    assert registry._determine_winner(profile1, None) == "model1"


def test_save_and_load_wrappers(registry, monkeypatch):
    """Cover save/load wrapper methods and scheduling."""
    flags = {"save": 0, "load": 0}

    def fake_save_locked():
        flags["save"] += 1

    def fake_load_locked():
        flags["load"] += 1

    monkeypatch.setattr(registry, "_save_locked", fake_save_locked)
    monkeypatch.setattr(registry, "_load_locked", fake_load_locked)

    registry._dirty = True
    registry._last_save = datetime.now(UTC) - registry._save_interval - timedelta(seconds=1)

    registry._maybe_save()
    registry._save()
    registry._load()

    assert flags["save"] >= 2
    assert flags["load"] == 1


def test_save_locked_exception(registry, monkeypatch):
    """Cover save error handling path."""
    def boom(*_args, **_kwargs):
        raise OSError("boom")

    monkeypatch.setattr(registry_module.files, "get_abs_path", boom)
    registry._dirty = True
    registry._save_locked()


def test_load_locked_parses_profiles(registry):
    """Cover load logic for persisted profiles."""
    path = registry_module.files.get_abs_path(registry_module.PERSIST_PATH)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    data = {
        "p1:loaded_model": {
            "model": "loaded_model",
            "total_attempts": 1,
            "successes": 1,
        }
    }
    with open(path, "w") as handle:
        json.dump(data, handle)

    registry._profiles.clear()
    with registry.lock:
        registry._load_locked()

    loaded = registry.get_profile_for_pyramid("loaded_model", "p1")
    assert loaded is not None
