"""
Cost Tracker module for the Cortex system.

Tracks LLM API costs per agent, rank, model, and pyramid with budget alerts
and lazy persistence. All timestamps are stored in UTC.
"""

import json
import os
import threading
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from typing import Optional, Dict, List, Tuple
from collections import defaultdict

from python.helpers import files

logger = logging.getLogger(__name__)


# ============================================================================
# DATA STRUCTURES (CST-001)
# ============================================================================

@dataclass
class CostEntry:
    """
    Single LLM API call cost record.

    Attributes
    ----------
    timestamp : datetime
        Timestamp of the call.
    model_name : str
        Model identifier.
    agent_number : int
        Agent number.
    agent_rank : int
        Agent rank (0-5).
    pyramid_id : Optional[str]
        Pyramid identifier.
    input_tokens : int
        Number of input tokens.
    output_tokens : int
        Number of output tokens.
    cost_usd : float
        Cost in USD.
    call_duration_ms : float
        Call duration in milliseconds.
    success : bool
        Whether call succeeded.
    """
    timestamp: datetime
    model_name: str
    agent_number: int
    agent_rank: int
    pyramid_id: Optional[str]
    input_tokens: int
    output_tokens: int
    cost_usd: float
    call_duration_ms: float
    success: bool

    def to_dict(self) -> dict:
        """
        Convert to JSON-serializable dict.

        Returns
        -------
        dict
            Dictionary representation of the entry.
        """
        return {
            "timestamp": self.timestamp.isoformat(),
            "model_name": self.model_name,
            "agent_number": self.agent_number,
            "agent_rank": self.agent_rank,
            "pyramid_id": self.pyramid_id,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_usd": self.cost_usd,
            "call_duration_ms": self.call_duration_ms,
            "success": self.success,
        }


@dataclass
class CostSummary:
    """
    Aggregated cost summary for a time period.

    Attributes
    ----------
    total_calls : int
        Total calls in period.
    total_cost : float
        Total cost in USD.
    input_tokens : int
        Total input tokens.
    output_tokens : int
        Total output tokens.
    average_cost_per_call : float
        Average cost per call in USD.
    period_start : datetime
        Start of reporting period.
    period_end : datetime
        End of reporting period.
    by_model : Dict[str, float]
        Cost aggregated by model.
    by_rank : Dict[int, float]
        Cost aggregated by rank.
    by_pyramid : Dict[str, float]
        Cost aggregated by pyramid.
    """
    total_calls: int
    total_cost: float
    input_tokens: int
    output_tokens: int
    average_cost_per_call: float
    period_start: datetime
    period_end: datetime
    by_model: Dict[str, float] = field(default_factory=dict)
    by_rank: Dict[int, float] = field(default_factory=dict)
    by_pyramid: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """
        Convert to JSON-serializable dict.

        Returns
        -------
        dict
            Dictionary representation of the summary.
        """
        return {
            "total_calls": self.total_calls,
            "total_cost": self.total_cost,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "average_cost_per_call": self.average_cost_per_call,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "by_model": self.by_model,
            "by_rank": self.by_rank,
            "by_pyramid": self.by_pyramid,
        }


# ============================================================================
# MODEL PRICING TABLE (CST-002)
# ============================================================================

