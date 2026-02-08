"""
Unit tests for Provider Health Monitor.
PHM-007 implementation.
"""

import pytest
import time
from python.helpers.cortex.provider_health import (
    ProviderHealthMonitor,
    ProviderStats,
    ProviderHealth,
    get_monitor,
    record_provider_call,
    is_provider_healthy,
)


class TestProviderHealthMonitor:
    """Test suite for Provider Health Monitor."""

    @pytest.fixture
    def monitor(self):
        """Create a fresh monitor instance for each test."""
        ProviderHealthMonitor.reset_instance()
        return ProviderHealthMonitor.get_instance()

    # ========================================================================
    # INITIALIZATION TESTS (PHM-001)
    # ========================================================================

    def test_initialization(self, monitor):
        """Test monitor initialization."""
        assert monitor is not None
        assert len(monitor.providers) == 0
        assert monitor.HEALTHY_THRESHOLD == 50.0
        assert monitor.SLOW_THRESHOLD_MS == 10000
        assert monitor.HIGH_ERROR_THRESHOLD == 0.10

    def test_singleton_pattern(self, monitor):
        """Test singleton pattern works correctly."""
        monitor2 = ProviderHealthMonitor.get_instance()
        assert monitor is monitor2

    def test_convenience_functions(self, monitor):
        """Test convenience functions."""
        m = get_monitor()
        assert m is monitor

    # ========================================================================
    # RECORD CALL TESTS (PHM-001)
    # ========================================================================

    def test_record_call_success(self, monitor):
        """Test recording successful call."""
        monitor.record_call("test_provider", success=True, latency_ms=100)

        assert "test_provider" in monitor.providers
        stats = monitor.providers["test_provider"]
        assert stats.total_calls == 1
        assert stats.successful_calls == 1
        assert stats.failed_calls == 0
        assert len(stats.latencies) == 1
        assert stats.latencies[0] == 100
        assert stats.consecutive_failures == 0

    def test_record_call_failure(self, monitor):
        """Test recording failed call."""
        monitor.record_call("test_provider", success=False, latency_ms=5000)

        stats = monitor.providers["test_provider"]
        assert stats.total_calls == 1
        assert stats.successful_calls == 0
        assert stats.failed_calls == 1
        assert stats.consecutive_failures == 1
        assert stats.last_error_time is not None

    def test_record_multiple_calls(self, monitor):
        """Test recording multiple calls."""
        for i in range(10):
            success = i % 3 != 0  # 2 success, 1 failure pattern
            monitor.record_call("test", success=success, latency_ms=100 + i * 10)

        stats = monitor.providers["test"]
        assert stats.total_calls == 10
        assert stats.successful_calls == 6  # 6 successes, 4 failures
        assert stats.failed_calls == 4
        assert len(stats.latencies) == 10

    def test_consecutive_failures(self, monitor):
        """Test consecutive failure tracking."""
        # Record 3 consecutive failures
        for _ in range(3):
            monitor.record_call("bad_provider", success=False, latency_ms=1000)

        stats = monitor.providers["bad_provider"]
        assert stats.consecutive_failures == 3

        # Success resets counter
        monitor.record_call("bad_provider", success=True, latency_ms=100)
        assert stats.consecutive_failures == 0

    # ========================================================================
    # LATENCY TRACKING TESTS (PHM-002)
    # ========================================================================

    def test_average_latency(self, monitor):
        """Test average latency calculation."""
        monitor.record_call("test", True, 100)
        monitor.record_call("test", True, 200)
        monitor.record_call("test", True, 300)

        avg = monitor.get_average_latency("test")
        assert avg == 200.0

    def test_average_latency_empty(self, monitor):
        """Test average latency for unknown provider."""
        avg = monitor.get_average_latency("unknown")
        assert avg == 0.0

    def test_p99_latency(self, monitor):
        """Test p99 latency calculation."""
        # Record 100 calls with increasing latency
        for i in range(100):
            monitor.record_call("test", True, i * 10)

        p99 = monitor.get_p99_latency("test")
        # p99 should be around 990 (99th of 100 calls)
        assert 980 <= p99 <= 1000

    def test_p99_latency_small_sample(self, monitor):
        """Test p99 with small sample size."""
        monitor.record_call("test", True, 100)
        p99 = monitor.get_p99_latency("test")
        assert p99 == 100

    def test_p50_latency(self, monitor):
        """Test median latency calculation."""
        monitor.record_call("test", True, 100)
        monitor.record_call("test", True, 200)
        monitor.record_call("test", True, 300)

        p50 = monitor.get_p50_latency("test")
        assert p50 == 200.0

    def test_is_slow(self, monitor):
        """Test slow provider detection."""
        # Fast provider
        for _ in range(10):
            monitor.record_call("fast", True, 100)
        assert not monitor.is_slow("fast")

        # Slow provider
        for _ in range(10):
            monitor.record_call("slow", True, 15000)
        assert monitor.is_slow("slow")

    def test_is_slow_custom_threshold(self, monitor):
        """Test slow detection with custom threshold."""
        for _ in range(10):
            monitor.record_call("test", True, 5000)

        # Not slow at 10s threshold
        assert not monitor.is_slow("test", threshold_ms=10000)

        # Slow at 3s threshold
        assert monitor.is_slow("test", threshold_ms=3000)

    def test_latency_rolling_window(self, monitor):
        """Test latency only keeps last 100 samples."""
        # Record 150 calls
        for i in range(150):
            monitor.record_call("test", True, i)

        stats = monitor.providers["test"]
        # Should only keep last 100
        assert len(stats.latencies) == 100
        # Should have the latest values (50-149)
        assert min(stats.latencies) >= 50

    # ========================================================================
    # ERROR RATE TESTS (PHM-003)
    # ========================================================================

    def test_error_rate(self, monitor):
        """Test error rate calculation."""
        # 3 success, 1 failure = 25% error rate
        for _ in range(3):
            monitor.record_call("test", True, 100)
        monitor.record_call("test", False, 100)

        error_rate = monitor.get_error_rate("test")
        assert error_rate == 0.25

    def test_error_rate_zero(self, monitor):
        """Test error rate with no failures."""
        for _ in range(10):
            monitor.record_call("test", True, 100)

        error_rate = monitor.get_error_rate("test")
        assert error_rate == 0.0

    def test_error_rate_one_hundred(self, monitor):
        """Test error rate with all failures."""
        for _ in range(10):
            monitor.record_call("test", False, 100)

        error_rate = monitor.get_error_rate("test")
        assert error_rate == 1.0

    def test_success_rate(self, monitor):
        """Test success rate calculation."""
        for _ in range(7):
            monitor.record_call("test", True, 100)
        for _ in range(3):
            monitor.record_call("test", False, 100)

        success_rate = monitor.get_success_rate("test")
        assert success_rate == 0.7

    def test_is_failing(self, monitor):
        """Test failing provider detection."""
        # Healthy provider (5% error rate)
        for _ in range(19):
            monitor.record_call("healthy", True, 100)
        monitor.record_call("healthy", False, 100)
        assert not monitor.is_failing("healthy")

        # Failing provider (20% error rate)
        for _ in range(8):
            monitor.record_call("failing", True, 100)
        for _ in range(2):
            monitor.record_call("failing", False, 100)
        assert monitor.is_failing("failing")

    def test_is_failing_custom_threshold(self, monitor):
        """Test failing detection with custom threshold."""
        # 15% error rate
        for _ in range(85):
            monitor.record_call("test", True, 100)
        for _ in range(15):
            monitor.record_call("test", False, 100)

        error_rate = monitor.get_error_rate("test")
        assert 0.14 <= error_rate <= 0.16

        # Not failing at 20% threshold
        assert not monitor.is_failing("test", threshold=0.20)

        # Failing at 10% threshold
        assert monitor.is_failing("test", threshold=0.10)

    def test_get_consecutive_failures(self, monitor):
        """Test consecutive failure count."""
        monitor.record_call("test", False, 100)
        monitor.record_call("test", False, 100)
        monitor.record_call("test", False, 100)

        count = monitor.get_consecutive_failures("test")
        assert count == 3

    # ========================================================================
    # HEALTH SCORE TESTS (PHM-004)
    # ========================================================================

    def test_health_score_perfect(self, monitor):
        """Test health score for perfect provider."""
        # 100 successful fast calls
        for _ in range(100):
            monitor.record_call("perfect", True, 500)

        score = monitor.get_health_score("perfect")
        assert score == 100.0

    def test_health_score_high_errors(self, monitor):
        """Test health score with high error rate."""
        # 10 failures, 0 success
        for _ in range(10):
            monitor.record_call("bad_provider", False, 100)

        score = monitor.get_health_score("bad_provider")
        assert score < 50.0  # Should be unhealthy
        assert score >= 0.0  # But not negative

    def test_health_score_high_latency(self, monitor):
        """Test health score with high latency."""
        # Successful but very slow calls
        for _ in range(10):
            monitor.record_call("slow_provider", True, 15000)

        score = monitor.get_health_score("slow_provider")
        assert score < 50.0  # Should be unhealthy due to latency

    def test_health_score_moderate_errors(self, monitor):
        """Test health score with moderate errors."""
        # 80% success, 20% failure
        for _ in range(8):
            monitor.record_call("moderate", True, 500)
        for _ in range(2):
            monitor.record_call("moderate", False, 500)

        score = monitor.get_health_score("moderate")
        # Should be between 50-100 (unhealthy to acceptable)
        assert 50.0 <= score <= 100.0

    def test_health_score_consecutive_failures(self, monitor):
        """Test health score penalizes consecutive failures."""
        # Record 5 consecutive failures
        for _ in range(5):
            monitor.record_call("critical", False, 100)

        score = monitor.get_health_score("critical")
        # Should be very low due to consecutive failures
        assert score < 20.0

    def test_health_score_latency_tiers(self, monitor):
        """Test health score latency tier calculations."""
        # Excellent latency (<1s)
        for _ in range(10):
            monitor.record_call("fast", True, 500)
        fast_score = monitor.get_health_score("fast")

        # Good latency (<3s)
        ProviderHealthMonitor.reset_instance()
        monitor = ProviderHealthMonitor.get_instance()
        for _ in range(10):
            monitor.record_call("medium", True, 2000)
        medium_score = monitor.get_health_score("medium")

        # Slow latency (>10s)
        ProviderHealthMonitor.reset_instance()
        monitor = ProviderHealthMonitor.get_instance()
        for _ in range(10):
            monitor.record_call("slow", True, 12000)
        slow_score = monitor.get_health_score("slow")

        # Fast should have best score
        assert fast_score > medium_score
        assert medium_score > slow_score

    # ========================================================================
    # HEALTH CHECK TESTS (PHM-005)
    # ========================================================================

    def test_is_healthy(self, monitor):
        """Test is_healthy check."""
        # Healthy provider
        for _ in range(10):
            monitor.record_call("good", True, 100)

        assert monitor.is_healthy("good") == True

        # Unhealthy provider
        for _ in range(10):
            monitor.record_call("bad", False, 100)

        assert monitor.is_healthy("bad") == False

    def test_is_healthy_unknown_provider(self, monitor):
        """Test is_healthy for unknown provider."""
        # Unknown providers are assumed healthy
        assert monitor.is_healthy("unknown") == True

    def test_is_healthy_custom_threshold(self, monitor):
        """Test is_healthy with custom threshold."""
        # Provider with score ~70
        for _ in range(7):
            monitor.record_call("test", True, 100)
        for _ in range(3):
            monitor.record_call("test", False, 100)

        # Healthy at threshold 50
        assert monitor.is_healthy("test", threshold=50.0)

        # Might be unhealthy at threshold 80
        # (depends on exact score calculation)

    def test_get_health_report(self, monitor):
        """Test comprehensive health report."""
        # Record some calls
        for _ in range(8):
            monitor.record_call("test", True, 200)
        for _ in range(2):
            monitor.record_call("test", False, 1000)

        report = monitor.get_health_report("test")

        assert report.provider == "test"
        assert 0.0 <= report.health_score <= 100.0
        assert report.total_calls == 10
        assert report.error_rate == 0.2
        assert report.avg_latency_ms > 0
        assert report.p99_latency_ms > 0
        assert report.recommendation is not None

    def test_get_health_report_unknown(self, monitor):
        """Test health report for unknown provider."""
        report = monitor.get_health_report("unknown")

        assert report.provider == "unknown"
        assert report.health_score == 100.0
        assert report.is_healthy == True
        assert report.total_calls == 0
        assert report.recommendation == "No data available"

    # ========================================================================
    # COMPARISON & RANKING TESTS
    # ========================================================================

    def test_get_healthiest_providers(self, monitor):
        """Test getting healthiest providers."""
        # Create providers with different health
        for _ in range(10):
            monitor.record_call("good", True, 100)

        for _ in range(5):
            monitor.record_call("medium", True, 100)
        for _ in range(5):
            monitor.record_call("medium", False, 100)

        for _ in range(10):
            monitor.record_call("bad", False, 100)

        healthiest = monitor.get_healthiest_providers(limit=3)

        # Should be ordered by health
        assert len(healthiest) == 3
        assert healthiest[0][0] == "good"
        # Scores should be descending
        assert healthiest[0][1] >= healthiest[1][1] >= healthiest[2][1]

    def test_get_all_health_reports(self, monitor):
        """Test getting all health reports."""
        monitor.record_call("provider1", True, 100)
        monitor.record_call("provider2", False, 1000)

        reports = monitor.get_all_health_reports()

        assert len(reports) == 2
        assert all(isinstance(r, ProviderHealth) for r in reports)

    # ========================================================================
    # UTILITY TESTS
    # ========================================================================

    def test_get_provider_stats(self, monitor):
        """Test getting raw provider stats."""
        monitor.record_call("test", True, 100)

        stats = monitor.get_provider_stats("test")
        assert isinstance(stats, ProviderStats)
        assert stats.total_calls == 1

        # Unknown provider
        unknown_stats = monitor.get_provider_stats("unknown")
        assert unknown_stats is None

    def test_get_all_providers(self, monitor):
        """Test getting list of all providers."""
        monitor.record_call("provider1", True, 100)
        monitor.record_call("provider2", True, 200)
        monitor.record_call("provider3", False, 300)

        providers = monitor.get_all_providers()
        assert len(providers) == 3
        assert "provider1" in providers
        assert "provider2" in providers
        assert "provider3" in providers

    def test_reset_provider(self, monitor):
        """Test resetting a single provider."""
        monitor.record_call("test", True, 100)
        assert "test" in monitor.providers

        monitor.reset_provider("test")
        assert "test" not in monitor.providers

    def test_reset_all(self, monitor):
        """Test resetting all providers."""
        monitor.record_call("provider1", True, 100)
        monitor.record_call("provider2", False, 200)

        monitor.reset_all()
        assert len(monitor.providers) == 0

    # ========================================================================
    # INTEGRATION TESTS
    # ========================================================================

    def test_convenience_function_record(self, monitor):
        """Test convenience function for recording."""
        record_provider_call("test", True, 150)

        # Should use the same singleton
        stats = monitor.get_provider_stats("test")
        assert stats is not None
        assert stats.total_calls == 1

    def test_convenience_function_is_healthy(self, monitor):
        """Test convenience function for health check."""
        for _ in range(10):
            record_provider_call("test", True, 100)

        result = is_provider_healthy("test")
        assert result == True

    def test_thread_safety(self, monitor):
        """Test thread-safe operations."""
        import threading

        def record_calls(provider, count):
            for _ in range(count):
                monitor.record_call(provider, True, 100)

        # Create multiple threads
        threads = [
            threading.Thread(target=record_calls, args=("provider1", 50)),
            threading.Thread(target=record_calls, args=("provider2", 50)),
            threading.Thread(target=record_calls, args=("provider1", 50)),
        ]

        # Start all threads
        for t in threads:
            t.start()

        # Wait for completion
        for t in threads:
            t.join()

        # Verify counts
        stats1 = monitor.get_provider_stats("provider1")
        stats2 = monitor.get_provider_stats("provider2")

        assert stats1.total_calls == 100  # Two threads x 50
        assert stats2.total_calls == 50


