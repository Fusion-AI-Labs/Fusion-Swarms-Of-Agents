"""
Model Router - Routes tasks to appropriate models based on complexity.

Determines whether to use cloud or local models based on task
characteristics, priority, and available resources.

Optimized with:
- Circuit breaker per model (skip failing models)
- Adaptive speed/quality scoring from actual latency tracking
- Route decision caching
- Health check integration
- Fallback chains per complexity level
"""

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from python.helpers.circuit_breaker import get_circuit_breaker, CircuitBreaker

logger = logging.getLogger("FusionModelRouter")


class ModelTier(Enum):
    """Model capability tiers."""
    LOCAL_SMALL = "local_small"
    LOCAL_MEDIUM = "local_medium"
    LOCAL_LARGE = "local_large"
    CLOUD_FAST = "cloud_fast"
    CLOUD_STANDARD = "cloud_standard"
    CLOUD_STRONG = "cloud_strong"


class TaskComplexity(Enum):
    """Task complexity levels."""
    TRIVIAL = "trivial"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ModelCandidate:
    """A model available for routing."""
    name: str
    tier: ModelTier
    provider: str
    cost_per_1k: float = 0.0
    speed_score: float = 1.0
    quality_score: float = 1.0
    available: bool = True
    max_context: int = 128000
    tags: List[str] = field(default_factory=list)


@dataclass
class ModelMetrics:
    """Live performance metrics for a model."""
    total_requests: int = 0
    total_latency_ms: float = 0.0
    total_errors: int = 0
    _recent_latencies: List[float] = field(default_factory=list)

    @property
    def avg_latency_ms(self) -> float:
        if not self.total_requests:
            return 0.0
        return self.total_latency_ms / self.total_requests

    @property
    def error_rate(self) -> float:
        if not self.total_requests:
            return 0.0
        return self.total_errors / self.total_requests

    @property
    def p95_latency_ms(self) -> float:
        if not self._recent_latencies:
            return 0.0
        sorted_lat = sorted(self._recent_latencies)
        idx = int(len(sorted_lat) * 0.95)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]

    def record(self, latency_ms: float, error: bool = False):
        """Record a request result."""
        self.total_requests += 1
        self.total_latency_ms += latency_ms
        if error:
            self.total_errors += 1
        self._recent_latencies.append(latency_ms)
        # Keep only last 100 for percentile calculations
        if len(self._recent_latencies) > 100:
            self._recent_latencies = self._recent_latencies[-100:]


