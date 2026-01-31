"""
Fine-Tuning Manager — FT-001 through FT-008.

Provider-agnostic fine-tuning with training data validation,
job management, hyperparameters, checkpoints, metrics,
model registry, Ollama Modelfile building, and data generation.
"""

import asyncio
import json
import logging
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionTraining")


# ---------------------------------------------------------------------------
# Enums & Config
# ---------------------------------------------------------------------------

class JobStatus(Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TrainingProvider(Enum):
    OPENAI = "openai"
    OLLAMA = "ollama"
    LOCAL = "local"


@dataclass
class HyperParams:
    """Fine-tuning hyperparameters (FT-003)."""
    learning_rate: Optional[float] = None       # Provider default if None
    n_epochs: int = 3
    batch_size: int = 1
    warmup_steps: int = 0
    weight_decay: float = 0.0
    lr_scheduler: str = "cosine"                # cosine, linear, constant
    seed: Optional[int] = None
    lora_rank: Optional[int] = None             # For LoRA fine-tuning


@dataclass
class TrainingMetrics:
    """Validation metrics from training (FT-005)."""
    step: int = 0
    epoch: float = 0.0
    training_loss: float = 0.0
    validation_loss: Optional[float] = None
    token_accuracy: Optional[float] = None
    learning_rate: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Checkpoint:
    """Training checkpoint (FT-004)."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:10])
    job_id: str = ""
    step: int = 0
    epoch: float = 0.0
    metrics: TrainingMetrics = field(default_factory=TrainingMetrics)
    path: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class FineTuneJob:
    """A fine-tuning job."""
    id: str = field(default_factory=lambda: f"ftjob_{uuid.uuid4().hex[:10]}")
    status: JobStatus = JobStatus.PENDING
    provider: TrainingProvider = TrainingProvider.OPENAI
    base_model: str = ""
    training_file: str = ""
    validation_file: Optional[str] = None
    hyperparams: HyperParams = field(default_factory=HyperParams)
    result_model: Optional[str] = None
    checkpoints: List[Checkpoint] = field(default_factory=list)
    metrics_history: List[TrainingMetrics] = field(default_factory=list)
    error: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    provider_job_id: Optional[str] = None  # Provider's external job ID
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RegisteredModel:
    """A registered fine-tuned model (FT-006)."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:10])
    name: str = ""
    base_model: str = ""
    provider: str = ""
    model_id: str = ""           # Provider-specific model identifier
    version: int = 1
    active: bool = True
    job_id: str = ""
    metrics: Optional[TrainingMetrics] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# FT-001: Training Data Validator
# ---------------------------------------------------------------------------

class TrainingDataValidator:
    """Validate JSONL training files for fine-tuning."""

    @staticmethod
    def validate_jsonl(path: str) -> Dict[str, Any]:
        """Validate a JSONL training file and return diagnostics."""
        errors = []
        warnings = []
        stats = {"total_lines": 0, "valid_lines": 0, "total_tokens_approx": 0}

        with open(path, "r") as f:
            for line_num, line in enumerate(f, 1):
                stats["total_lines"] += 1
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"Line {line_num}: Invalid JSON — {e}")
                    continue

                # Check structure
                messages = data.get("messages", [])
                if not messages:
                    errors.append(f"Line {line_num}: Missing 'messages' array")
                    continue

                roles = [m.get("role", "") for m in messages]
                if "assistant" not in roles:
                    errors.append(f"Line {line_num}: No 'assistant' message found")
                    continue

                for i, msg in enumerate(messages):
                    role = msg.get("role", "")
                    if role not in ("system", "user", "assistant", "tool"):
                        errors.append(f"Line {line_num}, message {i}: Invalid role '{role}'")
                    content = msg.get("content", "")
                    if not content and role != "tool":
                        warnings.append(f"Line {line_num}, message {i}: Empty content")

                # Estimate tokens
                total_content = " ".join(m.get("content", "") for m in messages)
                stats["total_tokens_approx"] += int(len(total_content.split()) * 1.3)
                stats["valid_lines"] += 1

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "stats": stats,
        }

    @staticmethod
    def validate_format(data: List[Dict], format: str = "chat") -> Dict[str, Any]:
        """Validate in-memory training data."""
        errors = []
        for i, example in enumerate(data):
            if format == "chat":
                if "messages" not in example:
                    errors.append(f"Example {i}: Missing 'messages'")
            elif format == "completion":
                if "prompt" not in example or "completion" not in example:
                    errors.append(f"Example {i}: Missing 'prompt' or 'completion'")
        return {"valid": len(errors) == 0, "errors": errors, "count": len(data)}


