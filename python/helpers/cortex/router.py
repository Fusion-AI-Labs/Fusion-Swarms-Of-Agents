"""
Cortex Router - Central model selection engine.

This module provides rank-aware model routing with confidence scoring and
fallback handling. It is part of Phase 1 (Core Cortex Hardening).
"""

# pylint: disable=import-error,logging-fstring-interpolation,too-many-instance-attributes
# pylint: disable=too-few-public-methods,unused-argument,broad-exception-caught,invalid-name

from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, UTC
import logging

from .registry import ModelCapabilityRegistry as CapabilityRegistry
from .cost_tracker import CostTracker
try:
    from .provider_health import ProviderHealthMonitor
except Exception:  # pragma: no cover - provider_health added in later phase
    ProviderHealthMonitor = None

logger = logging.getLogger(__name__)


@dataclass
class ModelSelection:
    """
    Result of router selection.

    Attributes
    ----------
    model_name : str
        Selected model name.
    confidence : float
        Confidence score (0-100).
    reasoning : str
        Human-readable explanation of the selection.
    fallback_model : Optional[str]
        Fallback model if confidence is below threshold.
    estimated_cost : float
        Estimated cost in USD for the call.
    tier : str
        Tier assigned for this selection.
    timestamp : datetime
        Timestamp for selection creation (UTC).
    """
    model_name: str
    confidence: float  # 0-100
    reasoning: str
    fallback_model: Optional[str] = None
    estimated_cost: float = 0.0
    tier: str = "unknown"
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class RoutingContext:
    """
    Input context for routing decision.

    Attributes
    ----------
    agent_rank : int
        Agent rank (0-5).
    task_description : Optional[str]
        Optional task description for future use.
    cost_budget : Optional[float]
        Optional override budget in USD.
    pyramid_id : Optional[str]
        Optional pyramid identifier.
    previous_failures : Optional[List[str]]
        Models previously attempted and failed in this context.
    """
    agent_rank: int  # 0-5
    task_description: Optional[str] = None
    cost_budget: Optional[float] = None  # dollars
    pyramid_id: Optional[str] = None
    previous_failures: Optional[List[str]] = None

    def __post_init__(self):
        """
        Normalize defaults after dataclass initialization.

        Ensures ``previous_failures`` is always a list.
        """
        if self.previous_failures is None:
            self.previous_failures = []


