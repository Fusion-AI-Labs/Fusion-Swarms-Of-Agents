"""
Provider Health Check & Capability Discovery — PROV-007, PROV-010.

Monitors provider availability, latency, error rates.
Discovers supported models, features, and limits per provider.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from python.providers.base import BaseProvider, Modality, ProviderCapabilities, ProviderStatus

logger = logging.getLogger("FusionProviders.Health")


@dataclass
class ProviderHealthRecord:
    """Health status record for a provider."""
    name: str
    status: ProviderStatus = ProviderStatus.UNKNOWN
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0
    last_check: float = 0.0
    models_available: int = 0
    capabilities: Dict[str, bool] = field(default_factory=dict)


class HealthMonitor:
    """
    Monitors health of all registered providers.

    Periodically checks availability, tracks latency/errors,
    and maintains a capability map for routing decisions.
    """

    def __init__(self, check_interval_seconds: int = 300):
        self._providers: Dict[str, BaseProvider] = {}
        self._records: Dict[str, ProviderHealthRecord] = {}
        self._check_interval = check_interval_seconds
        self._running = False

    def register(self, provider: BaseProvider):
        """Register a provider for health monitoring."""
        self._providers[provider.name] = provider
        self._records[provider.name] = ProviderHealthRecord(name=provider.name)

    def unregister(self, name: str):
        """Remove a provider from monitoring."""
        self._providers.pop(name, None)
        self._records.pop(name, None)

    async def check_all(self) -> Dict[str, ProviderHealthRecord]:
        """Check health of all registered providers concurrently."""
        tasks = []
        for name, provider in self._providers.items():
            tasks.append(self._check_one(name, provider))
        await asyncio.gather(*tasks, return_exceptions=True)
        return dict(self._records)

    async def check_one(self, name: str) -> Optional[ProviderHealthRecord]:
        """Check a single provider's health."""
        provider = self._providers.get(name)
        if not provider:
            return None
        await self._check_one(name, provider)
        return self._records.get(name)

    async def _check_one(self, name: str, provider: BaseProvider):
        """Internal health check for one provider."""
        try:
            status = await provider.health_check()
            stats = provider.get_status()
            record = self._records.get(name, ProviderHealthRecord(name=name))
            record.status = status
            record.avg_latency_ms = stats.get("avg_latency_ms", 0)
            total = stats.get("request_count", 0)
            errors = stats.get("error_count", 0)
            record.error_rate = errors / total if total > 0 else 0.0
            record.last_check = time.time()

            # Capability discovery
            caps = provider.get_capabilities()
            record.capabilities = {
                "text": caps.text_generation,
                "streaming": caps.streaming,
                "tools": caps.tool_calling,
                "vision": caps.vision,
                "audio_in": caps.audio_input,
                "audio_out": caps.audio_output,
                "image_gen": caps.image_generation,
                "embeddings": caps.embeddings,
                "json_mode": caps.json_mode,
                "structured": caps.structured_output,
                "fine_tuning": caps.fine_tuning,
                "batch": caps.batch_api,
            }

            models = provider.list_models()
            if asyncio.iscoroutine(models):
                models = await models
            record.models_available = len(models) if isinstance(models, list) else 0

            self._records[name] = record
            logger.debug(f"Health check {name}: {status.value}, latency={record.avg_latency_ms:.0f}ms")
        except Exception as e:
            record = self._records.get(name, ProviderHealthRecord(name=name))
            record.status = ProviderStatus.UNAVAILABLE
            record.last_check = time.time()
            self._records[name] = record
            logger.warning(f"Health check failed for {name}: {e}")

    def get_healthy_providers(self) -> List[str]:
        """Return names of healthy providers."""
        return [
            name for name, rec in self._records.items()
            if rec.status in (ProviderStatus.HEALTHY, ProviderStatus.DEGRADED)
        ]

    def get_providers_with_capability(self, capability: str) -> List[str]:
        """Return providers that support a specific capability."""
        return [
            name for name, rec in self._records.items()
            if rec.capabilities.get(capability, False)
            and rec.status in (ProviderStatus.HEALTHY, ProviderStatus.DEGRADED)
        ]

    def get_fastest_provider(self) -> Optional[str]:
        """Return the healthy provider with lowest latency."""
        healthy = [
            (name, rec) for name, rec in self._records.items()
            if rec.status == ProviderStatus.HEALTHY and rec.avg_latency_ms > 0
        ]
        if not healthy:
            return None
        healthy.sort(key=lambda x: x[1].avg_latency_ms)
        return healthy[0][0]

    def get_dashboard(self) -> Dict[str, Any]:
        """Return a summary dashboard of all provider health."""
        return {
            "providers": {
                name: {
                    "status": rec.status.value,
                    "latency_ms": round(rec.avg_latency_ms, 1),
                    "error_rate": round(rec.error_rate, 3),
                    "models": rec.models_available,
                    "capabilities": rec.capabilities,
                }
                for name, rec in self._records.items()
            },
            "healthy_count": len(self.get_healthy_providers()),
            "total_count": len(self._records),
        }

    async def start_monitoring(self):
        """Start periodic health checking."""
        self._running = True
        while self._running:
            await self.check_all()
            await asyncio.sleep(self._check_interval)

    def stop_monitoring(self):
        """Stop periodic health checking."""
        self._running = False


# Singleton
_health_monitor: Optional[HealthMonitor] = None


def get_health_monitor() -> HealthMonitor:
    global _health_monitor
    if _health_monitor is None:
        _health_monitor = HealthMonitor()
    return _health_monitor
