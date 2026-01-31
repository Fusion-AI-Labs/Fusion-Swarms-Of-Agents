"""
Graders — String matching and similarity-based evaluation.

Implements EVAL-001 (String Graders), EVAL-002 (Similarity Graders),
EVAL-004 (Code Eval), and EVAL-005 (LLM-as-Judge).
"""

import ast
import difflib
import logging
import math
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionEval.Graders")


@dataclass
class GradeResult:
    """Result of a grading operation."""
    passed: bool = False
    score: float = 0.0  # 0.0 - 1.0
    grader: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    explanation: str = ""


# --- EVAL-001: String Graders ---

class StringGrader:
    """Exact and pattern-based string comparison graders."""

    @staticmethod
    def exact_match(expected: str, actual: str, case_sensitive: bool = True) -> GradeResult:
        if not case_sensitive:
            passed = expected.lower() == actual.lower()
        else:
            passed = expected == actual
        return GradeResult(
            passed=passed,
            score=1.0 if passed else 0.0,
            grader="exact_match",
            details={"case_sensitive": case_sensitive},
        )

    @staticmethod
    def contains(expected: str, actual: str, case_sensitive: bool = False) -> GradeResult:
        if not case_sensitive:
            passed = expected.lower() in actual.lower()
        else:
            passed = expected in actual
        return GradeResult(
            passed=passed,
            score=1.0 if passed else 0.0,
            grader="contains",
        )

    @staticmethod
    def regex_match(pattern: str, actual: str, flags: int = 0) -> GradeResult:
        match = re.search(pattern, actual, flags)
        passed = match is not None
        return GradeResult(
            passed=passed,
            score=1.0 if passed else 0.0,
            grader="regex_match",
            details={"pattern": pattern, "match": match.group(0) if match else None},
        )

    @staticmethod
    def starts_with(prefix: str, actual: str, case_sensitive: bool = False) -> GradeResult:
        if not case_sensitive:
            passed = actual.lower().startswith(prefix.lower())
        else:
            passed = actual.startswith(prefix)
        return GradeResult(passed=passed, score=1.0 if passed else 0.0, grader="starts_with")

    @staticmethod
    def not_empty(actual: str) -> GradeResult:
        passed = bool(actual and actual.strip())
        return GradeResult(passed=passed, score=1.0 if passed else 0.0, grader="not_empty")


# --- EVAL-002: Similarity Graders ---

class SimilarityGrader:
    """Similarity-based text comparison graders."""

    @staticmethod
    def fuzzy_match(expected: str, actual: str, threshold: float = 0.8) -> GradeResult:
        ratio = difflib.SequenceMatcher(None, expected, actual).ratio()
        return GradeResult(
            passed=ratio >= threshold,
            score=ratio,
            grader="fuzzy_match",
            details={"threshold": threshold},
        )

    @staticmethod
    def levenshtein(expected: str, actual: str, max_distance: int = 10) -> GradeResult:
        m, n = len(expected), len(actual)
        if abs(m - n) > max_distance:
            return GradeResult(passed=False, score=0.0, grader="levenshtein",
                               details={"distance": abs(m - n)})
        dp = list(range(n + 1))
        for i in range(1, m + 1):
            prev = dp[0]
            dp[0] = i
            for j in range(1, n + 1):
                temp = dp[j]
                if expected[i - 1] == actual[j - 1]:
                    dp[j] = prev
                else:
                    dp[j] = 1 + min(prev, dp[j], dp[j - 1])
                prev = temp
        distance = dp[n]
        max_len = max(m, n, 1)
        score = 1.0 - (distance / max_len)
        return GradeResult(
            passed=distance <= max_distance,
            score=max(0.0, score),
            grader="levenshtein",
            details={"distance": distance, "max_distance": max_distance},
        )

    @staticmethod
    def cosine_similarity(text_a: str, text_b: str, threshold: float = 0.7) -> GradeResult:
        """Word-level cosine similarity (no external deps)."""
        words_a = text_a.lower().split()
        words_b = text_b.lower().split()
        vocab = set(words_a) | set(words_b)
        if not vocab:
            return GradeResult(passed=False, score=0.0, grader="cosine_similarity")
        vec_a = {w: words_a.count(w) for w in vocab}
        vec_b = {w: words_b.count(w) for w in vocab}
        dot = sum(vec_a[w] * vec_b[w] for w in vocab)
        mag_a = math.sqrt(sum(v ** 2 for v in vec_a.values()))
        mag_b = math.sqrt(sum(v ** 2 for v in vec_b.values()))
        if mag_a == 0 or mag_b == 0:
            return GradeResult(passed=False, score=0.0, grader="cosine_similarity")
        sim = dot / (mag_a * mag_b)
        return GradeResult(
            passed=sim >= threshold,
            score=sim,
            grader="cosine_similarity",
            details={"threshold": threshold},
        )


