"""
Circuit Breaker - Resilience pattern for fault tolerance.

Prevents cascading failures by tracking error rates and temporarily
disabling failing components. Supports closed/open/half_open states
with configurable thresholds and recovery timeouts.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("FusionCircuitBreaker")


class CBState(Enum):
    CLOSED = "closed"        # Normal operation
    OPEN = "open"            # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreaker:
    """
    Circuit breaker with configurable failure threshold and recovery.

    Usage:
        cb = CircuitBreaker("my_service")
        if cb.can_execute():
            try:
                result = await do_work()
                cb.record_success()
            except Exception:
                cb.record_failure()
        else:
            # Use fallback
    """
    name: str
    failure_threshold: int = 5
    recovery_timeout_s: float = 30.0
    half_open_max_calls: int = 2
    success_threshold: int = 3  # Successes needed in half_open to close

    # Internal state
    state: CBState = field(default=CBState.CLOSED, repr=False)
    failure_count: int = field(default=0, repr=False)
    success_count: int = field(default=0, repr=False)
    last_failure_time: float = field(default=0.0, repr=False)
    half_open_calls: int = field(default=0, repr=False)
    total_calls: int = field(default=0, repr=False)
    total_failures: int = field(default=0, repr=False)
    total_rejections: int = field(default=0, repr=False)

    def can_execute(self) -> bool:
        """Check if a call is allowed through the breaker."""
        self.total_calls += 1

        if self.state == CBState.CLOSED:
            return True

        if self.state == CBState.OPEN:
            elapsed = time.monotonic() - self.last_failure_time
            if elapsed >= self.recovery_timeout_s:
                self._transition(CBState.HALF_OPEN)
                return True
            self.total_rejections += 1
            return False

        if self.state == CBState.HALF_OPEN:
            if self.half_open_calls < self.half_open_max_calls:
                self.half_open_calls += 1
                return True
            self.total_rejections += 1
            return False

        return False

    def record_success(self):
        """Record a successful call."""
        if self.state == CBState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._transition(CBState.CLOSED)
        elif self.state == CBState.CLOSED:
            # Decay failure count on success
            if self.failure_count > 0:
                self.failure_count -= 1

    def record_failure(self):
        """Record a failed call."""
        self.total_failures += 1
        self.last_failure_time = time.monotonic()

        if self.state == CBState.HALF_OPEN:
            self._transition(CBState.OPEN)
        elif self.state == CBState.CLOSED:
            self.failure_count += 1
            if self.failure_count >= self.failure_threshold:
                self._transition(CBState.OPEN)

    def _transition(self, new_state: CBState):
        """Transition to a new state."""
        old = self.state
        self.state = new_state
        self.failure_count = 0
        self.success_count = 0
        self.half_open_calls = 0
        logger.info(f"CircuitBreaker '{self.name}': {old.value} -> {new_state.value}")

    def reset(self):
        """Force reset to closed state."""
        self._transition(CBState.CLOSED)
        self.total_calls = 0
        self.total_failures = 0
        self.total_rejections = 0

    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "total_calls": self.total_calls,
            "total_failures": self.total_failures,
            "total_rejections": self.total_rejections,
            "error_rate": self.total_failures / max(self.total_calls, 1),
        }


class CircuitBreakerRegistry:
    """Central registry for all circuit breakers."""

    def __init__(self):
        self._breakers: Dict[str, CircuitBreaker] = {}

    def get(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout_s: float = 30.0,
    ) -> CircuitBreaker:
        """Get or create a circuit breaker by name."""
        if name not in self._breakers:
            self._breakers[name] = CircuitBreaker(
                name=name,
                failure_threshold=failure_threshold,
                recovery_timeout_s=recovery_timeout_s,
            )
        return self._breakers[name]

    def get_all_stats(self) -> list:
        """Get stats for all circuit breakers."""
        return [cb.get_stats() for cb in self._breakers.values()]

    def reset_all(self):
        """Reset all circuit breakers."""
        for cb in self._breakers.values():
            cb.reset()


# Singleton registry
_registry = CircuitBreakerRegistry()


def get_circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    recovery_timeout_s: float = 30.0,
) -> CircuitBreaker:
    """Get or create a circuit breaker from the global registry."""
    return _registry.get(name, failure_threshold, recovery_timeout_s)


def get_cb_registry() -> CircuitBreakerRegistry:
    """Get the global circuit breaker registry."""
    return _registry


async def with_circuit_breaker(
    breaker: CircuitBreaker,
    func: Callable,
    *args,
    fallback: Any = None,
    **kwargs,
) -> Any:
    """
    Execute a function with circuit breaker protection.

    If breaker is open, returns fallback value.
    On success, records success. On failure, records failure and re-raises.
    """
    if not breaker.can_execute():
        logger.warning(f"Circuit breaker '{breaker.name}' is OPEN, using fallback")
        if callable(fallback):
            return await fallback() if asyncio.iscoroutinefunction(fallback) else fallback()
        return fallback

    try:
        result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
        breaker.record_success()
        return result
    except Exception:
        breaker.record_failure()
        raise


async def retry_with_backoff(
    func: Callable,
    *args,
    max_retries: int = 3,
    base_delay_s: float = 0.5,
    backoff_factor: float = 2.0,
    max_delay_s: float = 30.0,
    retryable_exceptions: tuple = (Exception,),
    **kwargs,
) -> Any:
    """
    Retry an async function with exponential backoff.

    Works standalone or combined with circuit breakers.
    """
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            return func(*args, **kwargs)
        except retryable_exceptions as e:
            last_error = e
            if attempt < max_retries:
                delay = min(base_delay_s * (backoff_factor ** attempt), max_delay_s)
                logger.debug(
                    f"Retry {attempt + 1}/{max_retries} after {delay:.1f}s: {e}"
                )
                await asyncio.sleep(delay)
            else:
                raise
    raise last_error