# Pricing in USD per 1M tokens (input, output)
MODEL_PRICING = {
    # ========================================
    # OLLAMA LOCAL (FREE)
    # ========================================
    "ollama/phi3:mini": {"input": 0.0, "output": 0.0},
    "ollama/phi3:latest": {"input": 0.0, "output": 0.0},
    "ollama/gemma3:latest": {"input": 0.0, "output": 0.0},
    "ollama/gemma3:2b": {"input": 0.0, "output": 0.0},
    "ollama/granite4:latest": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5:latest": {"input": 0.0, "output": 0.0},
    "ollama/llama3.2:latest": {"input": 0.0, "output": 0.0},
    "ollama/mistral:latest": {"input": 0.0, "output": 0.0},
    "ollama/codellama:latest": {"input": 0.0, "output": 0.0},
    "ollama/deepseek-coder:latest": {"input": 0.0, "output": 0.0},
    "ollama/deepseek-r1:latest": {"input": 0.0, "output": 0.0},
    "ollama/deepseek-r1:14b": {"input": 0.0, "output": 0.0},
    "ollama/deepseek-r1:7b": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5-coder:latest": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5-coder:14b": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5-coder:7b": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5:7b": {"input": 0.0, "output": 0.0},
    "ollama/qwen2.5:14b": {"input": 0.0, "output": 0.0},
    "ollama/llama3.1:latest": {"input": 0.0, "output": 0.0},
    "ollama/llama3.1:8b": {"input": 0.0, "output": 0.0},
    "ollama/llama3.1:70b": {"input": 0.0, "output": 0.0},
    "ollama/llama3.3:latest": {"input": 0.0, "output": 0.0},
    "ollama/llama3.3:70b": {"input": 0.0, "output": 0.0},
    "ollama/phi4:latest": {"input": 0.0, "output": 0.0},
    "ollama/gemma3:4b": {"input": 0.0, "output": 0.0},
    "ollama/gemma3:8b": {"input": 0.0, "output": 0.0},
    "ollama/nomic-embed-text:latest": {"input": 0.0, "output": 0.0},
    "ollama/starcoder2:latest": {"input": 0.0, "output": 0.0},
    "ollama/granite4:2b": {"input": 0.0, "output": 0.0},
    "ollama/granite4:8b": {"input": 0.0, "output": 0.0},

    # ========================================
    # OLLAMA CLOUD (PAID)
    # ========================================
    "ollama/kimi-k2.5:cloud": {"input": 0.4, "output": 1.2},
    "ollama/ministral-3:14b-cloud": {"input": 0.3, "output": 0.9},
    "ollama/devstral-small-2:24b-cloud": {"input": 0.5, "output": 1.5},
    "ollama/qwen2.5:72b-cloud": {"input": 0.6, "output": 1.8},
    "ollama/deepseek-v3:cloud": {"input": 0.8, "output": 2.4},

    # ========================================
    # ANTHROPIC (CLAUDE)
    # ========================================
    "anthropic/claude-3-haiku": {"input": 0.25, "output": 1.25},
    "anthropic/claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    "anthropic/claude-3-sonnet": {"input": 3.0, "output": 15.0},
    "anthropic/claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
    "anthropic/claude-3-opus": {"input": 15.0, "output": 75.0},
    "anthropic/claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
    "anthropic/claude-3.5-sonnet": {"input": 3.0, "output": 15.0},
    "anthropic/claude-3.5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "anthropic/claude-opus-4.6": {"input": 15.0, "output": 75.0},
    "anthropic/claude-sonnet-4.5": {"input": 3.0, "output": 15.0},
    "anthropic/claude-sonnet-4": {"input": 3.0, "output": 15.0},
    "anthropic/claude-3.5-haiku": {"input": 0.80, "output": 4.0},
    "anthropic/claude-3.5-haiku-20241022": {"input": 0.80, "output": 4.0},

    # ========================================
    # OPENAI (GPT)
    # ========================================
    "openai/gpt-4": {"input": 30.0, "output": 60.0},
    "openai/gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "openai/gpt-4-turbo-preview": {"input": 10.0, "output": 30.0},
    "openai/gpt-4-0125-preview": {"input": 10.0, "output": 30.0},
    "openai/gpt-4o": {"input": 5.0, "output": 15.0},
    "openai/gpt-4o-mini": {"input": 0.15, "output": 0.6},
    "openai/gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    "openai/gpt-3.5-turbo-16k": {"input": 0.5, "output": 1.5},
    "openai/gpt-4o-2024-11-20": {"input": 2.50, "output": 10.0},
    "openai/o1-preview": {"input": 15.0, "output": 60.0},
    "openai/o1-mini": {"input": 3.0, "output": 12.0},
    "openai/o3-mini": {"input": 1.10, "output": 4.40},

    # ========================================
    # GOOGLE (GEMINI)
    # ========================================
    "gemini/gemini-pro": {"input": 0.5, "output": 1.5},
    "gemini/gemini-pro-vision": {"input": 0.5, "output": 1.5},
    "gemini/gemini-1.5-pro": {"input": 3.5, "output": 10.5},
    "gemini/gemini-1.5-flash": {"input": 0.35, "output": 1.05},
    "gemini/gemini-2.0-flash": {"input": 0.4, "output": 1.2},
    "gemini/gemini-2.5-pro": {"input": 2.5, "output": 10.0},
    "gemini/gemini-3-pro-preview": {"input": 3.0, "output": 12.0},
    "gemini/gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30},
    "gemini/gemini-1.5-flash-8b": {"input": 0.0375, "output": 0.15},

    # ========================================
    # XAI (GROK)
    # ========================================
    "xai/grok-beta": {"input": 5.0, "output": 15.0},
    "xai/grok-2": {"input": 5.0, "output": 15.0},
    "xai/grok-2-mini": {"input": 1.0, "output": 3.0},

    # ========================================
    # DEEPSEEK
    # ========================================
    "deepseek/deepseek-chat": {"input": 0.14, "output": 0.28},
    "deepseek/deepseek-coder": {"input": 0.14, "output": 0.28},
    "deepseek/deepseek-v3": {"input": 0.27, "output": 1.10},

    # ========================================
    # MOONSHOT (KIMI)
    # ========================================
    "moonshot/moonshot-v1-8k": {"input": 1.2, "output": 1.2},
    "moonshot/moonshot-v1-32k": {"input": 2.4, "output": 2.4},
    "moonshot/moonshot-v1-128k": {"input": 5.1, "output": 5.1},

    # ========================================
    # AWS BEDROCK
    # ========================================
    "bedrock/anthropic.claude-3-haiku": {"input": 0.25, "output": 1.25},
    "bedrock/anthropic.claude-3-sonnet": {"input": 3.0, "output": 15.0},
    "bedrock/anthropic.claude-3-opus": {"input": 15.0, "output": 75.0},
    "bedrock/anthropic.claude-3.5-sonnet": {"input": 3.0, "output": 15.0},

    # ========================================
    # GROQ (ULTRA FAST)
    # ========================================
    "groq/llama-3.3-70b-versatile": {"input": 0.59, "output": 0.79},
    "groq/llama-3.1-70b-versatile": {"input": 0.59, "output": 0.79},
    "groq/mixtral-8x7b-32768": {"input": 0.27, "output": 0.27},
    "groq/gemma-7b-it": {"input": 0.07, "output": 0.07},

    # ========================================
    # TOGETHER AI
    # ========================================
    "together_ai/meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo": {"input": 0.88, "output": 0.88},
    "together_ai/mistralai/Mixtral-8x7B-Instruct-v0.1": {"input": 0.6, "output": 0.6},
    "together_ai/Qwen/Qwen2.5-72B-Instruct-Turbo": {"input": 0.8, "output": 0.8},

    # ========================================
    # COHERE
    # ========================================
    "cohere/command": {"input": 1.0, "output": 2.0},
    "cohere/command-r": {"input": 0.5, "output": 1.5},
    "cohere/command-r-plus": {"input": 3.0, "output": 15.0},

    # ========================================
    # MISTRAL AI
    # ========================================
    "mistral/mistral-tiny": {"input": 0.25, "output": 0.25},
    "mistral/mistral-small": {"input": 1.0, "output": 3.0},
    "mistral/mistral-medium": {"input": 2.7, "output": 8.1},
    "mistral/mistral-large": {"input": 4.0, "output": 12.0},
    "mistral/codestral": {"input": 1.0, "output": 3.0},
}


