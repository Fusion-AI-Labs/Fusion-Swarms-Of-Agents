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
import os
import time
import threading
import logging
from dataclasses import dataclass, field, asdict
from typing import Dict, Literal, Optional

from python.helpers import files

logger = logging.getLogger("ModelCortex")

PERSIST_PATH = "data/cortex_registry.json"
SAVE_INTERVAL = 30  # seconds

Tier = Literal["native", "assisted", "translated", "hopeless", "unknown"]
FewShotStyle = Literal["none", "light", "moderate", "heavy"]


@dataclass
class CapabilityProfile:
    model: str = ""
    total_attempts: int = 0
    successes: int = 0
    translated: int = 0
    failures: int = 0
    format_compliance: float = 0.5  # 0.0 - 1.0
    tier: Tier = "unknown"
    fewshot_style: FewShotStyle = "light"

    def update_compliance(self):
        """Recalculate compliance ratio from real data."""
        if self.total_attempts == 0:
            return
        # successes + translated both count as "worked", but only
        # successes count as "native compliance"
        self.format_compliance = self.successes / self.total_attempts
        self._classify()

    def _classify(self):
        """Determine tier from compliance ratio and sample size."""
        if self.total_attempts < 3:
            # Not enough data — keep heuristic or unknown
            return
        c = self.format_compliance
        if c >= 0.85:
            self.tier = "native"
            self.fewshot_style = "none"
        elif c >= 0.40:
            self.tier = "assisted"
            self.fewshot_style = "moderate"
        elif self.total_attempts >= 20 and c < 0.10:
            self.tier = "hopeless"
            self.fewshot_style = "heavy"
        else:
            self.tier = "translated"
            self.fewshot_style = "heavy"

    def record_outcome(self, outcome: str):
        """Record a tool-call outcome: 'success', 'translated', or 'failure'."""
        self.total_attempts += 1
        if outcome == "success":
            self.successes += 1
        elif outcome == "translated":
            self.translated += 1
        else:
            self.failures += 1
        self.update_compliance()

    def to_dict(self) -> dict:
        return asdict(self)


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
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._profiles: Dict[str, CapabilityProfile] = {}
                    inst._last_save = 0.0
                    inst._dirty = False
                    inst._load()
                    cls._instance = inst
        return cls._instance

    # --- public API ---

    def get_profile(self, model_name: str) -> CapabilityProfile:
        """Get or create a capability profile for a model."""
        if model_name not in self._profiles:
            self._profiles[model_name] = self._seed_profile(model_name)
        return self._profiles[model_name]

    def record_outcome(self, model_name: str, outcome: str):
        """Record a tool-call outcome and schedule persistence."""
        profile = self.get_profile(model_name)
        profile.record_outcome(outcome)
        self._dirty = True
        self._maybe_save()

    def get_tier(self, model_name: str) -> Tier:
        return self.get_profile(model_name).tier

    def is_native(self, model_name: str) -> bool:
        return self.get_tier(model_name) == "native"

    def all_profiles(self) -> Dict[str, dict]:
        return {k: v.to_dict() for k, v in self._profiles.items()}

    def stats(self) -> dict:
        total = len(self._profiles)
        by_tier = {}
        for p in self._profiles.values():
            by_tier[p.tier] = by_tier.get(p.tier, 0) + 1
        total_attempts = sum(p.total_attempts for p in self._profiles.values())
        total_successes = sum(p.successes for p in self._profiles.values())
        total_translated = sum(p.translated for p in self._profiles.values())
        total_failures = sum(p.failures for p in self._profiles.values())
        return {
            "total_models": total,
            "by_tier": by_tier,
            "total_attempts": total_attempts,
            "total_successes": total_successes,
            "total_translated": total_translated,
            "total_failures": total_failures,
            "overall_compliance": (total_successes / total_attempts) if total_attempts else 0,
        }

    # --- internals ---

    def _seed_profile(self, model_name: str) -> CapabilityProfile:
        tier, style, compliance = _heuristic_tier(model_name)
        return CapabilityProfile(
            model=model_name,
            format_compliance=compliance,
            tier=tier,
            fewshot_style=style,
        )

    def _maybe_save(self):
        now = time.time()
        if self._dirty and (now - self._last_save) >= SAVE_INTERVAL:
            self._save()

    def _save(self):
        try:
            path = files.get_abs_path(PERSIST_PATH)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = {k: v.to_dict() for k, v in self._profiles.items()}
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            self._last_save = time.time()
            self._dirty = False
        except Exception as e:
            logger.warning(f"Cortex registry save failed: {e}")

    def _load(self):
        try:
            path = files.get_abs_path(PERSIST_PATH)
            if not os.path.exists(path):
                return
            with open(path, "r") as f:
                data = json.load(f)
            for model_name, profile_dict in data.items():
                p = CapabilityProfile(**profile_dict)
                self._profiles[model_name] = p
            logger.info(f"Cortex registry loaded {len(self._profiles)} profiles")
        except Exception as e:
            logger.warning(f"Cortex registry load failed: {e}")

    def force_save(self):
        """Force immediate persistence (for shutdown hooks)."""
        if self._dirty:
            self._save()


def get_registry() -> ModelCapabilityRegistry:
    """Module-level accessor for the singleton."""
    return ModelCapabilityRegistry()