class ModelRouter:
    """
    Routes tasks to the most appropriate model based on
    complexity, cost, available models, and live metrics.
    """

    def __init__(self):
        self._models: List[ModelCandidate] = []
        self._complexity_rules: Dict[TaskComplexity, List[ModelTier]] = {
            TaskComplexity.TRIVIAL: [
                ModelTier.LOCAL_SMALL, ModelTier.LOCAL_MEDIUM, ModelTier.CLOUD_FAST,
            ],
            TaskComplexity.LOW: [
                ModelTier.LOCAL_MEDIUM, ModelTier.CLOUD_FAST, ModelTier.LOCAL_LARGE,
            ],
            TaskComplexity.MEDIUM: [
                ModelTier.CLOUD_FAST, ModelTier.CLOUD_STANDARD, ModelTier.LOCAL_LARGE,
            ],
            TaskComplexity.HIGH: [
                ModelTier.CLOUD_STANDARD, ModelTier.CLOUD_STRONG,
            ],
            TaskComplexity.CRITICAL: [
                ModelTier.CLOUD_STRONG, ModelTier.CLOUD_STANDARD,
            ],
        }
        self._model_breakers: Dict[str, CircuitBreaker] = {}
        self._model_metrics: Dict[str, ModelMetrics] = {}
        self._route_cache: Dict[str, tuple] = {}  # sig -> (model_name, timestamp)
        self._cache_ttl_s = 60.0
        self._register_defaults()
        # Run discovery in background threads to avoid blocking the event loop
        import threading
        threading.Thread(target=self._discover_local_models, daemon=True).start()
        threading.Thread(target=self._discover_moonshot_models, daemon=True).start()

    def _discover_moonshot_models(self):
        """Discover models from Moonshot AI API."""
        try:
            from python.helpers import models
            api_key = models.get_api_key("moonshot")
            if not api_key or api_key == "None" or api_key == "************":
                # Check environment directly if models return placeholder
                import os
                api_key = os.getenv("MOONSHOT_API_KEY")
                
            if not api_key:
                return

            import requests
            headers = {"Authorization": f"Bearer {api_key}"}
            # Use standard OpenAI-compatible endpoints (short timeout to avoid blocking startup)
            resp = requests.get("https://api.moonshot.ai/v1/models", headers=headers, timeout=1.5)
            if resp.status_code == 200:
                data = resp.json()
                for model in data.get("data", []):
                    name = model["id"]
                    # Heuristics for classification
                    tier = ModelTier.CLOUD_STANDARD
                    if "k2" in name or "8k" in name:
                        tier = ModelTier.CLOUD_STRONG
                    elif "preview" in name:
                        tier = ModelTier.CLOUD_FAST
                    
                    if not any(m.name == name for m in self._models):
                        self.register_model(ModelCandidate(
                            name=name,
                            tier=tier,
                            provider="moonshot",
                            cost_per_1k=0.0, # Unknown
                            speed_score=0.8,
                            quality_score=0.9,
                            available=True,
                            tags=["moonshot", "cloud", "kimi"]
                        ))
        except Exception as e:
            logger.debug(f"Could not discover Moonshot models: {e}")

    def _discover_local_models(self):
        """Discover local Ollama models."""
        try:
            import requests
            # Attempt to connect to default Ollama port
            resp = requests.get("http://localhost:11434/api/tags", timeout=1.0)
            if resp.status_code == 200:
                data = resp.json()
                for model in data.get("models", []):
                    name = model["name"]
                    lower = name.lower()
                    
                    # Heuristics for classification
                    tier = ModelTier.LOCAL_MEDIUM
                    tags = ["local"]
                    
                    if "70b" in lower or "deepseek-r1" in lower:
                        tier = ModelTier.LOCAL_LARGE
                        tags.append("reasoning")
                    elif "coder" in lower or "code" in lower:
                        tags.append("code")
                    elif "1b" in lower or "3b" in lower or "phi" in lower:
                        tier = ModelTier.LOCAL_SMALL
                    
                    # avoid duplicates
                    if not any(m.name == name for m in self._models):
                        self.register_model(ModelCandidate(
                            name=name,
                            tier=tier,
                            provider="ollama",
                            cost_per_1k=0.0,
                            speed_score=0.9, # Local is usually fast(er) latency-wise
                            quality_score=0.8 if tier == ModelTier.LOCAL_LARGE else 0.6,
                            available=True,
                            tags=tags
                        ))
        except Exception as e:
            logger.debug(f"Could not discover local models: {e}")

    def _register_defaults(self):
        """Register known default models."""
        self._models = [
            ModelCandidate("claude-opus-4-5", ModelTier.CLOUD_STRONG, "claude",
                          cost_per_1k=75.0, speed_score=0.5, quality_score=1.0, tags=["code", "reasoning"]),
            ModelCandidate("claude-sonnet-4", ModelTier.CLOUD_STANDARD, "claude",
                          cost_per_1k=15.0, speed_score=0.8, quality_score=0.85, tags=["code", "reasoning"]),
            ModelCandidate("claude-haiku-3.5", ModelTier.CLOUD_FAST, "claude",
                          cost_per_1k=1.0, speed_score=1.0, quality_score=0.65, tags=["code", "docs"]),
        ]

    def _get_breaker(self, model_name: str) -> CircuitBreaker:
        if model_name not in self._model_breakers:
            self._model_breakers[model_name] = get_circuit_breaker(
                f"model:{model_name}",
                failure_threshold=3,
                recovery_timeout_s=60.0,
            )
        return self._model_breakers[model_name]

    def _get_metrics(self, model_name: str) -> ModelMetrics:
        if model_name not in self._model_metrics:
            self._model_metrics[model_name] = ModelMetrics()
        return self._model_metrics[model_name]

    def register_model(self, model: ModelCandidate):
        """Register a new model candidate."""
        self._models.append(model)
        self._route_cache.clear()

    def record_call(self, model_name: str, latency_ms: float, error: bool = False):
        """Record the result of a model call for adaptive scoring."""
        metrics = self._get_metrics(model_name)
        metrics.record(latency_ms, error)

        breaker = self._get_breaker(model_name)
        if error:
            breaker.record_failure()
        else:
            breaker.record_success()

        # Update speed_score based on actual latency
        for m in self._models:
            if m.name == model_name and metrics.total_requests >= 3:
                # Normalize: 100ms = 1.0, 1000ms = 0.5, 5000ms = 0.1
                avg = metrics.avg_latency_ms
                m.speed_score = max(0.1, min(1.0, 1.0 - (avg - 100) / 2000))

    def route(
        self,
        task_description: str = "",
        complexity: Optional[TaskComplexity] = None,
        prefer_local: bool = False,
        prefer_fast: bool = False,
        required_tags: List[str] = None,
    ) -> Optional[ModelCandidate]:
        """
        Route a task to the best available model.

        Uses circuit breakers to skip failing models and
        adaptive scoring from live latency metrics.
        """
        if complexity is None:
            complexity = self._estimate_complexity(task_description)

        # Check route cache
        cache_key = f"{complexity.value}:{prefer_local}:{prefer_fast}:{','.join(required_tags or [])}"
        cached = self._route_cache.get(cache_key)
        if cached:
            model_name, ts = cached
            if time.monotonic() - ts < self._cache_ttl_s:
                # Verify cached model is still available
                for m in self._models:
                    if m.name == model_name and m.available:
                        breaker = self._get_breaker(m.name)
                        if breaker.can_execute():
                            return m

        # Get allowed tiers for this complexity
        allowed_tiers = self._complexity_rules.get(complexity, [ModelTier.CLOUD_STANDARD])

        # Filter candidates: available + correct tier + circuit breaker healthy
        candidates = []
        for m in self._models:
            if not m.available or m.tier not in allowed_tiers:
                continue
            breaker = self._get_breaker(m.name)
            if not breaker.can_execute():
                logger.debug(f"Model '{m.name}' circuit open, skipping")
                continue
            candidates.append(m)

        # Apply tag filter
        if required_tags:
            tagged = [m for m in candidates if any(t in m.tags for t in required_tags)]
            if tagged:
                candidates = tagged

        if not candidates:
            # Emergency fallback: any available model with healthy circuit
            candidates = [
                m for m in self._models
                if m.available and self._get_breaker(m.name).can_execute()
            ]

        if not candidates:
            logger.error("No available models for routing")
            return None

        # Score candidates with live metrics
        def score(m: ModelCandidate) -> float:
            s = m.quality_score * 10
            if prefer_fast:
                s += m.speed_score * 5
            if prefer_local:
                if m.provider == "ollama":
                    s += 3

            # Penalize cost
            s -= m.cost_per_1k * 0.01

            # Bonus for models with good live metrics
            metrics = self._get_metrics(m.name)
            if metrics.total_requests >= 3:
                # Lower error rate = higher score
                s -= metrics.error_rate * 5
                # Faster avg latency = higher score
                if metrics.avg_latency_ms > 0:
                    s += max(0, (1000 - metrics.avg_latency_ms) / 500)

            return s

        candidates.sort(key=score, reverse=True)
        selected = candidates[0]

        # Cache the decision
        self._route_cache[cache_key] = (selected.name, time.monotonic())

        logger.debug(f"Routed task (complexity={complexity.value}) -> {selected.name} ({selected.provider})")
        return selected

    def _estimate_complexity(self, description: str) -> TaskComplexity:
        """Estimate task complexity from description."""
        desc_lower = description.lower()

        critical_keywords = ["security", "production", "deploy to prod", "critical", "vulnerability"]
        high_keywords = ["architecture", "design", "complex", "multi-step", "refactor entire"]
        medium_keywords = ["implement", "feature", "add", "create", "modify", "update"]
        low_keywords = ["docs", "comment", "format", "rename", "typo", "simple"]
        trivial_keywords = ["list", "show", "print", "hello", "version"]

        for kw in critical_keywords:
            if kw in desc_lower:
                return TaskComplexity.CRITICAL
        for kw in high_keywords:
            if kw in desc_lower:
                return TaskComplexity.HIGH
        for kw in medium_keywords:
            if kw in desc_lower:
                return TaskComplexity.MEDIUM
        for kw in low_keywords:
            if kw in desc_lower:
                return TaskComplexity.LOW
        for kw in trivial_keywords:
            if kw in desc_lower:
                return TaskComplexity.TRIVIAL

        return TaskComplexity.MEDIUM

    def list_models(self, available_only: bool = True) -> List[Dict]:
        """List registered models with health and metrics."""
        models = self._models
        if available_only:
            models = [m for m in models if m.available]
        result = []
        for m in models:
            breaker = self._get_breaker(m.name)
            metrics = self._get_metrics(m.name)
            result.append({
                "name": m.name,
                "tier": m.tier.value,
                "provider": m.provider,
                "quality": m.quality_score,
                "speed": m.speed_score,
                "tags": m.tags,
                "health": breaker.state.value,
                "avg_latency_ms": round(metrics.avg_latency_ms, 1),
                "error_rate": round(metrics.error_rate, 3),
                "total_requests": metrics.total_requests,
            })
        return result


    def get_cache_stats(self) -> dict:
        """Return route cache statistics."""
        now = time.monotonic()
        active = sum(
            1 for _, ts in self._route_cache.values()
            if now - ts < self._cache_ttl_s
        )
        return {
            "size": len(self._route_cache),
            "active": active,
            "ttl_seconds": self._cache_ttl_s,
        }


# Singleton
_router: Optional[ModelRouter] = None


def get_model_router() -> ModelRouter:
    global _router
    if _router is None:
        _router = ModelRouter()
    return _router
