"""
Rate Limiter - Token bucket rate limiting per tool/user/context.

Prevents abuse and controls resource consumption across the system.
"""

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

logger = logging.getLogger("FusionRateLimiter")


@dataclass
class TokenBucket:
    """Token bucket for rate limiting."""
    capacity: float
    refill_rate: float  # tokens per second
    tokens: float = 0.0
    last_refill: float = field(default_factory=time.time)

    def __post_init__(self):
        self.tokens = self.capacity

    def consume(self, count: float = 1.0) -> bool:
        """Try to consume tokens. Returns True if allowed."""
        self._refill()
        if self.tokens >= count:
            self.tokens -= count
            return True
        return False

    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

    @property
    def available(self) -> float:
        self._refill()
        return self.tokens

    @property
    def wait_time(self) -> float:
        """Time in seconds until at least 1 token is available."""
        self._refill()
        if self.tokens >= 1.0:
            return 0.0
        return (1.0 - self.tokens) / self.refill_rate


@dataclass
class RateLimitConfig:
    """Rate limit configuration for a scope."""
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    burst_size: int = 10


class RateLimiter:
    """
    Multi-scope token bucket rate limiter.

    Supports per-tool, per-user, per-context, and global rate limits.
    """

    def __init__(self, default_config: Optional[RateLimitConfig] = None):
        self.default_config = default_config or RateLimitConfig()
        self._buckets: Dict[str, TokenBucket] = {}
        self._configs: Dict[str, RateLimitConfig] = {}
        self._blocked_count: Dict[str, int] = {}

    def configure(self, scope: str, config: RateLimitConfig):
        """Set rate limit configuration for a scope."""
        self._configs[scope] = config
        # Recreate bucket with new config
        self._buckets.pop(scope, None)

    def check(self, tool: str = "", user: str = "", context: str = "") -> tuple:
        """
        Check rate limits for a request.

        Returns (allowed: bool, reason: str, wait_seconds: float)
        """
        scopes = self._build_scopes(tool, user, context)

        for scope in scopes:
            bucket = self._get_bucket(scope)
            if not bucket.consume():
                self._blocked_count[scope] = self._blocked_count.get(scope, 0) + 1
                wait = bucket.wait_time
                return False, f"Rate limited on scope '{scope}'", wait

        return True, "OK", 0.0

    def get_status(self, tool: str = "", user: str = "", context: str = "") -> Dict[str, Any]:
        """Get rate limit status for scopes."""
        scopes = self._build_scopes(tool, user, context)
        status = {}
        for scope in scopes:
            bucket = self._get_bucket(scope)
            status[scope] = {
                "available": round(bucket.available, 1),
                "capacity": bucket.capacity,
                "wait_seconds": round(bucket.wait_time, 2),
                "blocked_count": self._blocked_count.get(scope, 0),
            }
        return status

    def reset(self, scope: Optional[str] = None):
        """Reset rate limit counters."""
        if scope:
            self._buckets.pop(scope, None)
            self._blocked_count.pop(scope, None)
        else:
            self._buckets.clear()
            self._blocked_count.clear()

    def _build_scopes(self, tool: str, user: str, context: str) -> list:
        """Build list of applicable scope keys."""
        scopes = ["global"]
        if tool:
            scopes.append(f"tool:{tool}")
        if user:
            scopes.append(f"user:{user}")
        if context:
            scopes.append(f"ctx:{context}")
        if tool and user:
            scopes.append(f"tool:{tool}:user:{user}")
        return scopes

    def _get_bucket(self, scope: str) -> TokenBucket:
        """Get or create a token bucket for a scope."""
        if scope not in self._buckets:
            config = self._configs.get(scope, self.default_config)
            # Use per-minute rate as primary limiter
            self._buckets[scope] = TokenBucket(
                capacity=float(config.burst_size),
                refill_rate=config.requests_per_minute / 60.0,
            )
        return self._buckets[scope]


# Singleton
_limiter: Optional[RateLimiter] = None


def get_rate_limiter() -> RateLimiter:
    """Get or create the singleton rate limiter."""
    global _limiter
    if _limiter is None:
        _limiter = RateLimiter()
    return _limiter
