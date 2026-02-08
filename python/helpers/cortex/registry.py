"""
Model Capability Registry — singleton that tracks per-model tool-calling capability.

Learns from real outcomes (success / translated / failure) and auto-classifies
models into tiers so the rest of the cortex pipeline knows how much help each
model needs.

Tiers:
  native     — >=85% compliance, zero cortex overhead (Claude, GPT-4, etc.)
  assisted   — 40-85%, inject few-shot examples
  translated — <40%, use utility model to rescue malformed JSON
  hopeless   — <10% after 20+ attempts, still tries but with max assistance
  unknown    — no data yet, treated conservatively

Persists to data/cortex_registry.json (lazy save every 30 seconds).
"""

import json
import logging
import os
import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC
from typing import Deque, Dict, List, Literal, Optional

from python.helpers import files

logger = logging.getLogger("ModelCortex")

PERSIST_PATH = "data/cortex_registry.json"

Tier = Literal["native", "assisted", "translated", "hopeless", "unknown"]
FewShotStyle = Literal["none", "light", "moderate", "heavy"]


@dataclass
class CapabilityProfile:
    """Capability profile for a model in the registry."""
    model: str = ""
    pyramid_id: Optional[str] = None
    total_attempts: int = 0
    successes: int = 0
    translated: int = 0
    failures: int = 0
    average_cost: float = 0.0
    format_compliance: float = 0.5  # 0.0 - 1.0
    tier: Tier = "unknown"
    fewshot_style: FewShotStyle = "light"
    recent_outcomes: Deque[str] = field(default_factory=lambda: deque(maxlen=100))

    @property
    def model_name(self) -> str:
        """Return the model name (alias for `model`)."""
        return self.model

    def update_compliance(self):
        """
        Recalculate compliance ratio from recent outcomes.

        Returns
        -------
        None
            Updates ``format_compliance`` in place.
        """
        if self.recent_outcomes:
            successes = sum(1 for outcome in self.recent_outcomes if outcome == "success")
            self.format_compliance = successes / len(self.recent_outcomes)
            return
        if self.total_attempts:
            self.format_compliance = self.successes / self.total_attempts

    def _classify(self) -> tuple[Tier, FewShotStyle]:
        """
        Determine tier and few-shot style from compliance ratio.

        Returns
        -------
        tuple[Tier, FewShotStyle]
            Tier and few-shot style.
        """
        c = self.format_compliance
        if c >= 0.85:
            return ("native", "none")
        if c >= 0.40:
            return ("assisted", "moderate")
        if c >= 0.10:
            return ("translated", "heavy")
        return ("hopeless", "heavy")

    def record_outcome(self, outcome: str):
        """
        Record a tool-call outcome.

        Parameters
        ----------
        outcome : str
            One of ``success``, ``translated``, or ``failure``.

        Returns
        -------
        None
            Updates counters in place.
        """
        self.total_attempts += 1
        if outcome == "success":
            self.successes += 1
        elif outcome == "translated":
            self.translated += 1
        else:
            self.failures += 1
        self.recent_outcomes.append(outcome)
        self.update_compliance()

    def to_dict(self) -> dict:
        """
        Serialize the profile to a dictionary.

        Returns
        -------
        dict
            Serializable profile data.
        """
        return {
            "model": self.model,
            "pyramid_id": self.pyramid_id,
            "total_attempts": self.total_attempts,
            "successes": self.successes,
            "translated": self.translated,
            "failures": self.failures,
            "average_cost": self.average_cost,
            "format_compliance": self.format_compliance,
            "tier": self.tier,
            "fewshot_style": self.fewshot_style,
            "recent_outcomes": list(self.recent_outcomes),
        }


# --- Heuristic pre-seeding rules ---
# Patterns matched against lowercased model name.

_NATIVE_PATTERNS = [
    "claude", "gpt-4", "gpt-5", "gpt4", "gpt5",
    "o1", "o3", "o4",
    "gemini-2", "gemini-3",
    "deepseek-r1", "deepseek-v3",
    "command-r-plus", "command-a",
]

_ASSISTED_PATTERNS = [
    "kimi", "moonshot", "mistral", "mixtral",
    "llama-3", "llama3", "llama-4", "llama4",
    "qwen", "yi-", "deepseek",
    "codestral", "command-r",
    "gemma-2", "gemma-3", "gemma2", "gemma3",
]

