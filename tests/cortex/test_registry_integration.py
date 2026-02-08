"""Integration tests for Registry.

Covers:
- Persistence across restarts
- Concurrent updates and reads
- Performance under load
- Multi-pyramid persistence
- Export/import round-trip
- Full lifecycle scenarios
"""

import json
import os
from datetime import datetime, timedelta, UTC
import threading
import time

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


# ---- Persistence across restarts ----


def test_persistence_across_restarts(registry):
    """Test registry persists and loads correctly."""
    registry.record_outcome("test_model", "success")
    registry.force_save()

    registry_module.ModelCapabilityRegistry._instance = None
    new_registry = registry_module.get_registry()

    profile = new_registry.get_profile_for_pyramid("test_model", None)
    assert profile is not None
    assert profile.total_attempts == 1


def test_multi_pyramid_persistence_across_restarts(registry):
    """Test multi-pyramid profiles survive restart."""
    # Record different outcomes in different pyramids
    for _ in range(5):
        registry.record_outcome("shared_model", "success", pyramid_id="alpha")
    for _ in range(5):
        registry.record_outcome("shared_model", "failure", pyramid_id="beta")
    registry.record_outcome("global_model", "success")
    registry.force_save()

    # Simulate restart
    registry_module.ModelCapabilityRegistry._instance = None
    reloaded = registry_module.get_registry()

    alpha = reloaded.get_profile_for_pyramid("shared_model", "alpha")
    beta = reloaded.get_profile_for_pyramid("shared_model", "beta")
    glob = reloaded.get_profile_for_pyramid("global_model", None)

    assert alpha is not None
    assert beta is not None
    assert glob is not None
    assert alpha.successes == 5
    assert alpha.failures == 0
    assert beta.failures == 5
    assert beta.successes == 0
    assert glob.total_attempts == 1


def test_tier_reclassification_persists(registry):
    """Test that tier changes survive a restart."""
    # Start with unknown/heuristic tier, drive to native via outcomes
    for _ in range(20):
        registry.record_outcome("promo_model", "success")
    assert registry.get_profile("promo_model").tier == "native"
    registry.force_save()

    registry_module.ModelCapabilityRegistry._instance = None
    reloaded = registry_module.get_registry()

    profile = reloaded.get_profile("promo_model")
    assert profile.tier == "native"
    assert profile.total_attempts == 20
    assert profile.format_compliance == 1.0


# ---- Concurrent updates ----


