#!/usr/bin/env python3
"""Provider Health Monitor Demonstration Script"""

from python.helpers.cortex.provider_health import (
    ProviderHealthMonitor,
    get_monitor,
    record_provider_call,
    is_provider_healthy
)


def main():
    print("=" * 70)
    print("PROVIDER HEALTH MONITOR - DEMONSTRATION")
    print("=" * 70)

    # Get monitor instance
    monitor = get_monitor()
    print(f"\n✅ Monitor initialized: {monitor}")

    # Test 1: Healthy Provider
    print("\n" + "-" * 70)
    print("TEST 1: Healthy Provider (fast, no errors)")
    print("-" * 70)
    for i in range(20):
        monitor.record_call("anthropic", success=True, latency_ms=150 + i * 5)

    print(f"Health Score: {monitor.get_health_score('anthropic'):.1f}")
    print(f"Avg Latency: {monitor.get_average_latency('anthropic'):.1f}ms")
    print(f"P99 Latency: {monitor.get_p99_latency('anthropic'):.1f}ms")
    print(f"Error Rate: {monitor.get_error_rate('anthropic'):.1%}")
    print(f"Is Healthy: {monitor.is_healthy('anthropic')}")

    # Test 2: Provider with Errors
    print("\n" + "-" * 70)
    print("TEST 2: Provider with Errors (20% failure rate)")
    print("-" * 70)
    for i in range(8):
        monitor.record_call("openai", success=True, latency_ms=300)
    for i in range(2):
        monitor.record_call("openai", success=False, latency_ms=1000)

    print(f"Health Score: {monitor.get_health_score('openai'):.1f}")
    print(f"Error Rate: {monitor.get_error_rate('openai'):.1%}")
    print(f"Success Rate: {monitor.get_success_rate('openai'):.1%}")
    print(f"Is Healthy: {monitor.is_healthy('openai')}")

    # Test 3: Slow Provider
    print("\n" + "-" * 70)
    print("TEST 3: Slow Provider (high latency)")
    print("-" * 70)
    for i in range(15):
        monitor.record_call("gemini", success=True, latency_ms=12000 + i * 100)

    print(f"Health Score: {monitor.get_health_score('gemini'):.1f}")
    print(f"Avg Latency: {monitor.get_average_latency('gemini'):.1f}ms")
    print(f"P99 Latency: {monitor.get_p99_latency('gemini'):.1f}ms")
    print(f"Is Slow: {monitor.is_slow('gemini')}")
    print(f"Is Healthy: {monitor.is_healthy('gemini')}")

    # Test 4: Critical Provider (consecutive failures)
    print("\n" + "-" * 70)
    print("TEST 4: Critical Provider (5 consecutive failures)")
    print("-" * 70)
    for i in range(5):
        monitor.record_call("xai", success=False, latency_ms=5000)

    print(f"Health Score: {monitor.get_health_score('xai'):.1f}")
    print(f"Consecutive Failures: {monitor.get_consecutive_failures('xai')}")
    print(f"Error Rate: {monitor.get_error_rate('xai'):.1%}")
    print(f"Is Healthy: {monitor.is_healthy('xai')}")

    # Test 5: Mixed Provider
    print("\n" + "-" * 70)
    print("TEST 5: Mixed Provider (moderate errors, moderate latency)")
    print("-" * 70)
    for i in range(15):
        success = i % 4 != 0  # 75% success rate
        latency = 2500 + (i * 100)
        monitor.record_call("deepseek", success=success, latency_ms=latency)

    print(f"Health Score: {monitor.get_health_score('deepseek'):.1f}")
    print(f"Error Rate: {monitor.get_error_rate('deepseek'):.1%}")
    print(f"Avg Latency: {monitor.get_average_latency('deepseek'):.1f}ms")
    print(f"Is Healthy: {monitor.is_healthy('deepseek')}")

    # Test 6: Health Reports
    print("\n" + "-" * 70)
    print("TEST 6: Comprehensive Health Reports")
    print("-" * 70)

    for provider in ["anthropic", "openai", "gemini", "xai", "deepseek"]:
        report = monitor.get_health_report(provider)
        print(f"\n{provider.upper()}:")
        print(f"  Health Score: {report.health_score:.1f}")
        print(f"  Total Calls: {report.total_calls}")
        print(f"  Error Rate: {report.error_rate:.1%}")
        print(f"  Avg Latency: {report.avg_latency_ms:.0f}ms")
        print(f"  Recommendation: {report.recommendation}")

    # Test 7: Provider Ranking
    print("\n" + "-" * 70)
    print("TEST 7: Provider Ranking (Healthiest First)")
    print("-" * 70)

    healthiest = monitor.get_healthiest_providers(limit=5)
    print("\nHealthiest Providers:")
    for rank, (provider, score) in enumerate(healthiest, 1):
        status = "✅" if score >= 80 else "⚠️" if score >= 50 else "❌"
        print(f"  {rank}. {status} {provider:15s}: {score:5.1f}")

    # Test 8: Convenience Functions
    print("\n" + "-" * 70)
    print("TEST 8: Convenience Functions")
    print("-" * 70)

    # Add a new provider using convenience function
    for i in range(10):
        record_provider_call("ollama", True, 80 + i * 5)

    print(f"Ollama Health (via convenience): {monitor.get_health_score('ollama'):.1f}")
    print(f"Is Ollama Healthy: {is_provider_healthy('ollama')}")

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Providers Tracked: {len(monitor.get_all_providers())}")
    print(f"Providers: {', '.join(monitor.get_all_providers())}")

    # Get overall statistics
    all_reports = monitor.get_all_health_reports()
    avg_health = sum(r.health_score for r in all_reports) / len(all_reports)
    healthy_count = sum(1 for r in all_reports if r.is_healthy)

    print(f"\nAverage Health Score: {avg_health:.1f}")
    print(f"Healthy Providers: {healthy_count}/{len(all_reports)}")

    print("\n" + "=" * 70)
    print("✅ DEMONSTRATION COMPLETE!")
    print("=" * 70)


if __name__ == "__main__":
    main()
