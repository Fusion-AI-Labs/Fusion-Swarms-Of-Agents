"""
Provider Health Monitor for Cortex.

Tracks latency, error rates, and health scores for LLM providers and exposes
health reports for routing decisions.
"""

import time
import threading
import logging
from typing import Dict, List, Optional, Tuple
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import statistics

logger = logging.getLogger(__name__)


# ============================================================================
# DATA STRUCTURES (PHM-001)
# ============================================================================

@dataclass
class ProviderStats:
    """
    Statistics for a provider.

    Attributes
    ----------
    total_calls : int
        Total calls recorded.
    successful_calls : int
        Successful calls recorded.
    failed_calls : int
        Failed calls recorded.
    latencies : deque
        Rolling latency samples (ms).
    recent_outcomes : deque
        Rolling success/failure outcomes (last 100 calls).
    health_score : float
        Health score (0-100).
    last_call_time : Optional[datetime]
        Timestamp of last call.
    last_error_time : Optional[datetime]
        Timestamp of last error.
    consecutive_failures : int
        Consecutive failure count.
    """
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    latencies: deque = field(default_factory=lambda: deque(maxlen=100))
    recent_outcomes: deque = field(default_factory=lambda: deque(maxlen=100))
    health_score: float = 100.0
    last_call_time: Optional[datetime] = None
    last_error_time: Optional[datetime] = None
    consecutive_failures: int = 0

    def to_dict(self) -> dict:
        """
        Convert to JSON-serializable dict.

        Returns
        -------
        dict
            Dictionary representation of the stats.
        """
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "latency_samples": len(self.latencies),
            "outcome_samples": len(self.recent_outcomes),
            "health_score": self.health_score,
            "last_call_time": self.last_call_time.isoformat() if self.last_call_time else None,
            "last_error_time": self.last_error_time.isoformat() if self.last_error_time else None,
            "consecutive_failures": self.consecutive_failures,
        }


@dataclass
class ProviderHealth:
    """
    Complete health report for a provider.

    Attributes
    ----------
    provider : str
        Provider name.
    health_score : float
        Health score (0-100).
    is_healthy : bool
        Whether provider is healthy per threshold.
    total_calls : int
        Total calls recorded.
    error_rate : float
        Error rate in [0, 1].
    avg_latency_ms : float
        Average latency in milliseconds.
    p99_latency_ms : float
        P99 latency in milliseconds.
    consecutive_failures : int
        Consecutive failure count.
    last_call_time : Optional[datetime]
        Timestamp of last call.
    recommendation : str
        Human-readable recommendation.
    """
    provider: str
    health_score: float
    is_healthy: bool
    total_calls: int
    error_rate: float
    avg_latency_ms: float
    p99_latency_ms: float
    consecutive_failures: int
    last_call_time: Optional[datetime]
    recommendation: str

    def to_dict(self) -> dict:
        """
        Convert to JSON-serializable dict.

        Returns
        -------
        dict
            Dictionary representation of the report.
        """
        return {
            "provider": self.provider,
            "health_score": self.health_score,
            "is_healthy": self.is_healthy,
            "total_calls": self.total_calls,
            "error_rate": self.error_rate,
            "avg_latency_ms": self.avg_latency_ms,
            "p99_latency_ms": self.p99_latency_ms,
            "consecutive_failures": self.consecutive_failures,
            "last_call_time": self.last_call_time.isoformat() if self.last_call_time else None,
            "recommendation": self.recommendation,
        }


# ============================================================================
# PROVIDER HEALTH MONITOR (PHM-001 through PHM-006)
# ============================================================================

