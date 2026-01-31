"""
Batch Processing Engine — BATCH-001 through BATCH-007.

Provider-agnostic batch processing with JSONL queue, multi-endpoint
batching, progress tracking, result collection, cost optimization,
retry/error handling, and scheduling.
"""

import asyncio
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("FusionBatch")


# ---------------------------------------------------------------------------
# Enums & Config
# ---------------------------------------------------------------------------

class BatchStatus(Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class BatchEndpoint(Enum):
    """Supported batch endpoints (BATCH-002)."""
    CHAT_COMPLETIONS = "chat_completions"
    EMBEDDINGS = "embeddings"
    MODERATIONS = "moderations"
    IMAGE_GENERATION = "image_generation"
    TEXT_TO_SPEECH = "text_to_speech"


class RetryPolicy(Enum):
    NONE = "none"
    FIXED = "fixed"
    EXPONENTIAL = "exponential"


@dataclass
class BatchRequest:
    """A single request within a batch."""
    custom_id: str = ""
    endpoint: str = "chat_completions"
    body: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BatchRequestResult:
    """Result of a single batch request."""
    custom_id: str = ""
    status: str = "success"   # "success", "failed", "retrying"
    response: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    latency_ms: float = 0.0
    retries: int = 0
    cost_estimate: float = 0.0


@dataclass
class BatchConfig:
    """Configuration for a batch job."""
    batch_id: str = field(default_factory=lambda: f"batch_{uuid.uuid4().hex[:12]}")
    endpoint: BatchEndpoint = BatchEndpoint.CHAT_COMPLETIONS
    provider: str = ""            # Empty = auto-select cheapest
    model: str = ""
    max_concurrent: int = 10
    retry_policy: RetryPolicy = RetryPolicy.EXPONENTIAL
    max_retries: int = 3
    retry_delay_s: float = 1.0
    timeout_per_request_s: float = 60.0
    priority: int = 0             # Higher = processed first (BATCH-007)
    scheduled_at: Optional[str] = None  # ISO timestamp for scheduling
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BatchJob:
    """A batch job with all its state."""
    config: BatchConfig = field(default_factory=BatchConfig)
    status: BatchStatus = BatchStatus.PENDING
    requests: List[BatchRequest] = field(default_factory=list)
    results: List[BatchRequestResult] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    total_requests: int = 0
    completed_count: int = 0
    failed_count: int = 0
    total_cost: float = 0.0
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# BATCH-001: Batch Request Queue
# ---------------------------------------------------------------------------

class BatchQueue:
    """JSONL batch file reader/writer."""

    @staticmethod
    def read_jsonl(path: str) -> List[BatchRequest]:
        """Read batch requests from a JSONL file."""
        requests = []
        with open(path, "r") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    req = BatchRequest(
                        custom_id=data.get("custom_id", f"req_{line_num}"),
                        endpoint=data.get("endpoint", "chat_completions"),
                        body=data.get("body", {}),
                        metadata=data.get("metadata", {}),
                    )
                    requests.append(req)
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping invalid JSONL line {line_num}: {e}")
        return requests

    @staticmethod
    def write_jsonl(path: str, requests: List[BatchRequest]):
        """Write batch requests to a JSONL file."""
        with open(path, "w") as f:
            for req in requests:
                line = json.dumps({
                    "custom_id": req.custom_id,
                    "endpoint": req.endpoint,
                    "body": req.body,
                    "metadata": req.metadata,
                })
                f.write(line + "\n")

    @staticmethod
    def write_results_jsonl(path: str, results: List[BatchRequestResult]):
        """Write batch results to a JSONL file (BATCH-004)."""
        with open(path, "w") as f:
            for r in results:
                line = json.dumps({
                    "custom_id": r.custom_id,
                    "status": r.status,
                    "response": r.response,
                    "error": r.error,
                    "latency_ms": r.latency_ms,
                    "retries": r.retries,
                    "cost_estimate": r.cost_estimate,
                })
                f.write(line + "\n")


# ---------------------------------------------------------------------------
# BATCH-005: Cost Optimization
# ---------------------------------------------------------------------------

class BatchCostOptimizer:
    """Select cheapest provider for batch processing."""

    # Approximate cost per 1K tokens for batch operations
    BATCH_COSTS = {
        "openai": {"gpt-4.1-mini": 0.0002, "gpt-4.1-nano": 0.00005, "gpt-4o-mini": 0.00015},
        "anthropic": {"claude-haiku-3-5": 0.0008},
        "google": {"gemini-2.5-flash": 0.000075},
        "ollama": {"*": 0.0},  # Local = free
    }

    @staticmethod
    def select_cheapest(endpoint: BatchEndpoint, model_hint: str = "") -> Dict[str, str]:
        """Select the cheapest provider/model for the given endpoint."""
        if model_hint:
            # Infer provider from model name
            for provider, models in BatchCostOptimizer.BATCH_COSTS.items():
                for model_name in models:
                    if model_name in model_hint or model_hint in model_name:
                        return {"provider": provider, "model": model_hint}

        # Default cheapest by endpoint
        if endpoint == BatchEndpoint.EMBEDDINGS:
            return {"provider": "ollama", "model": "nomic-embed-text"}
        if endpoint == BatchEndpoint.MODERATIONS:
            return {"provider": "openai", "model": "omni-moderation-latest"}

        # For text: prefer local first, then cheapest cloud
        try:
            from python.providers.ollama_adapter import OllamaProvider
            return {"provider": "ollama", "model": ""}
        except ImportError:
            pass
        return {"provider": "openai", "model": "gpt-4.1-nano"}

    @staticmethod
    def estimate_batch_cost(requests: List[BatchRequest], model: str = "") -> float:
        """Estimate total cost for a batch."""
        total_tokens = 0
        for req in requests:
            body = req.body
            msgs = body.get("messages", [])
            for m in msgs:
                content = m.get("content", "")
                total_tokens += len(str(content).split()) * 1.3
            total_tokens += body.get("max_tokens", 100)

        base_model = model.split("-202")[0] if "-202" in model else model
        rate = 0.0002  # default
        for provider_costs in BatchCostOptimizer.BATCH_COSTS.values():
            if base_model in provider_costs:
                rate = provider_costs[base_model]
                break
        return round((total_tokens / 1000) * rate, 6)


# ---------------------------------------------------------------------------
# BATCH-006: Retry & Error Handling
# ---------------------------------------------------------------------------

class RetryHandler:
    """Configurable retry logic for failed batch items."""

    def __init__(self, policy: RetryPolicy, max_retries: int = 3, base_delay: float = 1.0):
        self.policy = policy
        self.max_retries = max_retries
        self.base_delay = base_delay

    def should_retry(self, attempt: int, error: Optional[str] = None) -> bool:
        if self.policy == RetryPolicy.NONE:
            return False
        if attempt >= self.max_retries:
            return False
        # Don't retry client errors (4xx equivalent)
        if error and any(k in error.lower() for k in ("invalid", "bad request", "unauthorized")):
            return False
        return True

    def get_delay(self, attempt: int) -> float:
        if self.policy == RetryPolicy.FIXED:
            return self.base_delay
        elif self.policy == RetryPolicy.EXPONENTIAL:
            return self.base_delay * (2 ** attempt)
        return 0.0


# ---------------------------------------------------------------------------
# Main Batch Engine
# ---------------------------------------------------------------------------

class BatchEngine:
    """
    Provider-agnostic batch processing engine.

    Supports JSONL batch files up to 50,000 requests,
    multi-endpoint batching, progress tracking, cost optimization,
    retry handling, and priority scheduling.
    """

    MAX_BATCH_SIZE = 50_000

    def __init__(self):
        self._jobs: Dict[str, BatchJob] = {}
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._running = False

    # --- BATCH-001: Submit batch ---

    async def submit(self, requests: List[BatchRequest], config: Optional[BatchConfig] = None) -> BatchJob:
        """Submit a batch of requests for processing."""
        if len(requests) > self.MAX_BATCH_SIZE:
            raise ValueError(f"Batch exceeds maximum size of {self.MAX_BATCH_SIZE}")

        cfg = config or BatchConfig()
        job = BatchJob(
            config=cfg,
            requests=requests,
            total_requests=len(requests),
        )
        self._jobs[cfg.batch_id] = job

        # BATCH-005: Auto-select cheapest provider if not specified
        if not cfg.provider:
            optimal = BatchCostOptimizer.select_cheapest(cfg.endpoint, cfg.model)
            cfg.provider = optimal["provider"]
            if not cfg.model:
                cfg.model = optimal["model"]

        # BATCH-007: Priority scheduling
        if cfg.scheduled_at:
            job.status = BatchStatus.PENDING
            logger.info(f"Batch {cfg.batch_id} scheduled for {cfg.scheduled_at}")
        else:
            await self._queue.put((-cfg.priority, cfg.batch_id))

        return job

    async def submit_jsonl(self, path: str, config: Optional[BatchConfig] = None) -> BatchJob:
        """Submit a batch from a JSONL file."""
        requests = BatchQueue.read_jsonl(path)
        return await self.submit(requests, config)

    # --- BATCH-003: Progress tracking ---

    def get_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get real-time status of a batch job."""
        job = self._jobs.get(batch_id)
        if not job:
            return None
        return {
            "batch_id": batch_id,
            "status": job.status.value,
            "total": job.total_requests,
            "completed": job.completed_count,
            "failed": job.failed_count,
            "progress": round(job.completed_count / max(job.total_requests, 1), 3),
            "cost": job.total_cost,
            "created_at": job.created_at,
            "started_at": job.started_at,
            "completed_at": job.completed_at,
            "error": job.error,
        }

    # --- BATCH-004: Result collection ---

    def get_results(self, batch_id: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieve results for a completed batch."""
        job = self._jobs.get(batch_id)
        if not job:
            return None
        return [
            {
                "custom_id": r.custom_id,
                "status": r.status,
                "response": r.response,
                "error": r.error,
                "latency_ms": r.latency_ms,
                "retries": r.retries,
            }
            for r in job.results
        ]

    def export_results(self, batch_id: str, path: str) -> bool:
        """Export batch results to JSONL file."""
        job = self._jobs.get(batch_id)
        if not job:
            return False
        BatchQueue.write_results_jsonl(path, job.results)
        return True

    # --- Core processing ---

    async def process_batch(self, batch_id: str):
        """Process all requests in a batch job."""
        job = self._jobs.get(batch_id)
        if not job:
            return

        job.status = BatchStatus.IN_PROGRESS
        job.started_at = datetime.now(timezone.utc).isoformat()

        retry_handler = RetryHandler(
            job.config.retry_policy,
            job.config.max_retries,
            job.config.retry_delay_s,
        )

        sem = asyncio.Semaphore(job.config.max_concurrent)

        async def process_one(req: BatchRequest) -> BatchRequestResult:
            async with sem:
                return await self._execute_request(req, job.config, retry_handler)

        tasks = [process_one(req) for req in job.requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                br = BatchRequestResult(
                    custom_id=job.requests[i].custom_id,
                    status="failed",
                    error=str(result),
                )
                job.results.append(br)
                job.failed_count += 1
            else:
                job.results.append(result)
                if result.status == "success":
                    job.completed_count += 1
                else:
                    job.failed_count += 1
                job.total_cost += result.cost_estimate

        job.completed_at = datetime.now(timezone.utc).isoformat()
        job.status = BatchStatus.COMPLETED if job.failed_count == 0 else BatchStatus.COMPLETED
        if job.completed_count == 0 and job.failed_count > 0:
            job.status = BatchStatus.FAILED

    async def _execute_request(
        self, req: BatchRequest, config: BatchConfig, retry_handler: RetryHandler
    ) -> BatchRequestResult:
        """Execute a single batch request with retry."""
        attempt = 0
        last_error = None

        while True:
            try:
                start = time.time()
                response = await self._dispatch(req, config)
                latency = (time.time() - start) * 1000
                return BatchRequestResult(
                    custom_id=req.custom_id,
                    status="success",
                    response=response,
                    latency_ms=latency,
                    retries=attempt,
                )
            except Exception as e:
                last_error = str(e)
                attempt += 1
                if retry_handler.should_retry(attempt, last_error):
                    delay = retry_handler.get_delay(attempt)
                    logger.warning(f"Batch request {req.custom_id} retry {attempt} in {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    return BatchRequestResult(
                        custom_id=req.custom_id,
                        status="failed",
                        error=last_error,
                        retries=attempt,
                    )

    async def _dispatch(self, req: BatchRequest, config: BatchConfig) -> Dict[str, Any]:
        """Dispatch a single request to the appropriate provider."""
        endpoint = req.endpoint or config.endpoint.value

        if endpoint == "chat_completions":
            return await self._dispatch_chat(req, config)
        elif endpoint == "embeddings":
            return await self._dispatch_embeddings(req, config)
        elif endpoint == "moderations":
            return await self._dispatch_moderations(req, config)
        elif endpoint == "image_generation":
            return await self._dispatch_image(req, config)
        else:
            return await self._dispatch_chat(req, config)

    async def _dispatch_chat(self, req: BatchRequest, config: BatchConfig) -> Dict[str, Any]:
        """Dispatch a chat completion request."""
        try:
            from python.providers.failover import get_provider_manager
            from python.providers.base import GenerationConfig, UnifiedMessage

            pm = get_provider_manager()
            body = req.body
            msgs = [
                UnifiedMessage(role=m.get("role", "user"), content=m.get("content", ""))
                for m in body.get("messages", [])
            ]
            cfg = GenerationConfig(
                model=body.get("model", config.model),
                temperature=body.get("temperature", 0.7),
                max_tokens=body.get("max_tokens", 500),
            )
            resp = await pm.generate(msgs, cfg)
            return {
                "text": resp.text,
                "model": resp.model,
                "provider": resp.provider,
                "usage": resp.usage,
            }
        except Exception as e:
            raise RuntimeError(f"Chat dispatch failed: {e}")

    async def _dispatch_embeddings(self, req: BatchRequest, config: BatchConfig) -> Dict[str, Any]:
        """Dispatch an embedding request."""
        body = req.body
        text = body.get("input", "")
        return {"embedding": [], "model": config.model, "note": "embedding_placeholder"}

    async def _dispatch_moderations(self, req: BatchRequest, config: BatchConfig) -> Dict[str, Any]:
        """Dispatch a moderation request."""
        try:
            from python.security.moderation import get_moderation_pipeline
            pipeline = get_moderation_pipeline()
            text = req.body.get("input", "")
            result = await pipeline.moderate_input(text)
            return {
                "flagged": result.flagged,
                "categories": result.categories,
                "action": result.action.value,
            }
        except Exception as e:
            raise RuntimeError(f"Moderation dispatch failed: {e}")

    async def _dispatch_image(self, req: BatchRequest, config: BatchConfig) -> Dict[str, Any]:
        """Dispatch an image generation request."""
        try:
            from python.tools.image_generation import get_image_engine, ImageGenConfig
            engine = get_image_engine()
            body = req.body
            img_config = ImageGenConfig(
                prompt=body.get("prompt", ""),
                model=body.get("model", config.model),
                width=body.get("width", 1024),
                height=body.get("height", 1024),
            )
            images = await engine.text_to_image(img_config)
            return {
                "images": [{"id": img.id, "url": img.url, "has_data": bool(img.data)} for img in images]
            }
        except Exception as e:
            raise RuntimeError(f"Image dispatch failed: {e}")

    # --- BATCH-007: Scheduling ---

    async def run_scheduler(self):
        """Background loop that processes queued and scheduled batches."""
        self._running = True
        while self._running:
            # Check scheduled jobs
            now = datetime.now(timezone.utc).isoformat()
            for batch_id, job in list(self._jobs.items()):
                if job.status == BatchStatus.PENDING and job.config.scheduled_at:
                    if job.config.scheduled_at <= now:
                        await self._queue.put((-job.config.priority, batch_id))
                        job.config.scheduled_at = None

            # Process queue
            try:
                priority, batch_id = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                await self.process_batch(batch_id)
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                logger.error(f"Batch scheduler error: {e}")

    def stop_scheduler(self):
        self._running = False

    # --- Job management ---

    def cancel(self, batch_id: str) -> bool:
        job = self._jobs.get(batch_id)
        if job and job.status in (BatchStatus.PENDING, BatchStatus.IN_PROGRESS):
            job.status = BatchStatus.CANCELLED
            return True
        return False

    def list_jobs(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        jobs = []
        for batch_id, job in self._jobs.items():
            if status and job.status.value != status:
                continue
            jobs.append(self.get_status(batch_id))
        return [j for j in jobs if j]

    def delete_job(self, batch_id: str) -> bool:
        if batch_id in self._jobs:
            del self._jobs[batch_id]
            return True
        return False


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_engine: Optional[BatchEngine] = None


def get_batch_engine() -> BatchEngine:
    global _engine
    if _engine is None:
        _engine = BatchEngine()
    return _engine