class CortexRouter:
    """
    Central model selection engine for Cortex system.

    Responsibilities:
    - Select best model based on agent rank, budget, health
    - Calculate confidence scores for selections
    - Provide fallback models for low-confidence selections
    - Respect cost budgets and provider health

    Parameters
    ----------
    registry : Optional[CapabilityRegistry]
        Capability registry instance. Defaults to the singleton.
    cost_tracker : Optional[CostTracker]
        Cost tracker instance used for cost-aware filtering.
    health_monitor : Optional[ProviderHealthMonitor]
        Provider health monitor for availability checks.
    config : Optional[Dict[str, Any]]
        Optional configuration overrides.

    Examples
    --------
    >>> router = CortexRouter()
    >>> context = RoutingContext(agent_rank=0)
    >>> selection = router.route(context)
    >>> selection.model_name  # doctest: +SKIP
    """

    def __init__(
        self,
        registry: Optional[CapabilityRegistry] = None,
        cost_tracker: Optional[CostTracker] = None,
        health_monitor: Optional[ProviderHealthMonitor] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize Cortex Router.

        Parameters
        ----------
        registry : Optional[CapabilityRegistry]
            Model capability registry. Uses singleton if None.
        cost_tracker : Optional[CostTracker]
            Cost tracking component.
        health_monitor : Optional[ProviderHealthMonitor]
            Provider health monitor.
        config : Optional[Dict[str, Any]]
            Configuration overrides.
        """
        self.registry = registry or CapabilityRegistry()
        self.cost_tracker = cost_tracker
        self.health_monitor = health_monitor

        # Load configuration
        self.config = self._load_config(config)

        # Rank to tier mapping
        self.rank_to_tier = self.config.get("rank_to_tier", {
            0: "translated",
            1: "translated",
            2: "assisted",
            3: "assisted",
            4: "native",
            5: "native",
        })

        # Rank to cost budget mapping (dollars per call)
        self.rank_to_budget = self.config.get("rank_to_budget", {
            0: 0.001,
            1: 0.002,
            2: 0.005,
            3: 0.01,
            4: 0.05,
            5: 0.10,
        })

        # Confidence threshold for fallback
        self.confidence_threshold = self.config.get("confidence_threshold", 60.0)

        # Preferred models per tier (fallback defaults)
        self.tier_defaults = self.config.get("tier_defaults", {
            "translated": "ollama/phi3:mini",
            "assisted": "ollama/kimi-k2.5:cloud",
            "native": "anthropic/claude-3-haiku",
        })

        logger.info("CortexRouter initialized")

    def _load_config(self, config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Load configuration from dict or environment.

        Parameters
        ----------
        config : Optional[Dict[str, Any]]
            Configuration overrides to merge into defaults.

        Returns
        -------
        Dict[str, Any]
            Effective configuration dictionary.
        """
        # Default config
        default_config = {
            "confidence_threshold": 60.0,
            "enable_health_checks": True,
            "enable_cost_checks": True,
        }

        # Merge with provided config
        if config:
            default_config.update(config)

        return default_config

    def route(self, context: RoutingContext) -> ModelSelection:
        """
        Select best model for the given context.

        Parameters
        ----------
        context : RoutingContext
            Routing context with rank, budget, and failure history.

        Returns
        -------
        ModelSelection
            Selection result with confidence, tier, and fallback.
        """
        try:
            logger.debug(f"Routing for rank R{context.agent_rank}, pyramid={context.pyramid_id}")

            # Step 1: Determine target tier
            target_tier = self._get_target_tier(context.agent_rank)
            cost_budget = self._get_cost_budget(context.agent_rank, context.cost_budget)

            logger.debug(f"Target tier: {target_tier}, budget: ${cost_budget}")

            # Step 2: Get candidate models
            candidates = self._get_candidates(
                target_tier=target_tier,
                cost_budget=cost_budget,
                previous_failures=context.previous_failures or []
            )

            if not candidates:
                # Fallback to tier default
                logger.warning(f"No candidates for tier {target_tier}, using default")
                return self._fallback_selection(target_tier, context)

            # Step 3: Score and rank candidates
            scored_candidates = self._score_candidates(candidates, target_tier, context)

            # Step 4: Select best
            best_model, confidence = scored_candidates[0]

            # Step 5: Determine fallback if needed
            fallback = None
            if confidence < self.confidence_threshold:
                fallback = self._select_fallback(best_model, context)

            # Step 6: Estimate cost
            estimated_cost = self._estimate_cost(best_model)

            # Step 7: Build selection
            selection = ModelSelection(
                model_name=best_model,
                confidence=confidence,
                reasoning=self._generate_reasoning(
                    best_model, target_tier, confidence, len(candidates)
                ),
                fallback_model=fallback,
                estimated_cost=estimated_cost,
                tier=target_tier
            )

            logger.info(
                f"Selected {best_model} for R{context.agent_rank} "
                f"(confidence: {confidence:.1f}%, fallback: {fallback})"
            )

            return selection

        except Exception as e:
            logger.error(f"Router error: {e}", exc_info=True)
            # Emergency fallback
            return self._emergency_fallback(context)

    def _get_target_tier(self, rank: int) -> str:
        """
        Get tier appropriate for agent rank.

        Parameters
        ----------
        rank : int
            Agent rank (0-5).

        Returns
        -------
        str
            Target tier for this rank.
        """
        tier = self.rank_to_tier.get(rank, "native")
        logger.debug(f"Rank R{rank} → tier {tier}")
        return tier

    def _get_cost_budget(self, rank: int, custom_budget: Optional[float]) -> float:
        """
        Get cost budget for this call.

        Parameters
        ----------
        rank : int
            Agent rank (0-5).
        custom_budget : Optional[float]
            Optional budget override in USD.

        Returns
        -------
        float
            Budget in USD.
        """
        if custom_budget is not None and custom_budget > 0:
            return custom_budget
        budget = self.rank_to_budget.get(rank, 0.01)
        return budget

    def _get_candidates(
        self,
        target_tier: str,
        cost_budget: float,
        previous_failures: List[str]
    ) -> List[str]:
        """
        Get candidate models for target tier.

        Parameters
        ----------
        target_tier : str
            Target tier for selection.
        cost_budget : float
            Maximum cost budget in USD.
        previous_failures : List[str]
            Models to exclude due to prior failures.

        Returns
        -------
        List[str]
            Candidate model names.

        Notes
        -----
        Filters applied:
        - Must be in target tier
        - Must not be in previous_failures
        - Must be healthy if health checks enabled
        - Must be within cost budget if cost checks enabled
        """
        # Get all models in target tier
        all_models = self.registry.get_models_by_tier(target_tier)

        candidates = []
        for model in all_models:
            # Skip previous failures
            if model in previous_failures:
                logger.debug(f"Skipping {model} (previous failure)")
                continue

            # Check health if monitor available
            if self.health_monitor and self.config.get("enable_health_checks", True):
                if not self.health_monitor.is_healthy(model):
                    logger.debug(f"Skipping {model} (unhealthy)")
                    continue

            # Check cost if tracker available
            if self.cost_tracker and self.config.get("enable_cost_checks", True):
                model_cost = self.cost_tracker.get_average_cost(model)
                if model_cost > cost_budget:
                    logger.debug(f"Skipping {model} (cost ${model_cost:.4f} > ${cost_budget:.4f})")
                    continue

            candidates.append(model)

        logger.debug(f"Found {len(candidates)} candidates for tier {target_tier}")
        return candidates

    def _score_candidates(
        self,
        candidates: List[str],
        target_tier: str,
        context: RoutingContext
    ) -> List[Tuple[str, float]]:
        """
        Score and rank candidates.

        Parameters
        ----------
        candidates : List[str]
            Candidate model names.
        target_tier : str
            Target tier.
        context : RoutingContext
            Routing context.

        Returns
        -------
        List[Tuple[str, float]]
            Sorted list of (model_name, confidence_score) tuples.
        """
        scored = []
        for model in candidates:
            confidence = self._calculate_confidence(model, target_tier, context.agent_rank)
            scored.append((model, confidence))

        # Sort by confidence (descending)
        scored.sort(key=lambda x: x[1], reverse=True)

        logger.debug(f"Top 3 candidates: {scored[:3]}")
        return scored

    def _calculate_confidence(
        self,
        model_name: str,
        target_tier: str,
        rank: int
    ) -> float:
        """
        Calculate confidence score (0-100) for model selection.

        Parameters
        ----------
        model_name : str
            Model name to score.
        target_tier : str
            Tier requested by routing.
        rank : int
            Agent rank (0-5).

        Returns
        -------
        float
            Confidence score in range [0, 100].

        Notes
        -----
        Components:
        - 40% compliance rate
        - 30% cost efficiency
        - 20% recency (attempt volume)
        - 10% tier appropriateness
        """
        profile = self.registry.get_profile(model_name)
        if not profile:
            logger.warning(f"No profile for {model_name}, confidence=0")
            return 0.0

        # Compliance component (40%)
        compliance_score = profile.format_compliance * 100

        # Cost efficiency component (30%)
        # Lower cost per success = higher score
        # Best case: $0.0004 per success = 100%
        # Worst case: $0.10 per success = 0%
        if profile.format_compliance > 0:
            cost_per_success = profile.average_cost / profile.format_compliance
        else:
            cost_per_success = profile.average_cost

        # Normalize to 0-100 (assuming $0.0004 = 100%, $0.10 = 0%)
        cost_efficiency = max(0, 100 * (1 - (cost_per_success - 0.0004) / (0.10 - 0.0004)))
        cost_efficiency = min(100, cost_efficiency)

        # Recency component (20%)
        # More total attempts = more recent data = higher confidence
        # Cap at 100 attempts for max score
        recency = min(100, profile.total_attempts * 10)  # 10 attempts = 100%

        # Rank appropriateness (10%)
        actual_tier = profile.tier
        tier_match_scores = {
            "translated": {"translated": 100, "assisted": 50, "native": 0},
            "assisted": {"translated": 50, "assisted": 100, "native": 50},
            "native": {"translated": 0, "assisted": 50, "native": 100},
        }
        rank_appropriateness = tier_match_scores.get(target_tier, {}).get(actual_tier, 0)

        # Weighted sum
        confidence = (
            0.4 * compliance_score +
            0.3 * cost_efficiency +
            0.2 * recency +
            0.1 * rank_appropriateness
        )

        confidence = min(100.0, max(0.0, confidence))

        logger.debug(
            f"{model_name}: compliance={compliance_score:.1f}, "
            f"cost_eff={cost_efficiency:.1f}, recency={recency:.1f}, "
            f"rank_appr={rank_appropriateness:.1f} → confidence={confidence:.1f}"
        )

        return confidence

    def _select_fallback(
        self,
        original_selection: str,
        context: RoutingContext
    ) -> Optional[str]:
        """
        Select fallback model if primary fails or low confidence.

        Parameters
        ----------
        original_selection : str
            Primary model selection.
        context : RoutingContext
            Routing context.

        Returns
        -------
        Optional[str]
            Fallback model name if available.

        Notes
        -----
        Strategy:
        - translated → assisted
        - assisted → native
        - native → different native model
        - returns ``None`` if no fallback candidates are available
        """
        original_tier = self._get_target_tier(context.agent_rank)
        
        # Tier escalation
        tier_escalation = {
            "translated": "assisted",
            "assisted": "native",
            "native": "native",
        }
        fallback_tier = tier_escalation.get(original_tier, "native")
        
        # Get fallback candidates (exclude original)
        fallback_candidates = self._get_candidates(
            target_tier=fallback_tier,
            cost_budget=self.rank_to_budget.get(context.agent_rank, 0.10) * 2,
            previous_failures=[original_selection]
        )
        
        if not fallback_candidates:
            return None
        
        # Select best fallback
        scored = self._score_candidates(fallback_candidates, fallback_tier, context)
        return scored[0][0]

    def _estimate_cost(self, model_name: str) -> float:
        """
        Estimate cost for this model.

        Parameters
        ----------
        model_name : str
            Model name to estimate cost for.

        Returns
        -------
        float
            Estimated cost in USD.
        """
        if self.cost_tracker:
            return self.cost_tracker.get_average_cost(model_name)

        profile = self.registry.get_profile(model_name)
        if profile:
            return profile.average_cost

        return 0.001  # Default estimate

    def _generate_reasoning(
        self,
        model: str,
        tier: str,
        confidence: float,
        num_candidates: int
    ) -> str:
        """
        Generate human-readable reasoning for selection.

        Parameters
        ----------
        model : str
            Selected model.
        tier : str
            Target tier.
        confidence : float
            Confidence score.
        num_candidates : int
            Number of candidates evaluated.

        Returns
        -------
        str
            Reasoning string for logging or UI.
        """
        return (
            f"Selected {model} from {tier} tier with {confidence:.1f}% confidence. "
            f"Evaluated {num_candidates} candidates."
        )

    def _fallback_selection(
        self,
        target_tier: str,
        context: RoutingContext
    ) -> ModelSelection:
        """
        Fallback when no candidates are available.

        Parameters
        ----------
        target_tier : str
            Target tier for fallback.
        context : RoutingContext
            Routing context.

        Returns
        -------
        ModelSelection
            Fallback selection.
        """
        default_model = self.tier_defaults.get(target_tier, "anthropic/claude-3-haiku")
        logger.warning(f"Using fallback default: {default_model}")

        return ModelSelection(
            model_name=default_model,
            confidence=50.0,  # Low confidence for fallback
            reasoning="Fallback to tier default (no candidates available)",
            fallback_model=None,
            estimated_cost=self._estimate_cost(default_model),
            tier=target_tier
        )

    def _emergency_fallback(self, context: RoutingContext) -> ModelSelection:
        """
        Emergency fallback when router fails completely.

        Parameters
        ----------
        context : RoutingContext
            Routing context.

        Returns
        -------
        ModelSelection
            Emergency selection.
        """
        emergency_model = "anthropic/claude-3-haiku"
        logger.error(f"EMERGENCY FALLBACK: {emergency_model}")

        return ModelSelection(
            model_name=emergency_model,
            confidence=0.0,
            reasoning="Emergency fallback due to router error",
            fallback_model="anthropic/claude-opus-4.6",
            estimated_cost=0.05,
            tier="native"
        )