# ---------------------------------------------------------------------------
# FT-007: Ollama Modelfile Builder
# ---------------------------------------------------------------------------

class ModelfileBuilder:
    """Generate Ollama Modelfiles from base model + customization."""

    @staticmethod
    def build(base_model: str, system_prompt: str = "",
              temperature: float = 0.7, context_length: int = 4096,
              stop_tokens: Optional[List[str]] = None,
              template: str = "",
              adapter_path: Optional[str] = None) -> str:
        """Generate a Modelfile string."""
        lines = [f"FROM {base_model}"]

        if adapter_path:
            lines.append(f"ADAPTER {adapter_path}")

        if system_prompt:
            lines.append(f'SYSTEM """{system_prompt}"""')

        if template:
            lines.append(f'TEMPLATE """{template}"""')

        lines.append(f"PARAMETER temperature {temperature}")
        lines.append(f"PARAMETER num_ctx {context_length}")

        if stop_tokens:
            for token in stop_tokens:
                lines.append(f'PARAMETER stop "{token}"')

        return "\n".join(lines)

    @staticmethod
    def save(modelfile_content: str, path: str):
        """Save a Modelfile to disk."""
        with open(path, "w") as f:
            f.write(modelfile_content)

    @staticmethod
    async def create_model(name: str, modelfile_content: str) -> Dict[str, Any]:
        """Create an Ollama model from a Modelfile."""
        try:
            import aiohttp
            base_url = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{base_url}/api/create",
                    json={"name": name, "modelfile": modelfile_content},
                    timeout=aiohttp.ClientTimeout(total=600),
                ) as resp:
                    result = await resp.json()
                    return {"success": resp.status == 200, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}


# ---------------------------------------------------------------------------
# FT-008: Training Data Generator
# ---------------------------------------------------------------------------

class TrainingDataGenerator:
    """Generate training data from conversations and examples."""

    @staticmethod
    def from_conversations(conversations: List[List[Dict[str, str]]],
                           system_prompt: str = "") -> List[Dict]:
        """Convert conversation logs into training examples."""
        examples = []
        for conv in conversations:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.extend(conv)
            if any(m.get("role") == "assistant" for m in messages):
                examples.append({"messages": messages})
        return examples

    @staticmethod
    def from_qa_pairs(pairs: List[Dict[str, str]],
                      system_prompt: str = "") -> List[Dict]:
        """Convert Q&A pairs into training examples."""
        examples = []
        for pair in pairs:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": pair.get("question", "")})
            messages.append({"role": "assistant", "content": pair.get("answer", "")})
            examples.append({"messages": messages})
        return examples

    @staticmethod
    def save_jsonl(examples: List[Dict], path: str):
        """Save training examples as JSONL."""
        with open(path, "w") as f:
            for example in examples:
                f.write(json.dumps(example) + "\n")

    @staticmethod
    async def generate_synthetic(
        topic: str, count: int = 10, style: str = "qa"
    ) -> List[Dict]:
        """Use an LLM to generate synthetic training data."""
        try:
            from python.providers.failover import get_provider_manager
            from python.providers.base import GenerationConfig, UnifiedMessage

            pm = get_provider_manager()
            prompt = (
                f"Generate {count} diverse {style} training examples about: {topic}\n\n"
                f"Output as JSON array. Each example should have 'messages' array with "
                f"'user' and 'assistant' messages.\n\nJSON:"
            )
            msgs = [UnifiedMessage(role="user", content=prompt)]
            cfg = GenerationConfig(max_tokens=2000, temperature=0.9)
            resp = await pm.generate(msgs, cfg)

            # Parse JSON from response
            text = resp.text.strip()
            # Find JSON array
            match = re.search(r"\[.*\]", text, re.DOTALL)
            if match:
                return json.loads(match.group())
            return []
        except Exception as e:
            logger.error(f"Synthetic data generation failed: {e}")
            return []


