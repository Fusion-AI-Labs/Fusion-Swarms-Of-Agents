"""
NLP Metrics — BLEU, ROUGE, METEOR, GLEU scores.

Implements EVAL-003 (NLP Metrics) with pure-Python implementations
that require no external dependencies.
"""

import logging
import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List

logger = logging.getLogger("FusionEval.Metrics")


@dataclass
class MetricResult:
    """Result of a metric computation."""
    name: str
    score: float  # 0.0 - 1.0
    details: Dict[str, Any] = field(default_factory=dict)


def _tokenize(text: str) -> List[str]:
    """Simple whitespace + punctuation tokenizer."""
    import re
    return re.findall(r"\b\w+\b", text.lower())


def _get_ngrams(tokens: List[str], n: int) -> List[tuple]:
    """Extract n-grams from token list."""
    return [tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


# --- BLEU ---

def bleu_score(
    reference: str,
    candidate: str,
    max_n: int = 4,
    weights: List[float] = None,
) -> MetricResult:
    """
    Compute BLEU score (Bilingual Evaluation Understudy).

    Uses modified precision with brevity penalty.
    """
    ref_tokens = _tokenize(reference)
    cand_tokens = _tokenize(candidate)

    if not cand_tokens:
        return MetricResult(name="bleu", score=0.0)

    if weights is None:
        weights = [1.0 / max_n] * max_n

    precisions = []
    for n in range(1, max_n + 1):
        ref_ngrams = Counter(_get_ngrams(ref_tokens, n))
        cand_ngrams = Counter(_get_ngrams(cand_tokens, n))
        clipped = sum(min(count, ref_ngrams.get(ng, 0)) for ng, count in cand_ngrams.items())
        total = sum(cand_ngrams.values())
        if total == 0:
            precisions.append(0.0)
        else:
            precisions.append(clipped / total)

    # Brevity penalty
    bp = 1.0
    if len(cand_tokens) < len(ref_tokens):
        bp = math.exp(1 - len(ref_tokens) / max(len(cand_tokens), 1))

    # Geometric mean of precisions
    log_avg = 0.0
    for w, p in zip(weights, precisions):
        if p == 0:
            return MetricResult(name="bleu", score=0.0, details={"precisions": precisions, "bp": bp})
        log_avg += w * math.log(p)

    score = bp * math.exp(log_avg)
    return MetricResult(
        name="bleu",
        score=round(score, 4),
        details={"precisions": [round(p, 4) for p in precisions], "brevity_penalty": round(bp, 4)},
    )


# --- ROUGE ---

def rouge_score(reference: str, candidate: str, variant: str = "rouge-l") -> MetricResult:
    """
    Compute ROUGE score.

    Supports rouge-1, rouge-2, rouge-l.
    """
    ref_tokens = _tokenize(reference)
    cand_tokens = _tokenize(candidate)

    if not ref_tokens or not cand_tokens:
        return MetricResult(name=variant, score=0.0)

    if variant == "rouge-1":
        return _rouge_n(ref_tokens, cand_tokens, 1)
    elif variant == "rouge-2":
        return _rouge_n(ref_tokens, cand_tokens, 2)
    elif variant == "rouge-l":
        return _rouge_l(ref_tokens, cand_tokens)
    else:
        return MetricResult(name=variant, score=0.0, details={"error": f"Unknown variant: {variant}"})


def _rouge_n(ref_tokens: List[str], cand_tokens: List[str], n: int) -> MetricResult:
    ref_ngrams = Counter(_get_ngrams(ref_tokens, n))
    cand_ngrams = Counter(_get_ngrams(cand_tokens, n))
    overlap = sum(min(ref_ngrams[ng], cand_ngrams[ng]) for ng in ref_ngrams if ng in cand_ngrams)
    ref_count = sum(ref_ngrams.values())
    cand_count = sum(cand_ngrams.values())
    precision = overlap / cand_count if cand_count > 0 else 0
    recall = overlap / ref_count if ref_count > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return MetricResult(
        name=f"rouge-{n}",
        score=round(f1, 4),
        details={"precision": round(precision, 4), "recall": round(recall, 4)},
    )


def _rouge_l(ref_tokens: List[str], cand_tokens: List[str]) -> MetricResult:
    """ROUGE-L using longest common subsequence."""
    m, n = len(ref_tokens), len(cand_tokens)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref_tokens[i - 1] == cand_tokens[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    lcs = dp[m][n]
    precision = lcs / n if n > 0 else 0
    recall = lcs / m if m > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return MetricResult(
        name="rouge-l",
        score=round(f1, 4),
        details={"lcs_length": lcs, "precision": round(precision, 4), "recall": round(recall, 4)},
    )


# --- METEOR ---

def meteor_score(reference: str, candidate: str, alpha: float = 0.9, beta: float = 3.0, gamma: float = 0.5) -> MetricResult:
    """
    Compute METEOR score (Metric for Evaluation of Translation with Explicit ORdering).

    Simplified version using unigram matching with penalty for fragmentation.
    """
    ref_tokens = _tokenize(reference)
    cand_tokens = _tokenize(candidate)

    if not ref_tokens or not cand_tokens:
        return MetricResult(name="meteor", score=0.0)

    ref_set = set(ref_tokens)
    cand_set = set(cand_tokens)
    matches = len(ref_set & cand_set)

    precision = matches / len(cand_set) if cand_set else 0
    recall = matches / len(ref_set) if ref_set else 0

    if precision + recall == 0:
        return MetricResult(name="meteor", score=0.0)

    f_mean = (precision * recall) / (alpha * precision + (1 - alpha) * recall)

    # Fragmentation penalty (simplified: count chunks of consecutive matches)
    chunks = 0
    in_match = False
    for t in cand_tokens:
        if t in ref_set:
            if not in_match:
                chunks += 1
                in_match = True
        else:
            in_match = False

    frag = chunks / matches if matches > 0 else 1.0
    penalty = gamma * (frag ** beta)
    score = f_mean * (1 - penalty)

    return MetricResult(
        name="meteor",
        score=round(max(0.0, score), 4),
        details={
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f_mean": round(f_mean, 4),
            "chunks": chunks,
            "penalty": round(penalty, 4),
        },
    )


# --- GLEU ---

def gleu_score(reference: str, candidate: str, max_n: int = 4) -> MetricResult:
    """
    Compute GLEU (Google-BLEU) score.

    Uses minimum of precision and recall over all n-gram sizes.
    """
    ref_tokens = _tokenize(reference)
    cand_tokens = _tokenize(candidate)

    if not ref_tokens or not cand_tokens:
        return MetricResult(name="gleu", score=0.0)

    all_prec = []
    all_recall = []
    for n in range(1, max_n + 1):
        ref_ngrams = Counter(_get_ngrams(ref_tokens, n))
        cand_ngrams = Counter(_get_ngrams(cand_tokens, n))
        overlap = sum(min(ref_ngrams[ng], cand_ngrams.get(ng, 0)) for ng in ref_ngrams)
        ref_count = sum(ref_ngrams.values())
        cand_count = sum(cand_ngrams.values())
        if cand_count > 0:
            all_prec.append(overlap / cand_count)
        if ref_count > 0:
            all_recall.append(overlap / ref_count)

    if not all_prec or not all_recall:
        return MetricResult(name="gleu", score=0.0)

    score = min(min(all_prec), min(all_recall))
    return MetricResult(
        name="gleu",
        score=round(score, 4),
        details={"precisions": [round(p, 4) for p in all_prec], "recalls": [round(r, 4) for r in all_recall]},
    )


# --- Convenience ---

def compute_all_metrics(reference: str, candidate: str) -> Dict[str, MetricResult]:
    """Compute all available NLP metrics at once."""
    return {
        "bleu": bleu_score(reference, candidate),
        "rouge-1": rouge_score(reference, candidate, "rouge-1"),
        "rouge-2": rouge_score(reference, candidate, "rouge-2"),
        "rouge-l": rouge_score(reference, candidate, "rouge-l"),
        "meteor": meteor_score(reference, candidate),
        "gleu": gleu_score(reference, candidate),
    }
