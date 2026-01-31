"""
Workflow Queue - Async queue-based workflow execution.

Supports asyncio.Queue for local processing and optional
Redis backend for distributed workloads.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionWorkflowQueue")


@dataclass
class QueueItem:
    """An item in the workflow queue."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    workflow_id: str = ""
    context: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0  # Higher = processed first
    status: str = "queued"  # queued, processing, completed, failed
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    result: Optional[Dict] = None
    error: Optional[str] = None


class WorkflowQueue:
    """
    Queue-based workflow execution manager.

    Provides ordered, priority-based execution with
    concurrency control and retry logic.
    """

    def __init__(
        self,
        max_concurrent: int = 3,
        backend: str = "asyncio",  # "asyncio" or "redis"
        redis_url: str = "redis://localhost:6379",
    ):
        self.max_concurrent = max_concurrent
        self.backend = backend
        self.redis_url = redis_url
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._items: Dict[str, QueueItem] = {}
        self._running = False
        self._workers: List[asyncio.Task] = []
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def enqueue(
        self,
        workflow_id: str,
        context: Dict[str, Any] = None,
        priority: int = 0,
    ) -> QueueItem:
        """Add a workflow execution to the queue."""
        item = QueueItem(
            workflow_id=workflow_id,
            context=context or {},
            priority=priority,
        )
        self._items[item.id] = item

        # Priority queue uses negative priority (higher = first)
        await self._queue.put((-priority, item.id))
        logger.debug(f"Enqueued workflow {workflow_id} (item={item.id}, priority={priority})")
        return item

    async def start_workers(self):
        """Start queue worker tasks."""
        if self._running:
            return
        self._running = True
        for i in range(self.max_concurrent):
            task = asyncio.create_task(self._worker(i))
            self._workers.append(task)
        logger.info(f"Started {self.max_concurrent} queue workers")

    async def stop_workers(self):
        """Stop all queue workers."""
        self._running = False
        for worker in self._workers:
            worker.cancel()
        self._workers.clear()

    async def _worker(self, worker_id: int):
        """Worker that processes queue items."""
        while self._running:
            try:
                priority, item_id = await asyncio.wait_for(
                    self._queue.get(), timeout=5.0
                )
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            item = self._items.get(item_id)
            if not item:
                continue

            async with self._semaphore:
                item.status = "processing"
                item.started_at = datetime.now(timezone.utc).isoformat()

                try:
                    from python.workflows.engine import get_workflow_engine
                    engine = get_workflow_engine()
                    execution = await engine.execute(item.workflow_id, item.context)
                    item.status = "completed" if execution.status == "completed" else "failed"
                    item.result = {
                        "execution_id": execution.id,
                        "status": execution.status,
                    }
                    if execution.error:
                        item.error = execution.error
                except Exception as e:
                    item.status = "failed"
                    item.error = str(e)
                    logger.error(f"Queue worker {worker_id} error: {e}")

                item.finished_at = datetime.now(timezone.utc).isoformat()

    def get_item(self, item_id: str) -> Optional[QueueItem]:
        return self._items.get(item_id)

    def list_items(self, status: Optional[str] = None, limit: int = 50) -> List[Dict]:
        items = list(self._items.values())
        if status:
            items = [i for i in items if i.status == status]
        items.sort(key=lambda i: i.created_at, reverse=True)
        return [
            {
                "id": i.id,
                "workflow_id": i.workflow_id,
                "status": i.status,
                "priority": i.priority,
                "created_at": i.created_at,
                "error": i.error,
            }
            for i in items[:limit]
        ]

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def is_running(self) -> bool:
        return self._running


# Singleton
_queue: Optional[WorkflowQueue] = None


def get_workflow_queue(**kwargs) -> WorkflowQueue:
    global _queue
    if _queue is None:
        _queue = WorkflowQueue(**kwargs)
    return _queue