# ---------------------------------------------------------------------------
# Main Fine-Tune Manager
# ---------------------------------------------------------------------------

class FineTuneManager:
    """
    Provider-agnostic fine-tuning job manager.

    Supports OpenAI fine-tuning API and Ollama model creation.
    """

    def __init__(self):
        self._jobs: Dict[str, FineTuneJob] = {}
        self._models: Dict[str, RegisteredModel] = {}
        self._validator = TrainingDataValidator()
        self._modelfile_builder = ModelfileBuilder()

    # --- FT-002: Job Management ---

    async def create_job(
        self,
        training_file: str,
        base_model: str,
        provider: str = "auto",
        hyperparams: Optional[HyperParams] = None,
        validation_file: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> FineTuneJob:
        """Create a new fine-tuning job."""
        # Validate training file first
        validation = self._validator.validate_jsonl(training_file)
        if not validation["valid"]:
            raise ValueError(f"Training data validation failed: {validation['errors'][:3]}")

        # Auto-detect provider
        if provider == "auto":
            provider = self._detect_provider(base_model)

        job = FineTuneJob(
            provider=TrainingProvider(provider),
            base_model=base_model,
            training_file=training_file,
            validation_file=validation_file,
            hyperparams=hyperparams or HyperParams(),
            metadata=metadata or {},
        )
        self._jobs[job.id] = job
        return job

    async def start_job(self, job_id: str) -> FineTuneJob:
        """Start a fine-tuning job."""
        job = self._jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(timezone.utc).isoformat()

        if job.provider == TrainingProvider.OPENAI:
            await self._start_openai_job(job)
        elif job.provider == TrainingProvider.OLLAMA:
            await self._start_ollama_job(job)

        return job

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a running fine-tuning job."""
        job = self._jobs.get(job_id)
        if not job or job.status not in (JobStatus.PENDING, JobStatus.RUNNING):
            return False

        if job.provider == TrainingProvider.OPENAI and job.provider_job_id:
            try:
                from openai import AsyncOpenAI
                client = AsyncOpenAI()
                await client.fine_tuning.jobs.cancel(job.provider_job_id)
            except Exception as e:
                logger.error(f"Failed to cancel OpenAI job: {e}")

        job.status = JobStatus.CANCELLED
        return True

    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current job status, refreshing from provider if running."""
        job = self._jobs.get(job_id)
        if not job:
            return None

        # Refresh from provider
        if job.status == JobStatus.RUNNING and job.provider == TrainingProvider.OPENAI:
            await self._refresh_openai_job(job)

        return {
            "id": job.id,
            "status": job.status.value,
            "provider": job.provider.value,
            "base_model": job.base_model,
            "result_model": job.result_model,
            "created_at": job.created_at,
            "started_at": job.started_at,
            "completed_at": job.completed_at,
            "metrics": [
                {"step": m.step, "loss": m.training_loss, "val_loss": m.validation_loss}
                for m in job.metrics_history[-10:]
            ],
            "checkpoints": len(job.checkpoints),
            "error": job.error,
        }

    def list_jobs(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all fine-tuning jobs."""
        jobs = []
        for job in self._jobs.values():
            if status and job.status.value != status:
                continue
            jobs.append({
                "id": job.id, "status": job.status.value,
                "base_model": job.base_model, "provider": job.provider.value,
                "result_model": job.result_model, "created_at": job.created_at,
            })
        return jobs

    # --- FT-004: Checkpoints ---

    def get_checkpoints(self, job_id: str) -> List[Dict[str, Any]]:
        job = self._jobs.get(job_id)
        if not job:
            return []
        return [
            {"id": cp.id, "step": cp.step, "epoch": cp.epoch,
             "loss": cp.metrics.training_loss, "created_at": cp.created_at}
            for cp in job.checkpoints
        ]

    # --- FT-005: Metrics ---

    def get_metrics(self, job_id: str) -> List[Dict[str, Any]]:
        job = self._jobs.get(job_id)
        if not job:
            return []
        return [
            {"step": m.step, "epoch": m.epoch, "training_loss": m.training_loss,
             "validation_loss": m.validation_loss, "token_accuracy": m.token_accuracy,
             "learning_rate": m.learning_rate}
            for m in job.metrics_history
        ]

    # --- FT-006: Model Registry ---

    def register_model(self, name: str, model_id: str, base_model: str,
                       provider: str, job_id: str = "",
                       metadata: Optional[Dict] = None) -> RegisteredModel:
        """Register a fine-tuned model."""
        # Check for existing versions
        existing = [m for m in self._models.values() if m.name == name]
        version = max((m.version for m in existing), default=0) + 1

        model = RegisteredModel(
            name=name,
            base_model=base_model,
            provider=provider,
            model_id=model_id,
            version=version,
            job_id=job_id,
            metadata=metadata or {},
        )
        self._models[model.id] = model
        return model

    def get_active_model(self, name: str) -> Optional[RegisteredModel]:
        """Get the active version of a named model."""
        candidates = [m for m in self._models.values() if m.name == name and m.active]
        if not candidates:
            return None
        return max(candidates, key=lambda m: m.version)

    def set_active_model(self, model_id: str) -> bool:
        """Set a specific model version as active."""
        model = self._models.get(model_id)
        if not model:
            return False
        # Deactivate other versions with same name
        for m in self._models.values():
            if m.name == model.name:
                m.active = False
        model.active = True
        return True

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {"id": m.id, "name": m.name, "version": m.version,
             "active": m.active, "provider": m.provider,
             "model_id": m.model_id, "base_model": m.base_model}
            for m in self._models.values()
        ]

    # --- Provider implementations ---

    async def _start_openai_job(self, job: FineTuneJob):
        """Start an OpenAI fine-tuning job."""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI()

            # Upload training file
            with open(job.training_file, "rb") as f:
                file_obj = await client.files.create(file=f, purpose="fine-tune")

            kwargs: Dict[str, Any] = {
                "training_file": file_obj.id,
                "model": job.base_model,
            }

            hp = job.hyperparams
            hyperparameters = {}
            if hp.n_epochs:
                hyperparameters["n_epochs"] = hp.n_epochs
            if hp.learning_rate:
                hyperparameters["learning_rate_multiplier"] = hp.learning_rate
            if hp.batch_size:
                hyperparameters["batch_size"] = hp.batch_size
            if hyperparameters:
                kwargs["hyperparameters"] = hyperparameters

            if job.validation_file:
                with open(job.validation_file, "rb") as f:
                    val_obj = await client.files.create(file=f, purpose="fine-tune")
                kwargs["validation_file"] = val_obj.id

            result = await client.fine_tuning.jobs.create(**kwargs)
            job.provider_job_id = result.id
            logger.info(f"OpenAI fine-tune job created: {result.id}")

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            logger.error(f"OpenAI fine-tune job creation failed: {e}")

    async def _refresh_openai_job(self, job: FineTuneJob):
        """Refresh job status from OpenAI."""
        if not job.provider_job_id:
            return
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI()
            result = await client.fine_tuning.jobs.retrieve(job.provider_job_id)

            if result.status == "succeeded":
                job.status = JobStatus.SUCCEEDED
                job.result_model = result.fine_tuned_model
                job.completed_at = datetime.now(timezone.utc).isoformat()
            elif result.status == "failed":
                job.status = JobStatus.FAILED
                job.error = getattr(result, "error", {}).get("message", "Unknown error")
            elif result.status == "cancelled":
                job.status = JobStatus.CANCELLED

        except Exception as e:
            logger.warning(f"Failed to refresh OpenAI job status: {e}")

    async def _start_ollama_job(self, job: FineTuneJob):
        """Create an Ollama model using Modelfile approach."""
        try:
            # Read training data to extract system prompt
            with open(job.training_file, "r") as f:
                first_line = f.readline()
            example = json.loads(first_line)
            system_prompt = ""
            for msg in example.get("messages", []):
                if msg.get("role") == "system":
                    system_prompt = msg["content"]
                    break

            modelfile = ModelfileBuilder.build(
                base_model=job.base_model,
                system_prompt=system_prompt,
                temperature=0.7,
            )
            model_name = f"fusion-ft-{job.id}"
            result = await ModelfileBuilder.create_model(model_name, modelfile)

            if result.get("success"):
                job.status = JobStatus.SUCCEEDED
                job.result_model = model_name
            else:
                job.status = JobStatus.FAILED
                job.error = result.get("error", "Ollama model creation failed")

            job.completed_at = datetime.now(timezone.utc).isoformat()

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error = str(e)

    def _detect_provider(self, model: str) -> str:
        model_lower = model.lower()
        if any(k in model_lower for k in ("gpt", "ft:", "davinci", "babbage")):
            return "openai"
        if any(k in model_lower for k in ("llama", "mistral", "phi", "qwen", "gemma")):
            return "ollama"
        return "openai"


# ---------------------------------------------------------------------------
# REST API registration
# ---------------------------------------------------------------------------

def register_training_routes(app: Any):
    """Register training REST API routes."""
    from flask import jsonify, request

    @app.route("/training/v1/validate", methods=["POST"])
    def training_validate():
        data = request.get_json(force=True)
        path = data.get("file_path", "")
        if not path or not os.path.exists(path):
            return jsonify({"error": "File not found"}), 404
        result = TrainingDataValidator.validate_jsonl(path)
        return jsonify(result)

    @app.route("/training/v1/jobs", methods=["GET"])
    def training_list_jobs():
        mgr = get_finetune_manager()
        status = request.args.get("status")
        return jsonify({"jobs": mgr.list_jobs(status)})

    @app.route("/training/v1/jobs/<job_id>", methods=["GET"])
    async def training_job_status(job_id: str):
        mgr = get_finetune_manager()
        status = await mgr.get_job_status(job_id)
        if not status:
            return jsonify({"error": "Job not found"}), 404
        return jsonify(status)

    @app.route("/training/v1/models", methods=["GET"])
    def training_list_models():
        mgr = get_finetune_manager()
        return jsonify({"models": mgr.list_models()})

    @app.route("/training/v1/modelfile/build", methods=["POST"])
    def training_build_modelfile():
        data = request.get_json(force=True)
        content = ModelfileBuilder.build(
            base_model=data.get("base_model", "llama3.2"),
            system_prompt=data.get("system_prompt", ""),
            temperature=data.get("temperature", 0.7),
            context_length=data.get("context_length", 4096),
        )
        return jsonify({"modelfile": content})

    logger.info("Training V1 routes registered")


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_manager: Optional[FineTuneManager] = None


def get_finetune_manager() -> FineTuneManager:
    global _manager
    if _manager is None:
        _manager = FineTuneManager()
    return _manager