# --- EVAL-004: Code Eval ---

class CodeGrader:
    """Evaluate code generation quality."""

    @staticmethod
    def syntax_check(code: str, language: str = "python") -> GradeResult:
        if language == "python":
            try:
                ast.parse(code)
                return GradeResult(passed=True, score=1.0, grader="syntax_check")
            except SyntaxError as e:
                return GradeResult(
                    passed=False, score=0.0, grader="syntax_check",
                    details={"error": str(e), "line": e.lineno},
                )
        elif language in ("javascript", "typescript"):
            # Basic bracket/paren balance check
            opens = sum(1 for c in code if c in "({[")
            closes = sum(1 for c in code if c in ")}]")
            balanced = opens == closes
            return GradeResult(
                passed=balanced, score=1.0 if balanced else 0.5,
                grader="syntax_check",
                details={"language": language, "balanced": balanced},
            )
        return GradeResult(passed=True, score=0.5, grader="syntax_check",
                           details={"note": f"No validator for {language}"})

    @staticmethod
    def execution_test(code: str, expected_output: str = "", timeout: int = 10) -> GradeResult:
        """Execute Python code and check output."""
        try:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
                f.write(code)
                f.flush()
                result = subprocess.run(
                    ["python", f.name],
                    capture_output=True, text=True, timeout=timeout,
                )
            actual = result.stdout.strip()
            if result.returncode != 0:
                return GradeResult(
                    passed=False, score=0.0, grader="execution_test",
                    details={"stderr": result.stderr, "returncode": result.returncode},
                )
            if expected_output:
                match = actual == expected_output.strip()
                return GradeResult(
                    passed=match, score=1.0 if match else 0.3,
                    grader="execution_test",
                    details={"expected": expected_output, "actual": actual},
                )
            return GradeResult(passed=True, score=0.8, grader="execution_test",
                               details={"output": actual})
        except subprocess.TimeoutExpired:
            return GradeResult(passed=False, score=0.0, grader="execution_test",
                               details={"error": "timeout"})
        except Exception as e:
            return GradeResult(passed=False, score=0.0, grader="execution_test",
                               details={"error": str(e)})

    @staticmethod
    def output_match(expected: str, actual: str) -> GradeResult:
        """Compare expected vs actual code output."""
        exp_lines = expected.strip().splitlines()
        act_lines = actual.strip().splitlines()
        if exp_lines == act_lines:
            return GradeResult(passed=True, score=1.0, grader="output_match")
        ratio = difflib.SequenceMatcher(None, exp_lines, act_lines).ratio()
        return GradeResult(
            passed=ratio > 0.9,
            score=ratio,
            grader="output_match",
            details={"diff": list(difflib.unified_diff(exp_lines, act_lines, lineterm=""))[:20]},
        )


# --- EVAL-005: LLM-as-Judge ---

class LLMJudge:
    """Use a strong model to evaluate outputs."""

    def __init__(self, provider_manager=None):
        self._pm = provider_manager

    async def judge(
        self,
        prompt: str,
        response: str,
        criteria: str = "accuracy, helpfulness, and correctness",
        model: str = "",
        scale: int = 10,
    ) -> GradeResult:
        """Have an LLM judge a response on given criteria."""
        if self._pm is None:
            try:
                from python.providers.failover import get_provider_manager
                self._pm = get_provider_manager()
            except Exception:
                return GradeResult(
                    passed=False, score=0.0, grader="llm_judge",
                    explanation="No provider manager available",
                )

        from python.providers.base import GenerationConfig, UnifiedMessage

        judge_prompt = (
            f"You are an expert evaluator. Rate the following response on a scale of 1-{scale} "
            f"based on: {criteria}.\n\n"
            f"**Prompt:** {prompt}\n\n"
            f"**Response:** {response}\n\n"
            f"Reply with ONLY a JSON object: {{\"score\": <number>, \"explanation\": \"<brief reason>\"}}"
        )

        try:
            msgs = [UnifiedMessage(role="user", content=judge_prompt)]
            cfg = GenerationConfig(model=model, max_tokens=200, temperature=0, json_mode=True)
            resp = await self._pm.generate(msgs, cfg)
            import json
            data = json.loads(resp.text)
            raw_score = float(data.get("score", 0))
            normalized = raw_score / scale
            return GradeResult(
                passed=normalized >= 0.7,
                score=normalized,
                grader="llm_judge",
                explanation=data.get("explanation", ""),
                details={"raw_score": raw_score, "scale": scale, "model": resp.model},
            )
        except Exception as e:
            return GradeResult(
                passed=False, score=0.0, grader="llm_judge",
                explanation=f"Judge error: {e}",
            )