class ProviderHealthMonitor:
    """
    Monitor health of LLM providers.
    Thread-safe singleton for tracking provider reliability.
    """

    # Singleton pattern
    _instance = None
    _lock = threading.Lock()

    # Health thresholds
    HEALTHY_THRESHOLD = 50.0  # Minimum health score to be considered healthy
    SLOW_THRESHOLD_MS = 10000  # Latency threshold for "slow" provider
    HIGH_ERROR_THRESHOLD = 0.10  # 10% error rate threshold
    CRITICAL_FAILURES = 5  # Consecutive failures before critical status

    def __init__(self):
        """
        Initialize provider health monitor.

        Notes
        -----
        Use `get_instance()` for the singleton instead of instantiating
        this class directly.
        """
        if ProviderHealthMonitor._instance is not None:
            raise RuntimeError("Use ProviderHealthMonitor.get_instance() instead")

        # Thread safety
        self.lock = threading.Lock()

        # Storage
        self.providers: Dict[str, ProviderStats] = {}

        logger.info("ProviderHealthMonitor initialized")

    @classmethod
    def get_instance(cls):
        """
        Get singleton instance (thread-safe).

        Returns
        -------
        ProviderHealthMonitor
            Global singleton instance.
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls):
        """
        Reset singleton (for testing only).
        """
        with cls._lock:
            cls._instance = None

    # ========================================================================
    # RECORD CALL (PHM-001)
    # ========================================================================

    def record_call(
        self,
        provider: str,
        success: bool,
        latency_ms: float,
        error_type: Optional[str] = None
    ):
        """
        Record provider call outcome.

        Parameters
        ----------
        provider : str
            Provider name (e.g., "anthropic", "openai").
        success : bool
            Whether call succeeded.
        latency_ms : float
            Call latency in milliseconds.
        error_type : Optional[str]
            Optional error type if failed.
        """
        with self.lock:
            # Initialize provider if new
            if provider not in self.providers:
                self.providers[provider] = ProviderStats()

            stats = self.providers[provider]

            # Update call counts
            stats.total_calls += 1
            stats.last_call_time = datetime.now()

            if success:
                stats.successful_calls += 1
                stats.consecutive_failures = 0
                stats.recent_outcomes.append(True)
            else:
                stats.failed_calls += 1
                stats.consecutive_failures += 1
                stats.last_error_time = datetime.now()
                stats.recent_outcomes.append(False)

            # Update latency tracking
            stats.latencies.append(latency_ms)

            # Recalculate health score
            stats.health_score = self._calculate_health_score(stats)

            logger.debug(
                f"Recorded call: {provider} | "
                f"success={success} | "
                f"latency={latency_ms:.0f}ms | "
                f"health={stats.health_score:.1f}"
            )

    # ========================================================================
    # LATENCY TRACKING (PHM-002)
    # ========================================================================

    def get_average_latency(self, provider: str) -> float:
        """
        Get rolling average latency for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            Average latency in milliseconds (0 if no data).
        """
        with self.lock:
            stats = self.providers.get(provider)
            if not stats or not stats.latencies:
                return 0.0

            return sum(stats.latencies) / len(stats.latencies)

    def get_p99_latency(self, provider: str) -> float:
        """
        Get p99 latency for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            P99 latency in milliseconds (0 if no data).
        """
        with self.lock:
            stats = self.providers.get(provider)
            if not stats or not stats.latencies:
                return 0.0

            if len(stats.latencies) < 2:
                return list(stats.latencies)[0] if stats.latencies else 0.0

            sorted_latencies = sorted(stats.latencies)
            p99_index = int(len(sorted_latencies) * 0.99)
            return sorted_latencies[p99_index]

    def get_p50_latency(self, provider: str) -> float:
        """
        Get median (p50) latency for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            Median latency in milliseconds.
        """
        with self.lock:
            stats = self.providers.get(provider)
            if not stats or not stats.latencies:
                return 0.0

            if len(stats.latencies) < 2:
                return list(stats.latencies)[0] if stats.latencies else 0.0

            return statistics.median(stats.latencies)

    def is_slow(self, provider: str, threshold_ms: float = None) -> bool:
        """
        Check if provider is slow (p99 > threshold).

        Parameters
        ----------
        provider : str
            Provider name.
        threshold_ms : Optional[float]
            Latency threshold (default: SLOW_THRESHOLD_MS).

        Returns
        -------
        bool
            True if provider is slow.
        """
        if threshold_ms is None:
            threshold_ms = self.SLOW_THRESHOLD_MS

        p99 = self.get_p99_latency(provider)
        return p99 > threshold_ms

    # ========================================================================
    # ERROR RATE TRACKING (PHM-003)
    # ========================================================================

    def get_error_rate(self, provider: str) -> float:
        """
        Get error rate (0-1) for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            Error rate as fraction (0.0 = no errors, 1.0 = all errors).
        """
        with self.lock:
            stats = self.providers.get(provider)
            if not stats:
                return 0.0
            if not stats.recent_outcomes:
                return 0.0
            failures = sum(1 for outcome in stats.recent_outcomes if outcome is False)
            return failures / len(stats.recent_outcomes)

    def get_success_rate(self, provider: str) -> float:
        """
        Get success rate (0-1) for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            Success rate as fraction (1.0 = all success).
        """
        return 1.0 - self.get_error_rate(provider)

    def is_failing(self, provider: str, threshold: float = None) -> bool:
        """
        Check if provider error rate > threshold.

        Parameters
        ----------
        provider : str
            Provider name.
        threshold : Optional[float]
            Error rate threshold (default: HIGH_ERROR_THRESHOLD).

        Returns
        -------
        bool
            True if error rate exceeds threshold.
        """
        if threshold is None:
            threshold = self.HIGH_ERROR_THRESHOLD

        error_rate = self.get_error_rate(provider)
        return error_rate > threshold

    def get_consecutive_failures(self, provider: str) -> int:
        """
        Get consecutive failure count for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        int
            Number of consecutive failures.
        """
        with self.lock:
            stats = self.providers.get(provider)
            return stats.consecutive_failures if stats else 0

    # ========================================================================
    # HEALTH SCORE CALCULATION (PHM-004)
    # ========================================================================

    def _calculate_health_score(self, stats: ProviderStats) -> float:
        """
        Calculate health score (0-100).

        Formula:
        - health = (1 - error_rate) * latency_factor * 100
        - latency_factor: 1.0 if <1s, 0.5 if <5s, 0.2 if <10s, 0.0 if >10s

        Parameters
        ----------
        stats : ProviderStats
            Provider statistics.

        Returns
        -------
        float
            Health score (0-100).
        """
        if stats.total_calls == 0:
            return 100.0  # No data = assume healthy

        # 1. Error component (rolling last 100 outcomes)
        if stats.recent_outcomes:
            failures = sum(1 for outcome in stats.recent_outcomes if outcome is False)
            error_rate = failures / len(stats.recent_outcomes)
        else:
            error_rate = 0.0
        error_factor = 1.0 - error_rate

        # 2. Latency component
        if stats.latencies:
            avg_latency = sum(stats.latencies) / len(stats.latencies)

            if avg_latency < 1000:  # <1s - excellent
                latency_factor = 1.0
            elif avg_latency < 5000:  # <5s - acceptable
                latency_factor = 0.5
            elif avg_latency < 10000:  # <10s - slow
                latency_factor = 0.2
            else:  # >10s - very slow
                latency_factor = 0.0
        else:
            latency_factor = 1.0

        # Calculate final health score
        health = error_factor * latency_factor * 100

        # Clamp to 0-100
        return max(0.0, min(100.0, health))

    # ========================================================================
    # HEALTH CHECK (PHM-005)
    # ========================================================================

    def is_healthy(self, provider: str, threshold: float = None) -> bool:
        """
        Check if provider is healthy.

        Parameters
        ----------
        provider : str
            Provider name.
        threshold : Optional[float]
            Minimum health score (default: HEALTHY_THRESHOLD).

        Returns
        -------
        bool
            True if health score >= threshold.
        """
        if threshold is None:
            threshold = self.HEALTHY_THRESHOLD

        with self.lock:
            stats = self.providers.get(provider)
            if not stats:
                return True  # Unknown = assume healthy

            return stats.health_score >= threshold

    def get_health_score(self, provider: str) -> float:
        """
        Get current health score for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        float
            Health score (0-100, or 100 if unknown).
        """
        with self.lock:
            stats = self.providers.get(provider)
            return stats.health_score if stats else 100.0

    def get_health_report(self, provider: str) -> ProviderHealth:
        """
        Get comprehensive health report for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        ProviderHealth
            Complete health report for the provider.
        """
        with self.lock:
            stats = self.providers.get(provider)

            if not stats:
                return ProviderHealth(
                    provider=provider,
                    health_score=100.0,
                    is_healthy=True,
                    total_calls=0,
                    error_rate=0.0,
                    avg_latency_ms=0.0,
                    p99_latency_ms=0.0,
                    consecutive_failures=0,
                    last_call_time=None,
                    recommendation="No data available",
                )

            health_score = stats.health_score
            is_healthy = health_score >= self.HEALTHY_THRESHOLD

            # Compute metrics locally to avoid lock re-entry.
            if stats.recent_outcomes:
                failures = sum(1 for outcome in stats.recent_outcomes if outcome is False)
                error_rate = failures / len(stats.recent_outcomes)
            else:
                error_rate = 0.0

            if stats.latencies:
                avg_latency = sum(stats.latencies) / len(stats.latencies)
                if len(stats.latencies) < 2:
                    p99_latency = list(stats.latencies)[0]
                else:
                    sorted_latencies = sorted(stats.latencies)
                    p99_index = int(len(sorted_latencies) * 0.99)
                    p99_latency = sorted_latencies[p99_index]
            else:
                avg_latency = 0.0
                p99_latency = 0.0

            # Generate recommendation
            recommendation = self._generate_recommendation(
                health_score=health_score,
                error_rate=error_rate,
                avg_latency=avg_latency,
                consecutive_failures=stats.consecutive_failures
            )

            return ProviderHealth(
                provider=provider,
                health_score=health_score,
                is_healthy=is_healthy,
                total_calls=stats.total_calls,
                error_rate=error_rate,
                avg_latency_ms=avg_latency,
                p99_latency_ms=p99_latency,
                consecutive_failures=stats.consecutive_failures,
                last_call_time=stats.last_call_time,
                recommendation=recommendation,
            )

    def _generate_recommendation(
        self,
        health_score: float,
        error_rate: float,
        avg_latency: float,
        consecutive_failures: int
    ) -> str:
        """
        Generate recommendation based on health metrics.

        Parameters
        ----------
        health_score : float
            Health score (0-100).
        error_rate : float
            Error rate (0-1).
        avg_latency : float
            Average latency in milliseconds.
        consecutive_failures : int
            Consecutive failure count.

        Returns
        -------
        str
            Human-readable recommendation.
        """
        if health_score >= 80:
            return "Healthy - safe to use"
        elif health_score >= 50:
            if error_rate > 0.05:
                return "Warning - high error rate, consider fallback"
            elif avg_latency > 5000:
                return "Warning - high latency, consider faster provider"
            else:
                return "Acceptable - monitor closely"
        else:
            if consecutive_failures >= self.CRITICAL_FAILURES:
                return "CRITICAL - consecutive failures, avoid immediately"
            elif error_rate > 0.20:
                return "CRITICAL - very high error rate, use fallback"
            elif avg_latency > 10000:
                return "CRITICAL - extremely slow, use fallback"
            else:
                return "UNHEALTHY - avoid if possible"

    # ========================================================================
    # PROVIDER COMPARISON & RANKING
    # ========================================================================

    def get_healthiest_providers(self, limit: int = 5) -> List[Tuple[str, float]]:
        """
        Get list of healthiest providers.

        Parameters
        ----------
        limit : int, optional
            Maximum number of providers to return.

        Returns
        -------
        List[Tuple[str, float]]
            (provider, health_score) tuples sorted by health descending.
        """
        with self.lock:
            provider_scores = [
                (provider, stats.health_score)
                for provider, stats in self.providers.items()
            ]

        # Sort by health score descending
        provider_scores.sort(key=lambda x: x[1], reverse=True)

        return provider_scores[:limit]

    def get_all_health_reports(self) -> List[ProviderHealth]:
        """
        Get health reports for all providers.

        Returns
        -------
        List[ProviderHealth]
            Health reports for all providers.
        """
        with self.lock:
            providers = list(self.providers.keys())

        return [self.get_health_report(provider) for provider in providers]

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================

    def get_provider_stats(self, provider: str) -> Optional[ProviderStats]:
        """
        Get raw stats for provider.

        Parameters
        ----------
        provider : str
            Provider name.

        Returns
        -------
        Optional[ProviderStats]
            Raw stats or None if unknown.
        """
        with self.lock:
            return self.providers.get(provider)

    def get_all_providers(self) -> List[str]:
        """
        Get list of all tracked providers.

        Returns
        -------
        List[str]
            Provider names.
        """
        with self.lock:
            return list(self.providers.keys())

    def reset_provider(self, provider: str):
        """
        Reset statistics for a provider.

        Parameters
        ----------
        provider : str
            Provider name.
        """
        with self.lock:
            if provider in self.providers:
                del self.providers[provider]
                logger.info(f"Reset provider stats: {provider}")

    def reset_all(self):
        """
        Reset all provider statistics.
        """
        with self.lock:
            self.providers.clear()
            logger.info("Reset all provider stats")

    # ========================================================================
    # CLI MONITOR INTEGRATION (PHM-006)
    # ========================================================================

    def sync_with_cli_monitor(self):
        """
        Optional integration with CLI Monitor.
        Shares metrics with the existing CLI monitoring system.
        """
        try:
            from python.cli_monitor.daemon import CLIMonitor

            # Check if CLI Monitor has compatible API
            if hasattr(CLIMonitor, 'record_provider_health'):
                cli_monitor = CLIMonitor.get_instance()

                # Sync health scores
                with self.lock:
                    for provider, stats in self.providers.items():
                        cli_monitor.record_provider_health(
                            provider=provider,
                            health_score=stats.health_score,
                            error_rate=stats.failed_calls / stats.total_calls if stats.total_calls > 0 else 0.0,
                            avg_latency=self.get_average_latency(provider)
                        )

                logger.debug("Synced provider health with CLI Monitor")
            else:
                logger.debug("CLI Monitor API not compatible, skipping sync")

        except ImportError:
            logger.debug("CLI Monitor not available, skipping integration")
        except Exception as e:
            logger.warning(f"Failed to sync with CLI Monitor: {e}")


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def get_monitor() -> ProviderHealthMonitor:
    """
    Get the global ProviderHealthMonitor instance.

    Returns
    -------
    ProviderHealthMonitor
        Singleton instance.
    """
    return ProviderHealthMonitor.get_instance()


def record_provider_call(
    provider: str,
    success: bool,
    latency_ms: float,
    error_type: Optional[str] = None
):
    """
    Convenience function to record a provider call.

    Parameters
    ----------
    provider : str
        Provider name.
    success : bool
        Whether call succeeded.
    latency_ms : float
        Call latency in milliseconds.
    error_type : Optional[str]
        Optional error type if failed.
    """
    monitor = get_monitor()
    monitor.record_call(provider, success, latency_ms, error_type)


def is_provider_healthy(provider: str, threshold: float = 50.0) -> bool:
    """
    Convenience function to check if provider is healthy.

    Parameters
    ----------
    provider : str
        Provider name.
    threshold : float, optional
        Minimum health score.

    Returns
    -------
    bool
        True if provider is healthy.
    """
    monitor = get_monitor()
    return monitor.is_healthy(provider, threshold)


# ============================================================================
# MODULE INITIALIZATION
# ============================================================================

logger.info("Provider Health Monitor module loaded")