def test_concurrent_load(registry):
    """Test registry performance under concurrent load."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    def worker():
        for i in range(1000):
            registry.record_outcome(f"model_{i % 10}", "success")
            registry.get_profile(f"model_{i % 10}")

    start = time.time()
    threads = [threading.Thread(target=worker) for _ in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    elapsed = time.time() - start

    assert elapsed < 10.0


def test_no_data_corruption_under_stress(registry):
    """Test no data corruption under high concurrency."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    def writer():
        for _ in range(100):
            registry.record_outcome("stress_model", "success")

    threads = [threading.Thread(target=writer) for _ in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    profile = registry.get_profile("stress_model")
    assert profile.total_attempts == 5000


def test_concurrent_mixed_reads_writes(registry):
    """Test concurrent reads and writes do not deadlock or corrupt."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)
    errors = []

    def writer(tid):
        try:
            for i in range(200):
                registry.record_outcome(f"rw_model_{tid}", "success")
        except Exception as e:
            errors.append(e)

    def reader(tid):
        try:
            for i in range(200):
                registry.get_profile(f"rw_model_{tid % 5}")
                registry.stats()
                registry.get_models_by_tier("native")
                registry.all_profiles()
        except Exception as e:
            errors.append(e)

    threads = []
    for i in range(10):
        threads.append(threading.Thread(target=writer, args=(i,)))
        threads.append(threading.Thread(target=reader, args=(i,)))

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0, f"Errors during concurrent access: {errors}"
    total_stats = registry.stats()
    assert total_stats["total_attempts"] == 2000  # 10 writers x 200


def test_concurrent_export_import(registry):
    """Test export/import under concurrency does not corrupt state."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)
    errors = []

    # Seed some data
    for i in range(5):
        for _ in range(10):
            registry.record_outcome(f"exp_model_{i}", "success")

    def exporter():
        try:
            for _ in range(50):
                data = registry.export_registry()
                assert "profiles" in data
                assert "version" in data
        except Exception as e:
            errors.append(e)

    def writer():
        try:
            for _ in range(50):
                registry.record_outcome("exp_model_0", "success")
        except Exception as e:
            errors.append(e)

    threads = []
    for _ in range(5):
        threads.append(threading.Thread(target=exporter))
        threads.append(threading.Thread(target=writer))

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0, f"Errors during concurrent export: {errors}"


def test_concurrent_confidence_scoring(registry):
    """Test confidence scoring consistency under concurrency."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    # Seed model with known data
    for _ in range(20):
        registry.record_outcome("conf_model", "success")
    registry.get_profile("conf_model").average_cost = 0.001

    scores = []
    lock = threading.Lock()

    def scorer():
        for _ in range(100):
            score = registry.get_confidence_score("conf_model")
            with lock:
                scores.append(score)

    threads = [threading.Thread(target=scorer) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(scores) == 1000
    # All scores should be identical since no writes happening
    assert len(set(scores)) == 1, f"Got inconsistent scores: {set(scores)}"


# ---- Performance under load ----


def test_record_outcome_performance(registry):
    """Test record_outcome throughput: >5000 ops/sec."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    count = 5000
    start = time.time()
    for i in range(count):
        registry.record_outcome(f"perf_model_{i % 20}", "success")
    elapsed = time.time() - start

    ops_per_sec = count / elapsed
    assert ops_per_sec > 5000, (
        f"record_outcome too slow: {ops_per_sec:.0f} ops/sec (target: >5000)"
    )


def test_get_profile_performance(registry):
    """Test get_profile throughput: >10000 ops/sec."""
    # Seed some profiles first
    for i in range(20):
        registry.record_outcome(f"perf_model_{i}", "success")

    count = 10000
    start = time.time()
    for i in range(count):
        registry.get_profile(f"perf_model_{i % 20}")
    elapsed = time.time() - start

    ops_per_sec = count / elapsed
    assert ops_per_sec > 10000, (
        f"get_profile too slow: {ops_per_sec:.0f} ops/sec (target: >10000)"
    )


def test_stats_performance(registry):
    """Test stats computation performance with many profiles."""
    registry._save_interval = timedelta(hours=1)
    registry._last_save = datetime.now(UTC)

    # Seed 100 models
    for i in range(100):
        for _ in range(10):
            registry.record_outcome(f"stat_model_{i}", "success")

    count = 1000
    start = time.time()
    for _ in range(count):
        registry.stats()
    elapsed = time.time() - start

    ops_per_sec = count / elapsed
    assert ops_per_sec > 1000, (
        f"stats too slow: {ops_per_sec:.0f} ops/sec (target: >1000)"
    )


def test_confidence_score_performance(registry):
    """Test confidence score calculation performance."""
    # Seed model
    for _ in range(10):
        registry.record_outcome("speed_model", "success")
    registry.get_profile("speed_model").average_cost = 0.001

    count = 10000
    start = time.time()
    for _ in range(count):
        registry.get_confidence_score("speed_model")
    elapsed = time.time() - start

    ops_per_sec = count / elapsed
    assert ops_per_sec > 10000, (
        f"get_confidence_score too slow: {ops_per_sec:.0f} ops/sec (target: >10000)"
    )


# ---- Export/import round-trip ----


def test_export_import_roundtrip(registry):
    """Test full export → new instance → import → verify."""
    # Create diverse data
    models = [
        ("model_a", "success", "p1"),
        ("model_a", "failure", "p2"),
        ("model_b", "success", None),
        ("model_c", "translated", "p1"),
    ]
    for model, outcome, pid in models:
        for _ in range(10):
            registry.record_outcome(model, outcome, pyramid_id=pid)

    exported = registry.export_registry()
    assert exported["version"] == "1.0"
    assert len(exported["profiles"]) == 4

    # Create new instance
    registry_module.ModelCapabilityRegistry._instance = None
    new_registry = registry_module.get_registry()
    new_registry.import_registry(exported)

    # Verify all profiles survived
    p1_a = new_registry.get_profile_for_pyramid("model_a", "p1")
    p2_a = new_registry.get_profile_for_pyramid("model_a", "p2")
    none_b = new_registry.get_profile_for_pyramid("model_b", None)
    p1_c = new_registry.get_profile_for_pyramid("model_c", "p1")

    assert p1_a is not None and p1_a.successes == 10
    assert p2_a is not None and p2_a.failures == 10
    assert none_b is not None and none_b.successes == 10
    assert p1_c is not None and p1_c.translated == 10


def test_export_import_preserves_recent_outcomes(registry):
    """Test that recent_outcomes deque survives export/import."""
    outcomes_pattern = ["success", "failure", "translated"] * 10
    for outcome in outcomes_pattern:
        registry.record_outcome("outcome_model", outcome)

    exported = registry.export_registry()

    registry_module.ModelCapabilityRegistry._instance = None
    new_registry = registry_module.get_registry()
    new_registry.import_registry(exported)

    recent = new_registry.get_recent_outcomes("outcome_model")
    assert len(recent) == 30
    assert recent[-1] == "translated"
    assert recent[-2] == "failure"
    assert recent[-3] == "success"


# ---- Full lifecycle ----


def test_full_lifecycle(registry):
    """Test complete lifecycle: create → update → reclassify → save → reload → verify."""
    # Step 1: Fresh model starts unknown
    profile = registry.get_profile("lifecycle_model")
    initial_tier = profile.tier

    # Step 2: Record many successes to reach native
    for _ in range(20):
        registry.record_outcome("lifecycle_model", "success")
    assert registry.get_profile("lifecycle_model").tier == "native"

    # Step 3: Verify confidence score works
    score = registry.get_confidence_score("lifecycle_model")
    assert score > 0

    # Step 4: Verify appears in tier listing
    native_models = registry.get_models_by_tier("native")
    assert "lifecycle_model" in native_models

    # Step 5: Save and reload
    registry.force_save()
    registry_module.ModelCapabilityRegistry._instance = None
    reloaded = registry_module.get_registry()

    # Step 6: Verify all data survived
    reloaded_profile = reloaded.get_profile("lifecycle_model")
    assert reloaded_profile.tier == "native"
    assert reloaded_profile.total_attempts == 20
    assert reloaded_profile.successes == 20
    assert reloaded_profile.format_compliance == 1.0

    # Step 7: Verify tier listing still works
    native_models_after = reloaded.get_models_by_tier("native")
    assert "lifecycle_model" in native_models_after

    # Step 8: Record failures to trigger demotion
    for _ in range(80):
        reloaded.record_outcome("lifecycle_model", "failure")
    assert reloaded.get_profile("lifecycle_model").tier != "native"


def test_multi_model_comparison_lifecycle(registry):
    """Test compare_models through a full data lifecycle."""
    # Set up two models with different performance
    for _ in range(20):
        registry.record_outcome("fast_model", "success")
        registry.record_outcome("slow_model", "failure")

    # Compare
    result = registry.compare_models("fast_model", "slow_model")
    assert result["winner"] == "model1"  # fast_model is model1
    assert result["comparison"]["compliance"][0] > result["comparison"]["compliance"][1]

    # Save and reload
    registry.force_save()
    registry_module.ModelCapabilityRegistry._instance = None
    reloaded = registry_module.get_registry()

    # Compare again after reload
    result2 = reloaded.compare_models("fast_model", "slow_model")
    assert result2["winner"] == "model1"
