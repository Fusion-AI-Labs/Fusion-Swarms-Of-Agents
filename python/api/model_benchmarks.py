"""
Model Benchmarks — Static benchmark data for known models.

Contains published benchmark scores (MMLU, HumanEval, Arena Elo, etc.)
for models used by the Fusion Swarms system. Used by the metrics dashboard
and self-awareness engine to compare actual vs expected performance.

Sources: LMSYS Chatbot Arena, HuggingFace Open LLM Leaderboard,
         Artificial Analysis, official model cards.
"""

from typing import Dict, Optional

BENCHMARKS: Dict[str, Dict[str, float]] = {
    # === Anthropic ===
    "claude-opus-4-5": {
        "arena_elo": 1320, "mmlu": 89.1, "humaneval": 84.9,
        "gsm8k": 95.8, "mt_bench": 9.4, "swe_bench": 49.0,
    },
    "claude-sonnet-4": {
        "arena_elo": 1285, "mmlu": 87.4, "humaneval": 92.0,
        "gsm8k": 96.4, "mt_bench": 9.2, "swe_bench": 77.2,
    },
    "claude-haiku-3.5": {
        "arena_elo": 1180, "mmlu": 75.2, "humaneval": 75.0,
        "gsm8k": 85.0, "mt_bench": 8.1,
    },
    # === OpenAI ===
    "gpt-5": {
        "arena_elo": 1350, "mmlu": 92.0, "humaneval": 95.0,
        "gsm8k": 97.5, "mt_bench": 9.5,
    },
    "gpt-5.1-codex": {
        "arena_elo": 1330, "mmlu": 90.5, "humaneval": 96.0,
        "gsm8k": 96.0, "mt_bench": 9.3,
    },
    "gpt-4.1": {
        "arena_elo": 1290, "mmlu": 88.7, "humaneval": 90.2,
        "gsm8k": 95.0, "mt_bench": 9.1,
    },
    "gpt-4.1-mini": {
        "arena_elo": 1220, "mmlu": 82.0, "humaneval": 85.0,
        "gsm8k": 90.0, "mt_bench": 8.5,
    },
    "gpt-4.1-nano": {
        "arena_elo": 1150, "mmlu": 75.0, "humaneval": 72.0,
        "gsm8k": 82.0, "mt_bench": 7.8,
    },
    # === Google ===
    "gemini-3-pro": {
        "arena_elo": 1340, "mmlu": 91.5, "humaneval": 93.0,
        "gsm8k": 97.0, "mt_bench": 9.4,
    },
    "gemini-2.5-pro": {
        "arena_elo": 1310, "mmlu": 90.0, "humaneval": 91.5,
        "gsm8k": 96.5, "mt_bench": 9.3,
    },
    "gemini-2.5-flash": {
        "arena_elo": 1230, "mmlu": 83.5, "humaneval": 82.0,
        "gsm8k": 91.0, "mt_bench": 8.6,
    },
    # === DeepSeek ===
    "deepseek-v3": {
        "arena_elo": 1280, "mmlu": 87.1, "humaneval": 82.6,
        "gsm8k": 89.3, "mt_bench": 8.8,
    },
    "deepseek-r1": {
        "arena_elo": 1295, "mmlu": 90.8, "humaneval": 85.0,
        "gsm8k": 97.3, "mt_bench": 9.0,
    },
    # === Qwen ===
    "qwen3-235b": {
        "arena_elo": 1270, "mmlu": 86.5, "humaneval": 80.0,
        "gsm8k": 88.0, "mt_bench": 8.7,
    },
    "qwen3-32b": {
        "arena_elo": 1200, "mmlu": 81.0, "humaneval": 75.0,
        "gsm8k": 84.0, "mt_bench": 8.2,
    },
    # === Meta ===
    "llama-4-maverick": {
        "arena_elo": 1260, "mmlu": 85.5, "humaneval": 81.0,
        "gsm8k": 87.5, "mt_bench": 8.6,
    },
    "llama-4-scout": {
        "arena_elo": 1210, "mmlu": 80.0, "humaneval": 76.0,
        "gsm8k": 83.0, "mt_bench": 8.1,
    },
    # === xAI ===
    "grok-4": {
        "arena_elo": 1300, "mmlu": 88.5, "humaneval": 87.0,
        "gsm8k": 94.0, "mt_bench": 9.1,
    },
    "grok-3": {
        "arena_elo": 1260, "mmlu": 85.0, "humaneval": 83.0,
        "gsm8k": 90.0, "mt_bench": 8.7,
    },
    # === Mistral ===
    "mistral-large-3": {
        "arena_elo": 1240, "mmlu": 84.0, "humaneval": 79.0,
        "gsm8k": 86.0, "mt_bench": 8.5,
    },
}

# Aliases for fuzzy matching
_ALIASES: Dict[str, str] = {
    "claude-opus-4-5-20251101": "claude-opus-4-5",
    "claude-sonnet-4-20250514": "claude-sonnet-4",
    "claude-3-5-haiku-20241022": "claude-haiku-3.5",
    "gpt-5.1-codex-mini": "gpt-4.1-mini",
    "codex-mini-latest": "gpt-4.1-mini",
    "gemini-3-pro-preview": "gemini-3-pro",
    "gemini-2.5-pro-preview": "gemini-2.5-pro",
    "deepseek-chat": "deepseek-v3",
    "deepseek-reasoner": "deepseek-r1",
}


def get_benchmarks_for_model(name: str) -> Optional[Dict[str, float]]:
    """Get benchmark scores for a model by exact or fuzzy match."""
    # Exact match
    if name in BENCHMARKS:
        return BENCHMARKS[name]

    # Alias match
    canonical = _ALIASES.get(name)
    if canonical and canonical in BENCHMARKS:
        return BENCHMARKS[canonical]

    # Fuzzy: strip provider prefix (e.g. "anthropic/claude-opus-4-5")
    if "/" in name:
        short = name.rsplit("/", 1)[-1]
        return get_benchmarks_for_model(short)

    # Fuzzy: find best substring match
    name_lower = name.lower()
    for key in BENCHMARKS:
        if key.lower() in name_lower or name_lower in key.lower():
            return BENCHMARKS[key]

    return None


def get_all_benchmarks() -> Dict[str, Dict[str, float]]:
    """Return all benchmark data."""
    return dict(BENCHMARKS)
