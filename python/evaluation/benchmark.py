"""
Benchmark Runner & A/B Testing — EVAL-006, EVAL-007, EVAL-008, EVAL-009, EVAL-010.

Run standardized benchmarks, compare models, detect regressions,
manage evaluation datasets, and produce dashboard data.
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from python.evaluation.graders import GradeResult, StringGrader, SimilarityGrader, CodeGrader, LLMJudge
from python.evaluation.metrics import compute_all_metrics

logger = logging.getLogger("FusionEval.Benchmark")


@dataclass
class EvalCase:
    """A single evaluation test case."""
    id: str
    input: str
    expected: str = ""
    category: str = ""
    grader: str = "fuzzy_match"  # "exact", "contains", "fuzzy_match", "cosine", "llm_judge", "code_syntax", "code_exec"
    threshold: float = 0.8
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvalResult:
    """Result of running one eval case."""
    case_id: str
    model: str
    provider: str
    passed: bool
    score: float
    latency_ms: float
    response: str = ""
    grade: Optional[GradeResult] = None
    error: Optional[str] = None


@dataclass
class BenchmarkRun:
    """A complete benchmark run."""
    id: str
    name: str
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None
    results: List[EvalResult] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)


# --- EVAL-007: Eval Dataset Manager ---

class EvalDatasetManager:
    """Manage evaluation datasets — create, store, version, load."""

    def __init__(self, storage_dir: str = "eval_datasets"):
        self._dir = storage_dir
        os.makedirs(self._dir, exist_ok=True)

    def save_dataset(self, name: str, cases: List[EvalCase], version: str = "1.0"):
        path = os.path.join(self._dir, f"{name}_v{version}.jsonl")
        with open(path, "w") as f:
            for case in cases:
                f.write(json.dumps({
                    "id": case.id, "input": case.input, "expected": case.expected,
                    "category": case.category, "grader": case.grader,
                    "threshold": case.threshold, "metadata": case.metadata,
                }) + "\n")
        logger.info(f"Saved dataset {name} v{version} with {len(cases)} cases")
        return path

    def load_dataset(self, name: str, version: str = "1.0") -> List[EvalCase]:
        path = os.path.join(self._dir, f"{name}_v{version}.jsonl")
        if not os.path.exists(path):
            return []
        cases = []
        with open(path, "r") as f:
            for line in f:
                data = json.loads(line.strip())
                cases.append(EvalCase(**data))
        return cases

    def list_datasets(self) -> List[Dict[str, str]]:
        result = []
        if os.path.exists(self._dir):
            for f in os.listdir(self._dir):
                if f.endswith(".jsonl"):
                    parts = f.replace(".jsonl", "").rsplit("_v", 1)
                    name = parts[0]
                    version = parts[1] if len(parts) > 1 else "1.0"
                    result.append({"name": name, "version": version, "file": f})
        return result


# --- EVAL-008: Benchmark Runner ---

class BenchmarkRunner:
    """Run evaluation benchmarks across models/providers."""

    def __init__(self, provider_manager=None):
        self._pm = provider_manager
        self._runs: List[BenchmarkRun] = []

    async def run(
        self,
        name: str,
        cases: List[EvalCase],
        model: str = "",
        provider: Optional[str] = None,
        concurrency: int = 5,
    ) -> BenchmarkRun:
        """Run a benchmark on a model."""
        if self._pm is None:
            try:
                from python.providers.failover import get_provider_manager
                self._pm = get_provider_manager()
            except Exception:
                raise RuntimeError("No provider manager available")

        run = BenchmarkRun(id=f"bench_{int(time.time())}", name=name)
        sem = asyncio.Semaphore(concurrency)

        async def eval_one(case: EvalCase) -> EvalResult:
            async with sem:
                return await self._eval_case(case, model, provider)

        tasks = [eval_one(c) for c in cases]
        run.results = await asyncio.gather(*tasks)
        run.finished_at = datetime.now(timezone.utc).isoformat()
        run.summary = self._summarize(run.results)
        self._runs.append(run)
        return run

    async def _eval_case(self, case: EvalCase, model: str, provider: Optional[str]) -> EvalResult:
        from python.providers.base import GenerationConfig, UnifiedMessage

        start = time.time()
        try:
            msgs = [UnifiedMessage(role="user", content=case.input)]
            cfg = GenerationConfig(model=model, max_tokens=2048, temperature=0)
            resp = await self._pm.generate(msgs, cfg, preferred_provider=provider)
            latency = (time.time() - start) * 1000
            actual = resp.text.strip()

            grade = self._grade(case, actual)
            return EvalResult(
                case_id=case.id, model=resp.model, provider=resp.provider,
                passed=grade.passed, score=grade.score, latency_ms=latency,
                response=actual, grade=grade,
            )
        except Exception as e:
            latency = (time.time() - start) * 1000
            return EvalResult(
                case_id=case.id, model=model, provider=provider or "",
                passed=False, score=0.0, latency_ms=latency, error=str(e),
            )

    def _grade(self, case: EvalCase, actual: str) -> GradeResult:
        grader = case.grader
        expected = case.expected
        if grader == "exact":
            return StringGrader.exact_match(expected, actual)
        elif grader == "contains":
            return StringGrader.contains(expected, actual)
        elif grader == "regex":
            return StringGrader.regex_match(expected, actual)
        elif grader == "fuzzy_match":
            return SimilarityGrader.fuzzy_match(expected, actual, case.threshold)
        elif grader == "cosine":
            return SimilarityGrader.cosine_similarity(expected, actual, case.threshold)
        elif grader == "levenshtein":
            return SimilarityGrader.levenshtein(expected, actual)
        elif grader == "code_syntax":
            lang = case.metadata.get("language", "python")
            return CodeGrader.syntax_check(actual, lang)
        elif grader == "code_exec":
            return CodeGrader.execution_test(actual, expected)
        else:
            return SimilarityGrader.fuzzy_match(expected, actual, case.threshold)

    def _summarize(self, results: List[EvalResult]) -> Dict[str, Any]:
        total = len(results)
        passed = sum(1 for r in results if r.passed)
        scores = [r.score for r in results]
        latencies = [r.latency_ms for r in results]
        errors = sum(1 for r in results if r.error)
        return {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 3) if total else 0,
            "avg_score": round(sum(scores) / len(scores), 4) if scores else 0,
            "avg_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else 0,
            "errors": errors,
        }


# --- EVAL-006: A/B Testing ---

class ABTester:
    """Compare responses from 2+ models side-by-side."""

    def __init__(self, provider_manager=None):
        self._pm = provider_manager

    async def compare(
        self,
        prompt: str,
        models: List[Dict[str, str]],  # [{"model": "...", "provider": "..."}, ...]
        grader: str = "fuzzy_match",
        expected: str = "",
    ) -> Dict[str, Any]:
        """Run the same prompt through multiple models and compare."""
        if self._pm is None:
            from python.providers.failover import get_provider_manager
            self._pm = get_provider_manager()

        from python.providers.base import GenerationConfig, UnifiedMessage
        results = {}
        for entry in models:
            model = entry.get("model", "")
            prov = entry.get("provider")
            label = f"{prov or 'auto'}/{model}"
            try:
                msgs = [UnifiedMessage(role="user", content=prompt)]
                cfg = GenerationConfig(model=model, max_tokens=2048, temperature=0)
                start = time.time()
                resp = await self._pm.generate(msgs, cfg, preferred_provider=prov)
                latency = (time.time() - start) * 1000
                metrics = {}
                if expected:
                    metrics = {k: v.score for k, v in compute_all_metrics(expected, resp.text).items()}
                results[label] = {
                    "text": resp.text[:500],
                    "latency_ms": round(latency, 1),
                    "tokens": resp.usage,
                    "metrics": metrics,
                }
            except Exception as e:
                results[label] = {"error": str(e)}
        return results


# --- EVAL-009: Regression Detection ---

class RegressionDetector:
    """Detect when model quality drops below baseline."""

    def __init__(self):
        self._baselines: Dict[str, Dict[str, float]] = {}

    def set_baseline(self, benchmark_name: str, metrics: Dict[str, float]):
        """Set baseline metrics for a benchmark."""
        self._baselines[benchmark_name] = metrics

    def check(self, benchmark_name: str, current: Dict[str, float], tolerance: float = 0.05) -> Dict[str, Any]:
        """Check current metrics against baseline."""
        baseline = self._baselines.get(benchmark_name)
        if not baseline:
            return {"status": "no_baseline", "regressions": []}

        regressions = []
        for metric, base_val in baseline.items():
            curr_val = current.get(metric, 0)
            if curr_val < base_val - tolerance:
                regressions.append({
                    "metric": metric,
                    "baseline": base_val,
                    "current": curr_val,
                    "delta": round(curr_val - base_val, 4),
                })

        return {
            "status": "regression" if regressions else "ok",
            "regressions": regressions,
            "baseline": baseline,
            "current": current,
        }


# --- EVAL-010: Dashboard Data ---

def get_eval_dashboard(runs: List[BenchmarkRun]) -> Dict[str, Any]:
    """Generate dashboard data from benchmark runs."""
    if not runs:
        return {"runs": 0, "models": [], "trends": []}
    models_seen = set()
    trends = []
    for run in runs[-20:]:
        models_seen.update(r.model for r in run.results)
        trends.append({
            "name": run.name,
            "date": run.started_at,
            **run.summary,
        })
    return {
        "runs": len(runs),
        "models": list(models_seen),
        "latest": runs[-1].summary if runs else {},
        "trends": trends,
    }
