"""Performance impact tests for extensions."""

import time
import pytest


def test_extension_overhead():
    """Test that extensions add <10ms overhead."""

    # This requires integration with full agent loop
    # For now, test extension execution time

    from python.extensions.message_loop_prompts_before._67_cortex_router import (
        Extension67CortexRouter,
    )
    from unittest.mock import Mock
    import asyncio

    ext = Extension67CortexRouter()

    agent = Mock()
    agent.number = 0
    agent.get_data = Mock(return_value=0)
    agent.set_data = Mock()

    times = []
    for _ in range(100):
        start = time.perf_counter()

        asyncio.run(ext.execute(agent=agent))

        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

    avg = sum(times) / len(times)
    p99 = sorted(times)[98]

    print(f"Extension _67_ overhead: avg={avg:.2f}ms, p99={p99:.2f}ms")

    # Target: <5ms per extension, <10ms total
    assert p99 < 5.0, f"Extension overhead {p99:.2f}ms exceeds 5ms"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