_TRANSLATED_PATTERNS = [
    "phi", "phi3", "phi-3", "phi4", "phi-4",
    "granite", "tinyllama", "stablelm", "smollm",
    "orca-mini", "dolphin", "nous-hermes",
    "vicuna", "wizardlm", "falcon",
]


def _heuristic_tier(model_name: str) -> tuple[Tier, FewShotStyle, float]:
    """Return (tier, fewshot_style, estimated_compliance) for a model name."""
    low = model_name.lower()
    for pat in _NATIVE_PATTERNS:
        if pat in low:
            return ("native", "none", 0.95)
    for pat in _ASSISTED_PATTERNS:
        if pat in low:
            return ("assisted", "moderate", 0.55)
    for pat in _TRANSLATED_PATTERNS:
        if pat in low:
            return ("translated", "heavy", 0.15)
    return ("unknown", "light", 0.50)


class ModelCapabilityRegistry:
    """Singleton registry of model capability profiles."""

    _instance: Optional["ModelCapabilityRegistry"] = None
    _lock = threading.Lock()

    def __new__(cls):
        """
        Create or return the singleton registry instance.

        Returns
        -------
        ModelCapabilityRegistry
            Singleton registry instance.
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst.lock = threading.Lock()
                    inst._profiles: Dict[str, CapabilityProfile] = {}
                    inst._last_save = datetime.now(UTC)
                    inst._dirty = False
                    inst._save_interval = timedelta(seconds=30)
                    with inst.lock:
                        inst._load_locked()
                    cls._instance = inst
        return cls._instance

    def __init__(self):
        """
        Initialize the registry instance.

        Notes
        -----
        Initialization of the singleton happens in ``__new__``. This
        initializer only ensures ``lock`` exists for static analysis.
        """
        if not hasattr(self, "lock"):
            self.lock = threading.Lock()

    # --- public API ---

    def get_profile(self, model_name: str, pyramid_id: Optional[str] = None) -> CapabilityProfile:
        """
        Get or create a capability profile for a model.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        CapabilityProfile
            The capability profile for the model.
        """
        with self.lock:
            return self._get_profile_locked(model_name, pyramid_id)

    def get_profile_for_pyramid(
        self, model_name: str, pyramid_id: Optional[str]
    ) -> Optional[CapabilityProfile]:
        """
        Get an existing profile for a model in a specific pyramid.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        Optional[CapabilityProfile]
            The profile if present, otherwise None.
        """
        key = self._profile_key(model_name, pyramid_id)
        with self.lock:
            return self._profiles.get(key)

    def record_outcome(self, model_name: str, outcome: str, pyramid_id: Optional[str] = None):
        """
        Record a tool-call outcome and schedule persistence.

        Parameters
        ----------
        model_name : str
            Model identifier.
        outcome : str
            One of ``success``, ``translated``, or ``failure``.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.
        """
        with self.lock:
            profile = self._get_profile_locked(model_name, pyramid_id)
            profile.record_outcome(outcome)
            self._dirty = True
            self._check_tier_reclassification_locked(model_name, pyramid_id, profile)
            self._maybe_save_locked()

    def get_tier(self, model_name: str, pyramid_id: Optional[str] = None) -> Tier:
        """
        Get the current tier classification for a model.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        Tier
            The tier name.
        """
        with self.lock:
            return self._get_profile_locked(model_name, pyramid_id).tier

    def is_native(self, model_name: str, pyramid_id: Optional[str] = None) -> bool:
        """
        Check whether a model is native tier.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        bool
            True if native tier, otherwise False.
        """
        return self.get_tier(model_name, pyramid_id) == "native"

    def all_profiles(self, pyramid_id: Optional[str] = None) -> Dict[str, dict]:
        """
        Get all profiles as plain dictionaries.

        Parameters
        ----------
        pyramid_id : Optional[str]
            Pyramid identifier to filter profiles.

        Returns
        -------
        Dict[str, dict]
            Mapping of profile keys to serialized profiles.
        """
        with self.lock:
            items = (
                (k, v) for k, v in self._profiles.items()
                if pyramid_id is None or v.pyramid_id == pyramid_id
            )
            return {k: v.to_dict() for k, v in items}

    def stats(self, pyramid_id: Optional[str] = None) -> dict:
        """
        Compute aggregate registry statistics.

        Parameters
        ----------
        pyramid_id : Optional[str]
            Pyramid identifier to filter profiles.

        Returns
        -------
        dict
            Aggregated metrics for the registry.
        """
        with self.lock:
            profiles = [
                p for p in self._profiles.values()
                if pyramid_id is None or p.pyramid_id == pyramid_id
            ]
            total = len(profiles)
            by_tier: Dict[str, int] = {}
            for profile in profiles:
                by_tier[profile.tier] = by_tier.get(profile.tier, 0) + 1
            total_attempts = sum(p.total_attempts for p in profiles)
            total_successes = sum(p.successes for p in profiles)
            total_translated = sum(p.translated for p in profiles)
            total_failures = sum(p.failures for p in profiles)
            return {
                "total_models": total,
                "by_tier": by_tier,
                "total_attempts": total_attempts,
                "total_successes": total_successes,
                "total_translated": total_translated,
                "total_failures": total_failures,
                "overall_compliance": (total_successes / total_attempts) if total_attempts else 0,
            }

    def get_models_by_tier(self, tier: str, pyramid_id: Optional[str] = None) -> List[str]:
        """
        Get all models in the specified tier.

        Parameters
        ----------
        tier : str
            One of ``native``, ``assisted``, ``translated``, or ``hopeless``.
        pyramid_id : Optional[str]
            Pyramid identifier to filter profiles.

        Returns
        -------
        List[str]
            Model names in the requested tier.
        """
        models: List[str] = []
        with self.lock:
            for profile in self._profiles.values():
                if pyramid_id is not None and profile.pyramid_id != pyramid_id:
                    continue
                if profile.tier == tier:
                    models.append(profile.model)
        logger.debug("Found %s models in tier %s", len(models), tier)
        return models

    def get_confidence_score(
        self,
        model_name: str,
        target_tier: Optional[str] = None,
        pyramid_id: Optional[str] = None,
    ) -> float:
        """
        Calculate confidence score (0-100) for a model.

        Parameters
        ----------
        model_name : str
            Model identifier.
        target_tier : Optional[str]
            Desired tier for the task context.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        float
            Confidence score between 0 and 100.
        """
        key = self._profile_key(model_name, pyramid_id)
        with self.lock:
            profile = self._profiles.get(key)
            if not profile:
                return 0.0

            compliance_score = profile.format_compliance * 100

            if profile.format_compliance > 0:
                cost_per_success = profile.average_cost / profile.format_compliance
            else:
                cost_per_success = profile.average_cost

            cost_efficiency = max(
                0.0,
                100 * (1 - (cost_per_success - 0.0004) / (0.10 - 0.0004)),
            )
            cost_efficiency = min(100.0, cost_efficiency)

            recency = min(100.0, profile.total_attempts * 10)

            if target_tier:
                tier_match = {
                    "translated": {"translated": 100, "assisted": 50, "native": 0},
                    "assisted": {"translated": 50, "assisted": 100, "native": 50},
                    "native": {"translated": 0, "assisted": 50, "native": 100},
                }
                tier_score = tier_match.get(target_tier, {}).get(profile.tier, 0)
            else:
                tier_score = 100

            confidence = (
                0.4 * compliance_score
                + 0.3 * cost_efficiency
                + 0.2 * recency
                + 0.1 * tier_score
            )

            return min(100.0, max(0.0, confidence))

    def check_tier_reclassification(self, model_name: str, pyramid_id: Optional[str] = None):
        """
        Check if model should be reclassified to a different tier.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.
        """
        key = self._profile_key(model_name, pyramid_id)
        with self.lock:
            profile = self._profiles.get(key)
            if not profile:
                return
            self._check_tier_reclassification_locked(model_name, pyramid_id, profile)

    def export_registry(self) -> dict:
        """
        Export all profiles as a dictionary.

        Returns
        -------
        dict
            Exported registry data.
        """
        with self.lock:
            return {
                "version": "1.0",
                "exported_at": datetime.now(UTC).isoformat(),
                "last_save": self._last_save.isoformat(),
                "profiles": {key: profile.to_dict() for key, profile in self._profiles.items()},
            }

    def import_registry(self, data: dict):
        """
        Import profiles from an export dictionary.

        Parameters
        ----------
        data : dict
            Exported registry data.
        """
        if data.get("version") != "1.0":
            logger.warning("Unknown registry version: %s", data.get("version"))
            return

        profiles = data.get("profiles", {})
        with self.lock:
            for model_key, profile_data in profiles.items():
                model_name = (
                    profile_data.get("model")
                    or profile_data.get("model_name")
                    or model_key.split(":", 1)[-1]
                )
                pyramid_id = profile_data.get("pyramid_id")
                if pyramid_id is None and ":" in model_key:
                    pyramid_id, model_name = model_key.split(":", 1)
                key = self._profile_key(model_name, pyramid_id)
                incoming = self._profile_from_dict(model_name, pyramid_id, profile_data)
                existing = self._profiles.get(key)
                if existing and existing.total_attempts > incoming.total_attempts:
                    continue
                self._profiles[key] = incoming

            self._dirty = True

        logger.info("Imported %s profiles", len(profiles))

    def compare_models(self, model1: str, model2: str, pyramid_id: Optional[str] = None) -> dict:
        """
        Compare two models side-by-side.

        Parameters
        ----------
        model1 : str
            First model identifier.
        model2 : str
            Second model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the comparison.

        Returns
        -------
        dict
            Comparison data and winner determination.
        """
        key1 = self._profile_key(model1, pyramid_id)
        key2 = self._profile_key(model2, pyramid_id)
        with self.lock:
            p1 = self._profiles.get(key1)
            p2 = self._profiles.get(key2)
            return {
                "model1": model1,
                "model2": model2,
                "comparison": {
                    "tier": (p1.tier if p1 else "unknown", p2.tier if p2 else "unknown"),
                    "compliance": (
                        p1.format_compliance if p1 else 0,
                        p2.format_compliance if p2 else 0,
                    ),
                    "avg_cost": (p1.average_cost if p1 else 0, p2.average_cost if p2 else 0),
                    "attempts": (p1.total_attempts if p1 else 0, p2.total_attempts if p2 else 0),
                },
                "winner": self._determine_winner(p1, p2),
            }

    def get_recent_outcomes(
        self, model_name: str, limit: int = 100, pyramid_id: Optional[str] = None
    ) -> List[str]:
        """
        Get recent outcomes for a model.

        Parameters
        ----------
        model_name : str
            Model identifier.
        limit : int
            Maximum number of outcomes to return.
        pyramid_id : Optional[str]
            Pyramid identifier to scope the profile.

        Returns
        -------
        List[str]
            Recent outcomes, most recent last.
        """
        key = self._profile_key(model_name, pyramid_id)
        with self.lock:
            profile = self._profiles.get(key)
            if not profile:
                return []
            return list(profile.recent_outcomes)[-limit:]

    # --- internals ---

    def _profile_key(self, model_name: str, pyramid_id: Optional[str]) -> str:
        """
        Build the internal storage key for a model profile.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier.

        Returns
        -------
        str
            Storage key used in ``_profiles``.
        """
        return f"{pyramid_id}:{model_name}" if pyramid_id else model_name

    def _get_profile_locked(self, model_name: str, pyramid_id: Optional[str]) -> CapabilityProfile:
        """
        Fetch or create a profile while holding the registry lock.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier.

        Returns
        -------
        CapabilityProfile
            Existing or newly-seeded profile.
        """
        key = self._profile_key(model_name, pyramid_id)
        if key not in self._profiles:
            self._profiles[key] = self._seed_profile(model_name, pyramid_id)
        return self._profiles[key]

    def _seed_profile(self, model_name: str, pyramid_id: Optional[str]) -> CapabilityProfile:
        """
        Create a profile using heuristic tier rules.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier.

        Returns
        -------
        CapabilityProfile
            Seeded profile instance.
        """
        tier, style, compliance = _heuristic_tier(model_name)
        return CapabilityProfile(
            model=model_name,
            pyramid_id=pyramid_id,
            format_compliance=compliance,
            tier=tier,
            fewshot_style=style,
        )

    def _profile_from_dict(
        self, model_name: str, pyramid_id: Optional[str], profile_dict: dict
    ) -> CapabilityProfile:
        """
        Hydrate a profile from a serialized dictionary.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier.
        profile_dict : dict
            Serialized profile data.

        Returns
        -------
        CapabilityProfile
            Hydrated profile instance.
        """
        recent_outcomes = profile_dict.get("recent_outcomes") or []
        profile = CapabilityProfile(
            model=model_name,
            pyramid_id=pyramid_id,
            total_attempts=profile_dict.get("total_attempts", 0),
            successes=profile_dict.get("successes", 0),
            translated=profile_dict.get("translated", 0),
            failures=profile_dict.get("failures", 0),
            average_cost=profile_dict.get("average_cost", 0.0),
            format_compliance=profile_dict.get("format_compliance", 0.5),
            tier=profile_dict.get("tier", "unknown"),
            fewshot_style=profile_dict.get("fewshot_style", "light"),
            recent_outcomes=deque(recent_outcomes, maxlen=100),
        )
        if recent_outcomes:
            profile.update_compliance()
        return profile

    def _check_tier_reclassification_locked(
        self,
        model_name: str,
        pyramid_id: Optional[str],
        profile: CapabilityProfile,
    ):
        """
        Recompute tier and few-shot style for a profile.

        Parameters
        ----------
        model_name : str
            Model identifier.
        pyramid_id : Optional[str]
            Pyramid identifier.
        profile : CapabilityProfile
            Profile to update.
        """
        old_tier = profile.tier
        new_tier, new_style = profile._classify()

        if old_tier != new_tier:
            profile.tier = new_tier
            profile.fewshot_style = new_style
            self._dirty = True

            model_label = f"{pyramid_id}:{model_name}" if pyramid_id else model_name
            logger.info(
                "Model %s reclassified: %s -> %s (compliance: %.1f%%)",
                model_label,
                old_tier,
                new_tier,
                profile.format_compliance * 100,
            )

    def _determine_winner(
        self, profile1: Optional[CapabilityProfile], profile2: Optional[CapabilityProfile]
    ) -> str:
        """
        Determine the better profile by compliance and cost.

        Parameters
        ----------
        profile1 : Optional[CapabilityProfile]
            First profile.
        profile2 : Optional[CapabilityProfile]
            Second profile.

        Returns
        -------
        str
            ``"model1"`` or ``"model2"``.
        """
        if not profile1:
            return "model2"
        if not profile2:
            return "model1"

        if profile1.format_compliance > profile2.format_compliance:
            return "model1"
        if profile2.format_compliance > profile1.format_compliance:
            return "model2"

        if profile1.average_cost < profile2.average_cost:
            return "model1"
        return "model2"

    def _maybe_save(self):
        """
        Trigger a lazy save if the interval has elapsed.
        """
        with self.lock:
            self._maybe_save_locked()

    def _maybe_save_locked(self):
        """
        Evaluate and perform a save while holding the lock.
        """
        if not self._dirty:
            return
        now = datetime.now(UTC)
        if (now - self._last_save) >= self._save_interval:
            self._save_locked()

    def _save(self):
        """
        Persist registry data to disk.
        """
        with self.lock:
            self._save_locked()

    def _save_locked(self):
        """
        Persist registry data while holding the lock.
        """
        if not self._dirty:
            return
        try:
            path = files.get_abs_path(PERSIST_PATH)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = {k: v.to_dict() for k, v in self._profiles.items()}
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            self._last_save = datetime.now(UTC)
            self._dirty = False
        except Exception as exc:
            logger.warning("Cortex registry save failed: %s", exc)

    def _load(self):
        """
        Load registry data from disk.
        """
        with self.lock:
            self._load_locked()

    def _load_locked(self):
        """
        Load registry data while holding the lock.
        """
        try:
            path = files.get_abs_path(PERSIST_PATH)
            if not os.path.exists(path):
                return
            with open(path, "r") as f:
                data = json.load(f)
            if isinstance(data, dict) and "profiles" in data:
                data = data.get("profiles", {})
            for model_key, profile_dict in data.items():
                model_name = (
                    profile_dict.get("model")
                    or profile_dict.get("model_name")
                    or model_key.split(":", 1)[-1]
                )
                pyramid_id = profile_dict.get("pyramid_id")
                if pyramid_id is None and ":" in model_key:
                    pyramid_id, model_name = model_key.split(":", 1)
                key = self._profile_key(model_name, pyramid_id)
                self._profiles[key] = self._profile_from_dict(
                    model_name, pyramid_id, profile_dict
                )
            logger.info("Cortex registry loaded %s profiles", len(self._profiles))
        except Exception as exc:
            logger.warning("Cortex registry load failed: %s", exc)

    def force_save(self):
        """Force immediate persistence (for shutdown hooks)."""
        with self.lock:
            self._save_locked()


def get_registry() -> ModelCapabilityRegistry:
    """Module-level accessor for the singleton."""
    return ModelCapabilityRegistry()