# ============================================================================
# INTEGRATION & EDGE CASE TESTS
# ============================================================================

class TestProviderHealthEdgeCases:
    """Test edge cases and integration scenarios."""

    @pytest.fixture
    def monitor(self):
        """Create a fresh monitor instance."""
        ProviderHealthMonitor.reset_instance()
        return ProviderHealthMonitor.get_instance()

    def test_no_calls(self, monitor):
        """Test behavior with no calls recorded."""
        assert len(monitor.get_all_providers()) == 0
        assert monitor.get_health_score("unknown") == 100.0
        assert monitor.is_healthy("unknown") == True

    def test_single_call(self, monitor):
        """Test with single call."""
        monitor.record_call("test", True, 100)

        stats = monitor.get_provider_stats("test")
        assert stats.total_calls == 1
        assert monitor.get_average_latency("test") == 100.0

    def test_alternating_success_failure(self, monitor):
        """Test alternating success and failure."""
        for i in range(20):
            success = i % 2 == 0
            monitor.record_call("alternating", success, 100)

        error_rate = monitor.get_error_rate("alternating")
        assert 0.45 <= error_rate <= 0.55  # ~50% error rate

    def test_recovery_after_failures(self, monitor):
        """Test provider recovery after failures."""
        # Start with failures
        for _ in range(10):
            monitor.record_call("recovering", False, 1000)

        initial_score = monitor.get_health_score("recovering")
        assert initial_score < 50.0

        # Then recover with successes
        for _ in range(50):
            monitor.record_call("recovering", True, 100)

        final_score = monitor.get_health_score("recovering")
        assert final_score > initial_score

    def test_recommendation_messages(self, monitor):
        """Test recommendation messages for different scenarios."""
        # Healthy provider
        for _ in range(10):
            monitor.record_call("healthy", True, 100)
        report1 = monitor.get_health_report("healthy")
        assert "Healthy" in report1.recommendation or "safe" in report1.recommendation

        # High error rate
        ProviderHealthMonitor.reset_instance()
        monitor = ProviderHealthMonitor.get_instance()
        for _ in range(10):
            monitor.record_call("errors", False, 100)
        report2 = monitor.get_health_report("errors")
        assert "error" in report2.recommendation.lower() or "critical" in report2.recommendation.lower()

        # Slow provider
        ProviderHealthMonitor.reset_instance()
        monitor = ProviderHealthMonitor.get_instance()
        for _ in range(10):
            monitor.record_call("slow", True, 15000)
        report3 = monitor.get_health_report("slow")
        assert "slow" in report3.recommendation.lower() or "latency" in report3.recommendation.lower()


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.provider_health", "--cov-report=term-missing"])
