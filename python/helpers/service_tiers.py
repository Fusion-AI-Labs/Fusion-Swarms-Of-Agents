"""
Service Tier Management — TIER-001 through TIER-004.

Economy/standard/priority tier configuration, auto-tier selection
based on task complexity, budget tracking per provider, and
automatic fallback when budget is exhausted.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionServiceTiers")


# ---------------------------------------------------------------------------
# TIER-001: Tier Configuration
# ---------------------------------------------------------------------------

class Tier(Enum):
    ECONOMY = "economy"       # Local models, cheapest cloud
    STANDARD = "standard"     # Mid-range cloud models
    PRIORITY = "priority"     # Best available models


@dataclass
class TierConfig:
    """Configuration for a service tier."""
    tier: Tier = Tier.STANDARD
    providers: List[str] = field(default_factory=list)
    models: Dict[str, str] = field(default_factory=dict)  # provider -> model
    max_tokens: int = 4096
    temperature: float = 0.7
    cost_multiplier: float = 1.0
    description: str = ""


# Default tier configurations
DEFAULT_TIERS: Dict[Tier, TierConfig] = {
    Tier.ECONOMY: TierConfig(
        tier=Tier.ECONOMY,
        providers=["ollama", "openai", "google"],
        models={
            "ollama": "",  # Any local model
            "openai": "gpt-4.1-nano",
            "google": "gemini-2.5-flash",
        },
        max_tokens=2048,
        cost_multiplier=0.1,
        description="Local-first, cheapest cloud fallback",
    ),
    Tier.STANDARD: TierConfig(
        tier=Tier.STANDARD,
        providers=["openai", "anthropic", "google", "ollama"],
        models={
            "openai": "gpt-4.1-mini",
            "anthropic": "claude-haiku-3-5",
            "google": "gemini-2.5-flash",
        },
        max_tokens=4096,
        cost_multiplier=1.0,
        description="Balanced cost/quality",
    ),
    Tier.PRIORITY: TierConfig(
        tier=Tier.PRIORITY,
        providers=["anthropic", "openai", "google"],
        models={
            "anthropic": "claude-sonnet-4",
            "openai": "gpt-4.1",
            "google": "gemini-2.5-pro",
        },
        max_tokens=8192,
        cost_multiplier=5.0,
        description="Best quality, highest cost",
    ),
}


# ---------------------------------------------------------------------------
# TIER-003: Budget Tracking
# ---------------------------------------------------------------------------

@dataclass
class BudgetEntry:
    """A single cost record."""
    provider: str = ""
    model: str = ""
    tier: str = ""
    tokens: int = 0
    cost_usd: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class BudgetLimits:
    """Budget limits per tier."""
    daily_usd: float = 10.0
    monthly_usd: float = 100.0
    per_request_usd: float = 0.50


class BudgetTracker:
    """Track spending per provider, per tier, with daily/monthly limits."""

    def __init__(self, limits: Optional[Dict[str, BudgetLimits]] = None):
        self._entries: List[BudgetEntry] = []
        self._limits = limits or {
            "economy": BudgetLimits(daily_usd=1.0, monthly_usd=10.0, per_request_usd=0.01),
            "standard": BudgetLimits(daily_usd=10.0, monthly_usd=100.0, per_request_usd=0.10),
            "priority": BudgetLimits(daily_usd=50.0, monthly_usd=500.0, per_request_usd=1.00),
        }

    def record(self, provider: str, model: str, tier: str,
               tokens: int, cost_usd: float):
        self._entries.append(BudgetEntry(
            provider=provider, model=model, tier=tier,
            tokens=tokens, cost_usd=cost_usd,
        ))

    def get_daily_spend(self, tier: Optional[str] = None,
                        provider: Optional[str] = None) -> float:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        total = 0.0
        for e in self._entries:
            if not e.timestamp.startswith(today):
                continue
            if tier and e.tier != tier:
                continue
            if provider and e.provider != provider:
                continue
            total += e.cost_usd
        return round(total, 6)

    def get_monthly_spend(self, tier: Optional[str] = None) -> float:
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        total = 0.0
        for e in self._entries:
            if not e.timestamp.startswith(month):
                continue
            if tier and e.tier != tier:
                continue
            total += e.cost_usd
        return round(total, 6)

    def is_budget_exhausted(self, tier: str) -> bool:
        """Check if the daily or monthly budget for a tier is exhausted."""
        limits = self._limits.get(tier)
        if not limits:
            return False
        daily = self.get_daily_spend(tier)
        monthly = self.get_monthly_spend(tier)
        return daily >= limits.daily_usd or monthly >= limits.monthly_usd

    def get_remaining(self, tier: str) -> Dict[str, float]:
        limits = self._limits.get(tier, BudgetLimits())
        return {
            "daily_remaining": max(0, limits.daily_usd - self.get_daily_spend(tier)),
            "monthly_remaining": max(0, limits.monthly_usd - self.get_monthly_spend(tier)),
        }

    def get_summary(self) -> Dict[str, Any]:
        return {
            tier: {
                "daily_spend": self.get_daily_spend(tier),
                "monthly_spend": self.get_monthly_spend(tier),
                "exhausted": self.is_budget_exhausted(tier),
                **self.get_remaining(tier),
            }
            for tier in ("economy", "standard", "priority")
        }


# ---------------------------------------------------------------------------
# TIER-002: Auto-Tier Selection
# ---------------------------------------------------------------------------

class TierSelector:
    """Automatically select tier based on task complexity and urgency."""

    # Complexity heuristics
    COMPLEXITY_KEYWORDS = {
        "high": ["architect", "design", "complex", "security", "critical",
                 "production", "optimize", "refactor large"],
        "medium": ["implement", "create", "build", "integrate", "debug",
                    "analyze", "explain"],
        "low": ["format", "summarize", "list", "simple", "translate",
                "typo", "rename", "comment"],
    }

    @staticmethod
    def select_tier(prompt: str, explicit_tier: Optional[str] = None,
                    budget_tracker: Optional[BudgetTracker] = None) -> Tier:
        """Select the appropriate tier for a request."""
        if explicit_tier:
            try:
                tier = Tier(explicit_tier)
            except ValueError:
                tier = Tier.STANDARD
        else:
            tier = TierSelector._infer_tier(prompt)

        # TIER-004: Fallback on exhaustion
        if budget_tracker:
            tier = TierSelector._apply_budget_fallback(tier, budget_tracker)

        return tier

    @staticmethod
    def _infer_tier(prompt: str) -> Tier:
        prompt_lower = prompt.lower()

        # Check for high complexity
        for kw in TierSelector.COMPLEXITY_KEYWORDS["high"]:
            if kw in prompt_lower:
                return Tier.PRIORITY

        # Check for low complexity
        for kw in TierSelector.COMPLEXITY_KEYWORDS["low"]:
            if kw in prompt_lower:
                return Tier.ECONOMY

        # Token count heuristic: longer prompts likely need better models
        word_count = len(prompt.split())
        if word_count > 500:
            return Tier.PRIORITY
        elif word_count < 50:
            return Tier.ECONOMY

        return Tier.STANDARD

    @staticmethod
    def _apply_budget_fallback(tier: Tier, budget: BudgetTracker) -> Tier:
        """Fall back to cheaper tier if budget exhausted (TIER-004)."""
        fallback_chain = {
            Tier.PRIORITY: Tier.STANDARD,
            Tier.STANDARD: Tier.ECONOMY,
            Tier.ECONOMY: Tier.ECONOMY,
        }

        current = tier
        while budget.is_budget_exhausted(current.value):
            fallback = fallback_chain.get(current, Tier.ECONOMY)
            if fallback == current:
                break
            logger.warning(f"Budget exhausted for {current.value}, falling back to {fallback.value}")
            current = fallback

        return current


# ---------------------------------------------------------------------------
# Service Tier Manager
# ---------------------------------------------------------------------------

class ServiceTierManager:
    """Unified service tier manager with routing, budget, and fallback."""

    def __init__(self):
        self.tiers = dict(DEFAULT_TIERS)
        self.budget = BudgetTracker()
        self.selector = TierSelector()

    def get_tier_config(self, tier: Tier) -> TierConfig:
        return self.tiers.get(tier, DEFAULT_TIERS[Tier.STANDARD])

    def select_for_request(self, prompt: str,
                           explicit_tier: Optional[str] = None) -> Dict[str, Any]:
        """Select tier, provider, and model for a request."""
        tier = self.selector.select_tier(prompt, explicit_tier, self.budget)
        config = self.get_tier_config(tier)

        # Select first available provider
        provider = config.providers[0] if config.providers else "openai"
        model = config.models.get(provider, "")

        return {
            "tier": tier.value,
            "provider": provider,
            "model": model,
            "max_tokens": config.max_tokens,
            "temperature": config.temperature,
        }

    def record_usage(self, provider: str, model: str, tier: str,
                     tokens: int, cost: float):
        self.budget.record(provider, model, tier, tokens, cost)

    def get_dashboard(self) -> Dict[str, Any]:
        return {
            "tiers": {
                t.value: {
                    "description": c.description,
                    "providers": c.providers,
                    "models": c.models,
                }
                for t, c in self.tiers.items()
            },
            "budget": self.budget.get_summary(),
        }


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_manager: Optional[ServiceTierManager] = None


def get_tier_manager() -> ServiceTierManager:
    global _manager
    if _manager is None:
        _manager = ServiceTierManager()
    return _manager
