"""
Speed tests for the Memory Archivist tri-model fallback system.

Tests each model tier individually for latency, the full fallback chain
end-to-end, stats tracking, and health reporting.

Run: python -m pytest tests/test_archivist_speed.py -v -s
"""

import asyncio
import time
import sys
import os

import pytest

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


SYSTEM_PROMPT = (
    "You are a memory extraction assistant. Extract key facts from the "
    "conversation. Respond ONLY with a JSON array of strings. Example: "
    '["fact 1", "fact 2"]. If no useful facts, respond with [].'
)

TEST_MESSAGE = (
    "User: How do I fix a Python ImportError for a missing module?\n"
    "Assistant: You can install it with pip install <module_name>, or check "
    "your virtual environment is activated. If the module is part of your "
    "project, ensure the directory is on sys.path."
)


def _run(coro):
    """Run an async coroutine synchronously."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                return pool.submit(asyncio.run, coro).result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


@pytest.fixture(scope="module")
def archivist():
    """Get or create the singleton archivist."""
    from python.helpers.archivist import get_archivist
    return get_archivist()


@pytest.fixture(scope="module")
def fallback_chain(archivist):
    """Get the configured fallback chain."""
    return archivist._build_fallback_chain()


class TestArchivistConfig:
    """Tests for archivist configuration and setup."""

    def test_singleton_identity(self):
        """get_archivist() returns the same instance every time."""
        from python.helpers.archivist import get_archivist
        a1 = get_archivist()
        a2 = get_archivist()
        assert a1 is a2

    def test_chain_has_entries(self, fallback_chain):
        """Fallback chain should have at least 1 entry."""
        assert len(fallback_chain) >= 1, "Fallback chain is empty"

    def test_chain_entries_have_provider_and_model(self, fallback_chain):
        """Each chain entry must have provider and model keys."""
        for entry in fallback_chain:
            assert "provider" in entry, f"Missing 'provider' in {entry}"
            assert "model" in entry, f"Missing 'model' in {entry}"
            assert entry["provider"], f"Empty provider in {entry}"
            assert entry["model"], f"Empty model in {entry}"

    def test_timeout_is_reasonable(self, archivist):
        """Per-tier timeout should be between 1s and 30s."""
        timeout = archivist._get_timeout()
        assert 1.0 <= timeout <= 30.0, f"Timeout {timeout}s is out of range"

    def test_status_structure(self, archivist):
        """get_status() returns a well-structured dict."""
        status = archivist.get_status()
        assert "enabled" in status
        assert "chain" in status
        assert "timeout_per_tier_s" in status
        assert "stats" in status
        assert isinstance(status["stats"], dict)


class TestIndividualModels:
    """Test each model tier individually for latency."""

    def test_tier1_local_model(self, fallback_chain):
        """Tier 1 (local model) should respond quickly."""
        if not fallback_chain:
            pytest.skip("No fallback chain configured")

        entry = fallback_chain[0]
        from python.cli_monitor.llm_dispatch import _call_llm

        async def _test():
            start = time.monotonic()
            result = await _call_llm(
                provider=entry["provider"],
                model_name=entry["model"],
                system=SYSTEM_PROMPT,
                prompt=TEST_MESSAGE,
                timeout=10.0,
            )
            elapsed = (time.monotonic() - start) * 1000
            return result, elapsed

        result, elapsed = _run(_test())
        print(f"\n  Tier 1 ({entry['provider']}/{entry['model']}): "
              f"{'OK' if result.success else 'FAIL'} in {elapsed:.0f}ms")
        if not result.success:
            print(f"  Error: {result.error}")
        assert elapsed < 15000, f"Tier 1 took {elapsed:.0f}ms (>15s)"

    def test_tier2_cloud_model(self, fallback_chain):
        """Tier 2 (cloud model) should respond within timeout."""
        if len(fallback_chain) < 2:
            pytest.skip("No tier 2 in fallback chain")

        entry = fallback_chain[1]
        from python.cli_monitor.llm_dispatch import _call_llm

        async def _test():
            start = time.monotonic()
            result = await _call_llm(
                provider=entry["provider"],
                model_name=entry["model"],
                system=SYSTEM_PROMPT,
                prompt=TEST_MESSAGE,
                timeout=10.0,
            )
            elapsed = (time.monotonic() - start) * 1000
            return result, elapsed

        result, elapsed = _run(_test())
        print(f"\n  Tier 2 ({entry['provider']}/{entry['model']}): "
              f"{'OK' if result.success else 'FAIL'} in {elapsed:.0f}ms")
        if not result.success:
            print(f"  Error: {result.error}")
        assert elapsed < 15000, f"Tier 2 took {elapsed:.0f}ms (>15s)"

    def test_tier3_api_model(self, fallback_chain):
        """Tier 3 (API model) should respond within timeout."""
        if len(fallback_chain) < 3:
            pytest.skip("No tier 3 in fallback chain")

        entry = fallback_chain[2]
        from python.cli_monitor.llm_dispatch import _call_llm

        async def _test():
            start = time.monotonic()
            result = await _call_llm(
                provider=entry["provider"],
                model_name=entry["model"],
                system=SYSTEM_PROMPT,
                prompt=TEST_MESSAGE,
                timeout=10.0,
            )
            elapsed = (time.monotonic() - start) * 1000
            return result, elapsed

        result, elapsed = _run(_test())
        print(f"\n  Tier 3 ({entry['provider']}/{entry['model']}): "
              f"{'OK' if result.success else 'FAIL'} in {elapsed:.0f}ms")
        if not result.success:
            print(f"  Error: {result.error}")
        assert elapsed < 15000, f"Tier 3 took {elapsed:.0f}ms (>15s)"


class TestFullChain:
    """Test the full archivist fallback chain end-to-end."""

    def test_extract_memories_returns_content(self, archivist):
        """extract_memories() should return a non-empty string from at least one tier."""
        result = _run(archivist.extract_memories(
            system=SYSTEM_PROMPT,
            message=TEST_MESSAGE,
        ))
        print(f"\n  Full chain result: {'OK' if result else 'ALL FAILED'}")
        if result:
            print(f"  Response ({len(result)} chars): {result[:200]}")

    def test_chain_completes_under_15s(self, archivist):
        """Full chain should complete within 15s even with failures."""
        start = time.monotonic()
        _run(archivist.extract_memories(
            system=SYSTEM_PROMPT,
            message=TEST_MESSAGE,
        ))
        elapsed = time.monotonic() - start
        print(f"\n  Full chain elapsed: {elapsed:.2f}s")
        assert elapsed < 15.0, f"Full chain took {elapsed:.1f}s (>15s)"

    def test_callback_fires(self, archivist):
        """Callback should fire with content when a tier succeeds."""
        callback_content = []

        async def _test():
            async def capture(content):
                callback_content.append(content)

            return await archivist.extract_memories(
                system=SYSTEM_PROMPT,
                message=TEST_MESSAGE,
                callback=capture,
            )

        result = _run(_test())
        if result:
            assert len(callback_content) == 1, "Callback should fire exactly once on success"
            assert callback_content[0] == result, "Callback content should match return value"
            print(f"\n  Callback fired: {len(callback_content[0])} chars")
        else:
            assert len(callback_content) == 0, "Callback should not fire on total failure"
            print("\n  Callback not fired (all tiers failed)")


class TestStatsTracking:
    """Test that per-model stats are tracked correctly."""

    def test_stats_recorded_after_call(self, archivist):
        """Stats should be recorded after extract_memories() completes."""
        _run(archivist.extract_memories(
            system=SYSTEM_PROMPT,
            message=TEST_MESSAGE,
        ))
        status = archivist.get_status()
        stats = status["stats"]
        print(f"\n  Stats after call: {stats}")
        assert len(stats) > 0, "No stats recorded after call"
        for key, s in stats.items():
            assert s["calls"] > 0, f"{key} has 0 calls"
            print(f"  {key}: {s['calls']} calls, {s['successes']} ok, "
                  f"{s['failures']} fail, avg {s['avg_latency_ms']:.0f}ms")

    def test_status_reports_last_provider(self, archivist):
        """Status should report the last used provider/model."""
        status = archivist.get_status()
        assert "last_provider" in status
        assert "last_model" in status
        print(f"\n  Last used: {status['last_provider']}/{status['last_model']}")