# ============================================================================
# COST TRACKER CLASS (CST-001, CST-003, CST-004, CST-005)
# ============================================================================

class CostTracker:
    """
    Singleton Cost Tracker for CORTEX system.
    Thread-safe tracking of all LLM API costs.
    """

    # Singleton pattern
    _instance = None
    _lock = threading.Lock()

    MODEL_PRICING = MODEL_PRICING

    def __init__(self):
        """
        Initialize cost tracker.

        Notes
        -----
        Use `get_instance()` for the singleton instead of instantiating
        this class directly.
        """
        if CostTracker._instance is not None:
            raise RuntimeError("Use CostTracker.get_instance() instead")

        # Thread safety
        self.lock = threading.Lock()

        # Storage
        self.entries: List[CostEntry] = []
        self._dirty = False
        self._last_save = datetime.now(UTC)

        # Aggregations for fast queries
        self._daily_totals: Dict[str, float] = defaultdict(float)  # date_str -> cost
        self._rank_totals: Dict[int, float] = defaultdict(float)   # rank -> cost
        self._model_totals: Dict[str, float] = defaultdict(float)  # model -> cost
        self._pyramid_totals: Dict[str, float] = defaultdict(float) # pyramid_id -> cost

        # Budget enforcement
        self.pyramid_budgets: Dict[str, float] = {}
        self._budget_alert_state: Dict[str, str] = {}

        # Persistence
        self.persistence_file = "data/cortex_costs.json"
        self.save_interval_seconds = 300  # 5 minutes

        self._load()

        logger.info("CostTracker initialized")

    @classmethod
    def get_instance(cls):
        """
        Get singleton instance (thread-safe).

        Returns
        -------
        CostTracker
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

        Notes
        -----
        This should only be used in tests.
        """
        with cls._lock:
            cls._instance = None

    # ========================================================================
    # COST CALCULATION (CST-003)
    # ========================================================================

    def calculate_cost(
        self,
        model_name: str,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        Calculate cost in USD for a model call.

        Parameters
        ----------
        model_name : str
            Full model name (e.g., "anthropic/claude-3-haiku").
        input_tokens : int
            Number of input tokens.
        output_tokens : int
            Number of output tokens.

        Returns
        -------
        float
            Cost in USD.
        """
        pricing = self.MODEL_PRICING.get(model_name)

        if not pricing:
            logger.warning(f"Unknown model pricing: {model_name}, using conservative default")
            pricing = {"input": 1.0, "output": 3.0}  # Conservative default

        # Calculate cost (pricing is per 1M tokens)
        input_cost = (input_tokens * pricing["input"]) / 1_000_000
        output_cost = (output_tokens * pricing["output"]) / 1_000_000

        total_cost = input_cost + output_cost

        logger.debug(
            f"Cost calculation: {model_name} | "
            f"input={input_tokens} tokens (${input_cost:.6f}) | "
            f"output={output_tokens} tokens (${output_cost:.6f}) | "
            f"total=${total_cost:.6f}"
        )

        return total_cost

    # ========================================================================
    # RECORD CALL (CST-004)
    # ========================================================================

    def record_call(
        self,
        model_name: str,
        agent_number: int,
        agent_rank: int,
        input_tokens: int,
        output_tokens: int,
        call_duration_ms: float,
        success: bool = True,
        pyramid_id: Optional[str] = None,
    ) -> float:
        """
        Record an LLM API call and return its cost.

        Parameters
        ----------
        model_name : str
            Full model name.
        agent_number : int
            Agent number.
        agent_rank : int
            Agent rank (0-5).
        input_tokens : int
            Input token count.
        output_tokens : int
            Output token count.
        call_duration_ms : float
            Call duration in milliseconds.
        success : bool, optional
            Whether the call succeeded.
        pyramid_id : Optional[str], optional
            Pyramid identifier.

        Returns
        -------
        float
            Cost in USD.
        """
        # Calculate cost
        cost = self.calculate_cost(model_name, input_tokens, output_tokens)

        # Create entry
        entry = CostEntry(
            timestamp=datetime.now(UTC),
            model_name=model_name,
            agent_number=agent_number,
            agent_rank=agent_rank,
            pyramid_id=pyramid_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
            call_duration_ms=call_duration_ms,
            success=success,
        )

        # Store entry and update aggregations (thread-safe)
        with self.lock:
            self.entries.append(entry)

            # Update aggregations
            date_key = entry.timestamp.date().isoformat()
            self._daily_totals[date_key] += cost
            self._rank_totals[agent_rank] += cost
            self._model_totals[model_name] += cost

            if pyramid_id:
                self._pyramid_totals[pyramid_id] += cost

            self._dirty = True

        logger.debug(
            f"Recorded call: agent={agent_number} rank={agent_rank} "
            f"model={model_name} cost=${cost:.6f}"
        )

        # Check if we should save
        self._maybe_save()

        # Check budget alerts
        if pyramid_id:
            self._check_budget_alert(pyramid_id)

        return cost

    # ========================================================================
    # AGGREGATION METHODS (CST-005)
    # ========================================================================

    def get_summary(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        pyramid_id: Optional[str] = None,
        agent_rank: Optional[int] = None,
    ) -> CostSummary:
        """
        Get cost summary for a time period with optional filters.

        Parameters
        ----------
        period_start : Optional[datetime]
            Start of period (default: 24h ago).
        period_end : Optional[datetime]
            End of period (default: now).
        pyramid_id : Optional[str]
            Filter by pyramid.
        agent_rank : Optional[int]
            Filter by agent rank.

        Returns
        -------
        CostSummary
            Aggregated summary for the period.
        """
        if period_end is None:
            period_end = datetime.now(UTC)
        if period_start is None:
            period_start = period_end - timedelta(days=1)

        # Filter entries
        with self.lock:
            filtered = [
                entry for entry in self.entries
                if period_start <= entry.timestamp <= period_end
                and (pyramid_id is None or entry.pyramid_id == pyramid_id)
                and (agent_rank is None or entry.agent_rank == agent_rank)
            ]

        # Aggregate
        total_calls = len(filtered)
        total_cost = sum(e.cost_usd for e in filtered)
        input_tokens = sum(e.input_tokens for e in filtered)
        output_tokens = sum(e.output_tokens for e in filtered)
        avg_cost = total_cost / total_calls if total_calls > 0 else 0.0

        # By model
        by_model = defaultdict(float)
        for entry in filtered:
            by_model[entry.model_name] += entry.cost_usd

        # By rank
        by_rank = defaultdict(float)
        for entry in filtered:
            by_rank[entry.agent_rank] += entry.cost_usd

        # By pyramid
        by_pyramid = defaultdict(float)
        for entry in filtered:
            if entry.pyramid_id:
                by_pyramid[entry.pyramid_id] += entry.cost_usd

        return CostSummary(
            total_calls=total_calls,
            total_cost=total_cost,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            average_cost_per_call=avg_cost,
            period_start=period_start,
            period_end=period_end,
            by_model=dict(by_model),
            by_rank=dict(by_rank),
            by_pyramid=dict(by_pyramid),
        )

    def get_pyramid_cost(self, pyramid_id: str, days: int = 1) -> float:
        """
        Get total cost for a pyramid over the last N days.

        Parameters
        ----------
        pyramid_id : str
            Pyramid identifier.
        days : int, optional
            Number of days to look back.

        Returns
        -------
        float
            Total cost in USD.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        with self.lock:
            cost = sum(
                e.cost_usd for e in self.entries
                if e.pyramid_id == pyramid_id
                and start <= e.timestamp <= end
            )

        return cost

    def get_rank_cost(self, rank: int, days: int = 1) -> float:
        """
        Get total cost for an agent rank over the last N days.

        Parameters
        ----------
        rank : int
            Agent rank (0-5).
        days : int, optional
            Number of days to look back.

        Returns
        -------
        float
            Total cost in USD.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        with self.lock:
            cost = sum(
                e.cost_usd for e in self.entries
                if e.agent_rank == rank
                and start <= e.timestamp <= end
            )

        return cost

    # ========================================================================
    # BUDGET ENFORCEMENT (CST-006)
    # ========================================================================

    def set_pyramid_budget(self, pyramid_id: str, daily_budget_usd: float):
        """
        Set daily budget for pyramid.

        Parameters
        ----------
        pyramid_id : str
            Pyramid identifier.
        daily_budget_usd : float
            Daily budget in USD.
        """
        with self.lock:
            self.pyramid_budgets[pyramid_id] = daily_budget_usd
            self._budget_alert_state[pyramid_id] = "ok"
            self._dirty = True
        logger.info("Set budget for pyramid %s: $%.4f/day", pyramid_id, daily_budget_usd)
        self._maybe_save()

    def _check_budget_alert(self, pyramid_id: str):
        """
        Check if pyramid exceeded budget and alert.

        Parameters
        ----------
        pyramid_id : str
            Pyramid identifier.
        """
        budget = self.pyramid_budgets.get(pyramid_id)
        if not budget:
            return  # No budget set

        current_spend = self.get_pyramid_cost(pyramid_id, days=1)
        percent_used = (current_spend / budget) * 100

        state = self._budget_alert_state.get(pyramid_id, "ok")
        if percent_used >= 100:
            if state != "critical":
                logger.critical(
                    "🚨 BUDGET EXCEEDED: Pyramid %s spent $%.2f (budget: $%.2f)",
                    pyramid_id,
                    current_spend,
                    budget,
                )
                self._budget_alert_state[pyramid_id] = "critical"
        elif percent_used >= 90:
            if state not in ("warning", "critical"):
                logger.warning(
                    "⚠️ BUDGET ALERT: Pyramid %s at %.1f%% of daily budget ($%.2f/$%.2f)",
                    pyramid_id,
                    percent_used,
                    current_spend,
                    budget,
                )
                self._budget_alert_state[pyramid_id] = "warning"
        else:
            if state != "ok":
                self._budget_alert_state[pyramid_id] = "ok"

    def get_model_cost(self, model_name: str, days: int = 1) -> float:
        """
        Get total cost for a specific model over the last N days.

        Parameters
        ----------
        model_name : str
            Model name.
        days : int, optional
            Number of days to look back.

        Returns
        -------
        float
            Total cost in USD.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        with self.lock:
            cost = sum(
                e.cost_usd for e in self.entries
                if e.model_name == model_name
                and start <= e.timestamp <= end
            )

        return cost

    def get_average_cost(self, model_name: str, days: int = 7) -> float:
        """
        Get average cost per call for a model.

        Used by the Cortex Router (Chapter 2, Section 3.5) to estimate
        cost when selecting models.

        Parameters
        ----------
        model_name : str
            Model name to look up.
        days : int, optional
            Number of days to look back for historical data.

        Returns
        -------
        float
            Average cost per call in USD. If no historical data,
            returns an estimate based on the pricing table assuming
            1000 input and 500 output tokens.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        with self.lock:
            model_entries = [
                e for e in self.entries
                if e.model_name == model_name
                and start <= e.timestamp <= end
            ]

        if not model_entries:
            # Return estimate from pricing table
            # Assume average 1000 input, 500 output tokens
            return self.calculate_cost(model_name, 1000, 500)

        avg_cost = sum(e.cost_usd for e in model_entries) / len(model_entries)
        return avg_cost

    def get_daily_costs(self, days: int = 7) -> Dict[str, float]:
        """
        Get daily cost breakdown for the last N days.

        Parameters
        ----------
        days : int, optional
            Number of days to look back.

        Returns
        -------
        Dict[str, float]
            Mapping of date strings to costs.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        daily = defaultdict(float)

        with self.lock:
            for entry in self.entries:
                if start <= entry.timestamp <= end:
                    date_key = entry.timestamp.date().isoformat()
                    daily[date_key] += entry.cost_usd

        return dict(daily)

    def get_top_models(self, limit: int = 10, days: int = 1) -> List[Tuple[str, float]]:
        """
        Get top N most expensive models.

        Parameters
        ----------
        limit : int, optional
            Number of models to return.
        days : int, optional
            Number of days to look back.

        Returns
        -------
        List[Tuple[str, float]]
            (model_name, cost) tuples sorted by cost descending.
        """
        end = datetime.now(UTC)
        start = end - timedelta(days=days)

        model_costs = defaultdict(float)

        with self.lock:
            for entry in self.entries:
                if start <= entry.timestamp <= end:
                    model_costs[entry.model_name] += entry.cost_usd

        # Sort by cost descending
        sorted_models = sorted(
            model_costs.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return sorted_models[:limit]

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================

    def get_entry_count(self) -> int:
        """
        Get total number of recorded entries.

        Returns
        -------
        int
            Total count of entries.
        """
        with self.lock:
            return len(self.entries)

    def get_total_cost(self, days: Optional[int] = None) -> float:
        """
        Get total cost across all entries.

        Parameters
        ----------
        days : Optional[int]
            If provided, only sum last N days.

        Returns
        -------
        float
            Total cost in USD.
        """
        if days is None:
            with self.lock:
                return sum(e.cost_usd for e in self.entries)
        else:
            end = datetime.now(UTC)
            start = end - timedelta(days=days)
            with self.lock:
                return sum(
                    e.cost_usd for e in self.entries
                    if start <= e.timestamp <= end
                )

    def clear_entries(self, before: Optional[datetime] = None):
        """
        Clear old entries to prevent memory growth.

        Parameters
        ----------
        before : Optional[datetime]
            Clear entries before this time (default: 30 days ago).
        """
        if before is None:
            before = datetime.now(UTC) - timedelta(days=30)

        with self.lock:
            original_count = len(self.entries)
            self.entries = [e for e in self.entries if e.timestamp >= before]
            removed = original_count - len(self.entries)

            # Rebuild aggregations
            self._rebuild_aggregations()

            logger.info(f"Cleared {removed} old cost entries (before {before})")

    def _rebuild_aggregations(self):
        """
        Rebuild aggregation dicts from scratch.

        Notes
        -----
        Caller must hold the lock.
        """
        self._daily_totals.clear()
        self._rank_totals.clear()
        self._model_totals.clear()
        self._pyramid_totals.clear()

        for entry in self.entries:
            date_key = entry.timestamp.date().isoformat()
            self._daily_totals[date_key] += entry.cost_usd
            self._rank_totals[entry.agent_rank] += entry.cost_usd
            self._model_totals[entry.model_name] += entry.cost_usd
            if entry.pyramid_id:
                self._pyramid_totals[entry.pyramid_id] += entry.cost_usd

    # ========================================================================
    # PERSISTENCE (CST-007)
    # ========================================================================

    def _maybe_save(self):
        """
        Save cost data if dirty and interval elapsed.
        """
        if not self._dirty:
            return
        if (datetime.now(UTC) - self._last_save).total_seconds() <= self.save_interval_seconds:
            return
        self._save()

    def force_save(self) -> bool:
        """
        Force-save cost data to disk immediately.

        Use this during clean shutdown or after critical operations
        to ensure no data is lost.

        Returns
        -------
        bool
            True if save succeeded, False otherwise.
        """
        self._dirty = True  # Force dirty flag
        self._save()
        # _save sets _dirty=False on success, stays True on failure
        return not self._dirty

    def _save(self):
        """
        Persist cost data to disk.
        """
        if not self._dirty:
            return

        with self.lock:
            if not self._dirty:
                return
            entries = list(self.entries)[-10000:]
            budgets = dict(self.pyramid_budgets)

        try:
            data = {
                "entries": [
                    {
                        "timestamp": entry.timestamp.isoformat(),
                        "model_name": entry.model_name,
                        "agent_number": entry.agent_number,
                        "agent_rank": entry.agent_rank,
                        "pyramid_id": entry.pyramid_id,
                        "input_tokens": entry.input_tokens,
                        "output_tokens": entry.output_tokens,
                        "cost_usd": entry.cost_usd,
                        "call_duration_ms": entry.call_duration_ms,
                        "success": entry.success,
                    }
                    for entry in entries
                ],
                "pyramid_budgets": budgets,
            }

            path = files.get_abs_path(self.persistence_file)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as handle:
                json.dump(data, handle, indent=2)

            with self.lock:
                self._last_save = datetime.now(UTC)
                self._dirty = False

            logger.debug("Saved %s cost entries", len(entries))

        except Exception as exc:
            logger.error("Failed to save cost data: %s", exc)

    def _load(self):
        """
        Load cost data from disk if available.
        """
        try:
            path = files.get_abs_path(self.persistence_file)
            if not os.path.exists(path):
                return
            with open(path, "r") as handle:
                data = json.load(handle)

            entries: List[CostEntry] = []
            for entry in data.get("entries", []):
                ts = datetime.fromisoformat(entry["timestamp"])
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=UTC)
                else:
                    ts = ts.astimezone(UTC)
                entries.append(
                    CostEntry(
                        timestamp=ts,
                        model_name=entry["model_name"],
                        agent_number=entry["agent_number"],
                        agent_rank=entry["agent_rank"],
                        pyramid_id=entry.get("pyramid_id"),
                        input_tokens=entry["input_tokens"],
                        output_tokens=entry["output_tokens"],
                        cost_usd=entry["cost_usd"],
                        call_duration_ms=entry["call_duration_ms"],
                        success=entry.get("success", True),
                    )
                )

            with self.lock:
                self.entries = entries
                self.pyramid_budgets = data.get("pyramid_budgets", {})
                self._budget_alert_state = {
                    pyramid_id: "ok" for pyramid_id in self.pyramid_budgets
                }
                self._rebuild_aggregations()
                self._dirty = False
                self._last_save = datetime.now(UTC)

            logger.info("Loaded %s cost entries", len(entries))

        except Exception as exc:
            logger.error("Failed to load cost data: %s", exc)


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def get_tracker() -> CostTracker:
    """
    Get the global CostTracker instance.

    Returns
    -------
    CostTracker
        Singleton instance.
    """
    return CostTracker.get_instance()


def record_llm_call(
    model_name: str,
    agent_number: int,
    agent_rank: int,
    input_tokens: int,
    output_tokens: int,
    call_duration_ms: float,
    success: bool = True,
    pyramid_id: Optional[str] = None,
) -> float:
    """
    Convenience function to record an LLM call.

    Parameters
    ----------
    model_name : str
        Full model name.
    agent_number : int
        Agent number.
    agent_rank : int
        Agent rank (0-5).
    input_tokens : int
        Input token count.
    output_tokens : int
        Output token count.
    call_duration_ms : float
        Call duration in milliseconds.
    success : bool, optional
        Whether the call succeeded.
    pyramid_id : Optional[str], optional
        Pyramid identifier.

    Returns
    -------
    float
        Cost in USD.
    """
    tracker = get_tracker()
    return tracker.record_call(
        model_name=model_name,
        agent_number=agent_number,
        agent_rank=agent_rank,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        call_duration_ms=call_duration_ms,
        success=success,
        pyramid_id=pyramid_id,
    )


# ============================================================================
# MODULE INITIALIZATION
# ============================================================================

logger.info("Cost Tracker module loaded")
