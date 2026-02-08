"""Performance benchmarks for Router and extension hooks."""
import time
import statistics
import sys
import os
import asyncio
from unittest.mock import Mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from python.helpers.cortex.router import CortexRouter, RoutingContext
from python.extensions.message_loop_prompts_before._67_cortex_router import (
    Extension67CortexRouter,
)
from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import (
    Extension69CortexCostBudget,
)

def benchmark_routing_latency():
    """Measure routing latency for 1000 calls."""
    router = CortexRouter()
    latencies = []
    
    for i in range(1000):
        context = RoutingContext(agent_rank=i % 6)
        
        start = time.perf_counter()
        selection = router.route(context)
        end = time.perf_counter()
        
        latencies.append((end - start) * 1000)  # ms
    
    p50 = statistics.median(latencies)
    p99 = statistics.quantiles(latencies, n=100)[98]
    mean = statistics.mean(latencies)
    
    print("Router Latency Benchmarks:")
    print(f"  Mean: {mean:.2f}ms")
    print(f"  p50:  {p50:.2f}ms")
    print(f"  p99:  {p99:.2f}ms")
    
    assert p99 < 50.0, f"p99 {p99:.2f}ms exceeds 50ms"
    print("✅ Performance targets met")


def benchmark_extension_overhead():
    """Measure extension overhead for router + budget hooks."""
    agent = Mock()
    agent.number = 0

    def _get_data(key, default=None):
        if key == "god_agent_rank":
            return 0
        if key == "pyramid_id":
            return "bench_pyramid"
        if key == "cortex_previous_failures":
            return []
        return default

    agent.get_data = Mock(side_effect=_get_data)
    agent.set_data = Mock()

    router_ext = Extension67CortexRouter()
    budget_ext = Extension69CortexCostBudget()

    # For budget hook, set pyramid and budget so it runs quickly
    budget_ext.cost_tracker.set_pyramid_budget("bench_pyramid", 1.0)

    latencies = []
    for _ in range(200):
        start = time.perf_counter()
        asyncio.run(router_ext.execute(agent=agent))
        asyncio.run(budget_ext.execute(agent=agent))
        latencies.append((time.perf_counter() - start) * 1000)

    p50 = statistics.median(latencies)
    p99 = statistics.quantiles(latencies, n=100)[98]
    mean = statistics.mean(latencies)

    print("Extension Overhead Benchmarks:")
    print(f"  Mean: {mean:.2f}ms")
    print(f"  p50:  {p50:.2f}ms")
    print(f"  p99:  {p99:.2f}ms")
    assert p99 < 10.0, f"Extension overhead p99 {p99:.2f}ms exceeds 10ms"


if __name__ == "__main__":
    benchmark_routing_latency()
    benchmark_extension_overhead()
