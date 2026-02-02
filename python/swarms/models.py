"""
Data models for the swarm orchestration system.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class WorkerType(str, Enum):
    CLAUDE = "claude"
    OLLAMA = "ollama"
    GEMINI = "gemini"
    OPENCODE = "opencode"
    # Provider bridge — any of 30+ LLM providers (openai, anthropic, google, etc.)
    PROVIDER = "provider"


class WorkerMode(str, Enum):
    EXECUTE = "execute"
    TEACH = "teach"
    FIX = "fix"
    REVIEW = "review"


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PlanStatus(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    EXECUTING = "executing"
    REVIEW = "review"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class SwarmStep:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    description: str = ""
    worker_type: WorkerType = WorkerType.CLAUDE
    worker_mode: WorkerMode = WorkerMode.EXECUTE
    model: str = ""
    reason: str = ""
    prompt: str = ""
    depends_on: List[str] = field(default_factory=list)
    status: StepStatus = StepStatus.PENDING
    result: str = ""
    error: str = ""
    retries: int = 0
    max_retries: int = 3
    started_at: Optional[str] = None
    finished_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "worker_type": self.worker_type.value,
            "worker_mode": self.worker_mode.value,
            "model": self.model,
            "reason": self.reason,
            "prompt": self.prompt,
            "depends_on": self.depends_on,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "retries": self.retries,
            "max_retries": self.max_retries,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SwarmStep:
        return cls(
            id=data.get("id", uuid.uuid4().hex[:12]),
            description=data.get("description", ""),
            worker_type=WorkerType(data.get("worker_type", "claude")),
            worker_mode=WorkerMode(data.get("worker_mode", "execute")),
            model=data.get("model", ""),
            reason=data.get("reason", ""),
            prompt=data.get("prompt", ""),
            depends_on=data.get("depends_on", []),
            status=StepStatus(data.get("status", "pending")),
            result=data.get("result", ""),
            error=data.get("error", ""),
            retries=data.get("retries", 0),
            max_retries=data.get("max_retries", 3),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
        )


@dataclass
class SwarmPlan:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    task: str = ""
    priority: str = "medium"
    context: str = ""
    steps: List[SwarmStep] = field(default_factory=list)
    status: PlanStatus = PlanStatus.DRAFT
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task": self.task,
            "priority": self.priority,
            "context": self.context,
            "steps": [s.to_dict() for s in self.steps],
            "status": self.status.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SwarmPlan:
        return cls(
            id=data.get("id", uuid.uuid4().hex[:16]),
            task=data.get("task", ""),
            priority=data.get("priority", "medium"),
            context=data.get("context", ""),
            steps=[SwarmStep.from_dict(s) for s in data.get("steps", [])],
            status=PlanStatus(data.get("status", "draft")),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
            updated_at=data.get("updated_at", datetime.now(timezone.utc).isoformat()),
        )


@dataclass
class SwarmExecution:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    plan_id: str = ""
    plan: Optional[SwarmPlan] = None
    current_step_index: int = 0
    status: PlanStatus = PlanStatus.EXECUTING
    review_passes: int = 0
    fix_attempts: Dict[str, int] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None

    def add_log(self, level: str, message: str, step_id: str = ""):
        self.logs.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "step_id": step_id,
            "message": message,
        })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "plan_id": self.plan_id,
            "plan": self.plan.to_dict() if self.plan else None,
            "current_step_index": self.current_step_index,
            "status": self.status.value,
            "review_passes": self.review_passes,
            "fix_attempts": self.fix_attempts,
            "logs": self.logs,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SwarmExecution":
        plan_data = data.get("plan")
        plan = SwarmPlan.from_dict(plan_data) if plan_data else None
        return cls(
            id=data.get("id", uuid.uuid4().hex[:16]),
            plan_id=data.get("plan_id", ""),
            plan=plan,
            current_step_index=data.get("current_step_index", 0),
            status=PlanStatus(data.get("status", "completed")),
            review_passes=data.get("review_passes", 0),
            fix_attempts=data.get("fix_attempts", {}),
            logs=data.get("logs", []),
            started_at=data.get("started_at", datetime.now(timezone.utc).isoformat()),
            finished_at=data.get("finished_at"),
        )
