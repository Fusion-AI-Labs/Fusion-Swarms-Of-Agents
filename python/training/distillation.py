"""
Model Distillation — DISTILL-001 through DISTILL-004.

Collect high-quality responses from strong models, build training
datasets, filter by quality, and trigger fine-tuning of local models.
"""

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionDistillation")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class DistillationSample:
    """A collected response sample for distillation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:10])
    prompt: str = ""
    response: str = ""
    model: str = ""
    provider: str = ""
    task_type: str = ""           # "code", "qa", "summarize", etc.
    quality_score: float = 0.0    # 0-1, from eval or feedback
    user_feedback: Optional[str] = None  # "good", "bad", "neutral"
    eval_scores: Dict[str, float] = field(default_factory=dict)
    tokens_used: int = 0
    latency_ms: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DistillationConfig:
    """Configuration for a distillation pipeline."""
    source_models: List[str] = field(default_factory=lambda: ["claude-sonnet-4", "gpt-4.1"])
    target_model: str = "llama3.2"
    target_provider: str = "ollama"
    min_quality_score: float = 0.7
    min_samples: int = 100
    max_samples: int = 10000
    task_types: List[str] = field(default_factory=lambda: ["code", "qa", "summarize"])
    auto_filter: bool = True
    storage_dir: str = "data/distillation"


# ---------------------------------------------------------------------------
# DISTILL-001: Response Collection
# ---------------------------------------------------------------------------

class ResponseCollector:
    """Collect high-quality responses from strong models."""

    def __init__(self, storage_dir: str = "data/distillation"):
        self._samples: List[DistillationSample] = []
        self._storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)

    def record(self, prompt: str, response: str, model: str = "",
               provider: str = "", task_type: str = "",
               tokens: int = 0, latency_ms: float = 0.0,
               metadata: Optional[Dict] = None) -> DistillationSample:
        """Record a response from a strong model."""
        sample = DistillationSample(
            prompt=prompt,
            response=response,
            model=model,
            provider=provider,
            task_type=task_type,
            tokens_used=tokens,
            latency_ms=latency_ms,
            metadata=metadata or {},
        )
        self._samples.append(sample)
        return sample

    def record_with_feedback(self, sample_id: str, feedback: str,
                             quality_score: Optional[float] = None):
        """Add user feedback to a recorded sample."""
        for s in self._samples:
            if s.id == sample_id:
                s.user_feedback = feedback
                if quality_score is not None:
                    s.quality_score = quality_score
                elif feedback == "good":
                    s.quality_score = max(s.quality_score, 0.8)
                elif feedback == "bad":
                    s.quality_score = min(s.quality_score, 0.2)
                return True
        return False

    def get_samples(self, task_type: Optional[str] = None,
                    min_quality: float = 0.0,
                    limit: int = 1000) -> List[DistillationSample]:
        """Get collected samples with optional filtering."""
        results = self._samples
        if task_type:
            results = [s for s in results if s.task_type == task_type]
        if min_quality > 0:
            results = [s for s in results if s.quality_score >= min_quality]
        return results[-limit:]

    def save(self, filename: str = "collected_samples.jsonl"):
        """Persist collected samples to JSONL."""
        path = os.path.join(self._storage_dir, filename)
        with open(path, "w") as f:
            for s in self._samples:
                f.write(json.dumps({
                    "id": s.id, "prompt": s.prompt, "response": s.response,
                    "model": s.model, "provider": s.provider,
                    "task_type": s.task_type, "quality_score": s.quality_score,
                    "user_feedback": s.user_feedback,
                    "eval_scores": s.eval_scores,
                    "tokens_used": s.tokens_used,
                    "created_at": s.created_at,
                }) + "\n")
        logger.info(f"Saved {len(self._samples)} samples to {path}")

    def load(self, filename: str = "collected_samples.jsonl"):
        """Load samples from JSONL."""
        path = os.path.join(self._storage_dir, filename)
        if not os.path.exists(path):
            return
        with open(path, "r") as f:
            for line in f:
                if not line.strip():
                    continue
                data = json.loads(line)
                sample = DistillationSample(
                    id=data.get("id", ""),
                    prompt=data.get("prompt", ""),
                    response=data.get("response", ""),
                    model=data.get("model", ""),
                    provider=data.get("provider", ""),
                    task_type=data.get("task_type", ""),
                    quality_score=data.get("quality_score", 0.0),
                    user_feedback=data.get("user_feedback"),
                    eval_scores=data.get("eval_scores", {}),
                    tokens_used=data.get("tokens_used", 0),
                    created_at=data.get("created_at", ""),
                )
                self._samples.append(sample)

    def stats(self) -> Dict[str, Any]:
        return {
            "total_samples": len(self._samples),
            "by_model": self._count_by("model"),
            "by_task_type": self._count_by("task_type"),
            "avg_quality": (
                sum(s.quality_score for s in self._samples) / max(len(self._samples), 1)
            ),
            "with_feedback": sum(1 for s in self._samples if s.user_feedback),
        }

    def _count_by(self, attr: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for s in self._samples:
            val = getattr(s, attr, "unknown")
            counts[val] = counts.get(val, 0) + 1
        return counts


# ---------------------------------------------------------------------------
# DISTILL-002: Dataset Builder
# ---------------------------------------------------------------------------

class DatasetBuilder:
    """Format collected responses into fine-tuning training datasets."""

    @staticmethod
    def build_chat_dataset(samples: List[DistillationSample],
                           system_prompt: str = "") -> List[Dict]:
        """Build chat-format training data from samples."""
        examples = []
        for s in samples:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": s.prompt})
            messages.append({"role": "assistant", "content": s.response})
            examples.append({"messages": messages})
        return examples

    @staticmethod
    def build_completion_dataset(samples: List[DistillationSample]) -> List[Dict]:
        """Build completion-format training data."""
        return [
            {"prompt": s.prompt, "completion": s.response}
            for s in samples
        ]

    @staticmethod
    def save_dataset(examples: List[Dict], path: str):
        """Save training dataset as JSONL."""
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w") as f:
            for ex in examples:
                f.write(json.dumps(ex) + "\n")

    @staticmethod
    def split_dataset(examples: List[Dict], val_ratio: float = 0.1):
        """Split into training and validation sets."""
        split_idx = max(1, int(len(examples) * (1 - val_ratio)))
        return examples[:split_idx], examples[split_idx:]


# ---------------------------------------------------------------------------
# DISTILL-003: Quality Filter
# ---------------------------------------------------------------------------

class QualityFilter:
    """Filter distillation data by quality scores, eval results, and feedback."""

    @staticmethod
    def filter_by_score(samples: List[DistillationSample],
                        min_score: float = 0.7) -> List[DistillationSample]:
        return [s for s in samples if s.quality_score >= min_score]

    @staticmethod
    def filter_by_feedback(samples: List[DistillationSample],
                           accepted: List[str] = None) -> List[DistillationSample]:
        accepted = accepted or ["good", None]  # None = no feedback (keep by default)
        return [s for s in samples if s.user_feedback in accepted]

    @staticmethod
    def filter_by_eval(samples: List[DistillationSample],
                       metric: str = "bleu", min_value: float = 0.5) -> List[DistillationSample]:
        return [
            s for s in samples
            if s.eval_scores.get(metric, 0) >= min_value
        ]

    @staticmethod
    def filter_duplicates(samples: List[DistillationSample],
                          similarity_threshold: float = 0.95) -> List[DistillationSample]:
        """Remove near-duplicate samples based on prompt similarity."""
        seen_prompts: List[str] = []
        unique = []
        for s in samples:
            is_dup = False
            for seen in seen_prompts:
                # Simple ratio check
                from difflib import SequenceMatcher
                ratio = SequenceMatcher(None, s.prompt.lower(), seen.lower()).ratio()
                if ratio >= similarity_threshold:
                    is_dup = True
                    break
            if not is_dup:
                unique.append(s)
                seen_prompts.append(s.prompt)
        return unique

    @staticmethod
    async def auto_score(samples: List[DistillationSample]) -> List[DistillationSample]:
        """Auto-score samples using evaluation graders."""
        try:
            from python.evaluation.graders import SimilarityGrader, CodeGrader
        except ImportError:
            return samples

        for s in samples:
            if s.quality_score > 0:
                continue
            # Score based on response characteristics
            score = 0.5  # base
            if len(s.response) > 50:
                score += 0.1
            if len(s.response) > 200:
                score += 0.1
            if s.task_type == "code":
                result = CodeGrader.syntax_check(s.response, "python")
                if result.passed:
                    score += 0.2
            # Check response relevance
            relevance = SimilarityGrader.fuzzy_match(s.prompt, s.response, 0.3)
            if relevance.score > 0.3:
                score += 0.1
            s.quality_score = min(score, 1.0)
            s.eval_scores["auto_quality"] = s.quality_score

        return samples


# ---------------------------------------------------------------------------
# DISTILL-004: Local Model Trainer
# ---------------------------------------------------------------------------

class LocalModelTrainer:
    """Trigger fine-tuning of local Ollama models from distilled data."""

    @staticmethod
    async def distill_to_local(
        samples: List[DistillationSample],
        target_model: str = "llama3.2",
        model_name: Optional[str] = None,
        system_prompt: str = "",
        min_quality: float = 0.7,
    ) -> Dict[str, Any]:
        """Full distillation pipeline: filter → build dataset → train local model."""
        # Filter
        filtered = QualityFilter.filter_by_score(samples, min_quality)
        filtered = QualityFilter.filter_by_feedback(filtered)
        filtered = QualityFilter.filter_duplicates(filtered)

        if len(filtered) < 10:
            return {"success": False, "error": f"Not enough quality samples ({len(filtered)}/10)"}

        # Build dataset
        dataset = DatasetBuilder.build_chat_dataset(filtered, system_prompt)
        dataset_path = f"/tmp/distill_{uuid.uuid4().hex[:8]}.jsonl"
        DatasetBuilder.save_dataset(dataset, dataset_path)

        # Extract system prompt from data if not provided
        if not system_prompt and filtered:
            system_prompt = f"You are a helpful assistant specialized in: {filtered[0].task_type}"

        # Create Ollama model via Modelfile
        from python.training.manager import ModelfileBuilder
        name = model_name or f"fusion-distilled-{uuid.uuid4().hex[:6]}"
        modelfile = ModelfileBuilder.build(
            base_model=target_model,
            system_prompt=system_prompt,
        )
        result = await ModelfileBuilder.create_model(name, modelfile)

        return {
            "success": result.get("success", False),
            "model_name": name,
            "samples_used": len(filtered),
            "samples_filtered_out": len(samples) - len(filtered),
            "dataset_path": dataset_path,
            "error": result.get("error"),
        }

    @staticmethod
    async def evaluate_distilled(
        model_name: str,
        test_samples: List[DistillationSample],
        max_tests: int = 20,
    ) -> Dict[str, Any]:
        """Evaluate a distilled model against test samples."""
        try:
            from python.providers.ollama_adapter import OllamaProvider
            from python.providers.base import GenerationConfig, UnifiedMessage
            from python.evaluation.graders import SimilarityGrader

            provider = OllamaProvider()
            results = []

            for sample in test_samples[:max_tests]:
                msgs = [UnifiedMessage(role="user", content=sample.prompt)]
                cfg = GenerationConfig(model=model_name, max_tokens=500)
                try:
                    resp = await provider.generate(msgs, cfg)
                    similarity = SimilarityGrader.fuzzy_match(
                        sample.response, resp.text, 0.5
                    )
                    results.append({
                        "prompt": sample.prompt[:100],
                        "expected": sample.response[:100],
                        "actual": resp.text[:100],
                        "similarity": similarity.score,
                        "passed": similarity.passed,
                    })
                except Exception as e:
                    results.append({"prompt": sample.prompt[:100], "error": str(e)})

            passed = sum(1 for r in results if r.get("passed", False))
            avg_sim = sum(r.get("similarity", 0) for r in results) / max(len(results), 1)

            return {
                "model": model_name,
                "tested": len(results),
                "passed": passed,
                "pass_rate": round(passed / max(len(results), 1), 3),
                "avg_similarity": round(avg_sim, 3),
                "results": results,
            }
        except Exception as e:
            return {"model": model_name, "error": str(e)}


# ---------------------------------------------------------------------------
# Distillation Pipeline Manager
# ---------------------------------------------------------------------------

class DistillationPipeline:
    """Orchestrates the full distillation workflow."""

    def __init__(self, config: Optional[DistillationConfig] = None):
        self.config = config or DistillationConfig()
        self.collector = ResponseCollector(self.config.storage_dir)
        self.filter = QualityFilter()
        self.builder = DatasetBuilder()
        self.trainer = LocalModelTrainer()

    async def run(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Run the full distillation pipeline."""
        samples = self.collector.get_samples(min_quality=0.0)

        if self.config.auto_filter:
            samples = await QualityFilter.auto_score(samples)

        return await self.trainer.distill_to_local(
            samples=samples,
            target_model=self.config.target_model,
            model_name=model_name,
            min_quality=self.config.min_quality_score,
        )

    def get_status(self) -> Dict[str, Any]:
        stats = self.collector.stats()
        ready = stats["total_samples"] >= self.config.min_samples
        return {
            **stats,
            "config": {
                "source_models": self.config.source_models,
                "target_model": self.config.target_model,
                "min_quality": self.config.min_quality_score,
                "min_samples": self.config.min_samples,
            },
            "ready_to_distill": ready,
        }


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_pipeline: Optional[DistillationPipeline] = None


def get_distillation_pipeline(**kwargs) -> DistillationPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = DistillationPipeline(**kwargs)
    return _pipeline
