"""
Execution Modes for Fusion Swarms.

Controls how the agent processes requests:
- Plan Mode: Think step-by-step before acting
- Reasoning Effort: Control depth of analysis
- Artifacts: Generate structured output artifacts

Optimized with:
- Parallel step execution for independent steps
- Per-step timeout enforcement via asyncio.wait_for
- Step retry with exponential backoff
- Conditional/optional steps that can be skipped on failure
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime, timezone

from python.helpers.circuit_breaker import retry_with_backoff, get_circuit_breaker

logger = logging.getLogger("FusionModes")


class ExecutionModeType(Enum):
    """Distinct execution mode types."""
    PLANNING = "planning"
    FAST = "fast"
    INTERACTIVE = "interactive"
    AUTONOMOUS = "autonomous"


class ReasoningEffort(Enum):
    """Reasoning effort levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    MAX = "max"


class ReviewPolicy(Enum):
    """Auto-review trigger policies."""
    NEVER = "never"
    ON_ERROR = "on_error"
    ON_CHANGE = "on_change"
    ALWAYS = "always"


@dataclass
class TimeoutConfig:
    """Per-tool and per-mode timeout configuration."""
    default_timeout_ms: int = 120000
    tool_timeouts: Dict[str, int] = field(default_factory=lambda: {
        "bash": 120000,
        "file_read": 10000,
        "file_write": 10000,
        "file_edit": 10000,
        "glob": 15000,
        "grep_content": 30000,
        "browser": 60000,
        "deploy": 300000,
        "verify": 180000,
    })
    mode_timeouts: Dict[str, int] = field(default_factory=lambda: {
        "planning": 300000,
        "fast": 60000,
        "interactive": 120000,
        "autonomous": 600000,
    })

    def get_timeout(self, tool: str = "", mode: str = "") -> int:
        """Get the applicable timeout for a tool+mode combination."""
        tool_timeout = self.tool_timeouts.get(tool, self.default_timeout_ms)
        mode_timeout = self.mode_timeouts.get(mode, self.default_timeout_ms)
        return max(tool_timeout, mode_timeout)


@dataclass
class PlanStep:
    """A step in an execution plan."""
    id: int
    description: str
    status: str = "pending"  # pending, in_progress, completed, skipped, failed, timeout
    tool: Optional[str] = None
    args: Dict[str, Any] = field(default_factory=dict)
    result: Optional[str] = None
    dependencies: List[int] = field(default_factory=list)
    # Resilience options
    required: bool = True       # If False, failure doesn't fail the plan
    max_retries: int = 0        # Number of retries on failure
    retry_delay_s: float = 1.0  # Base delay between retries
    timeout_ms: int = 0         # Per-step timeout (0 = use global config)


@dataclass
class ExecutionPlan:
    """A structured execution plan."""
    title: str
    steps: List[PlanStep] = field(default_factory=list)
    status: str = "draft"  # draft, approved, executing, completed, failed
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def add_step(
        self, description: str, tool: str = None, args: Dict = None,
        deps: List[int] = None, required: bool = True,
        max_retries: int = 0, timeout_ms: int = 0,
    ) -> PlanStep:
        step = PlanStep(
            id=len(self.steps) + 1,
            description=description,
            tool=tool,
            args=args or {},
            dependencies=deps or [],
            required=required,
            max_retries=max_retries,
            timeout_ms=timeout_ms,
        )
        self.steps.append(step)
        return step

    def get_next(self) -> Optional[PlanStep]:
        """Get next executable step (all dependencies met)."""
        completed = {s.id for s in self.steps if s.status in ("completed", "skipped")}
        for step in self.steps:
            if step.status == "pending":
                if all(d in completed for d in step.dependencies):
                    return step
        return None

    def get_ready_steps(self) -> List[PlanStep]:
        """Get ALL steps whose dependencies are met (for parallel execution)."""
        completed = {s.id for s in self.steps if s.status in ("completed", "skipped")}
        failed_required = {s.id for s in self.steps if s.status == "failed" and s.required}
        ready = []
        for step in self.steps:
            if step.status != "pending":
                continue
            # If any required dependency failed, skip this step
            if any(d in failed_required for d in step.dependencies):
                step.status = "skipped"
                step.result = "Dependency failed"
                continue
            if all(d in completed for d in step.dependencies):
                ready.append(step)
        return ready

    def to_text(self) -> str:
        lines = [f"## Plan: {self.title}\n"]
        for step in self.steps:
            icon = {
                "pending": "\u25cb", "in_progress": "\u25c9", "completed": "\u25cf",
                "failed": "\u2715", "skipped": "\u25cc", "timeout": "\u29d6",
            }
            lines.append(f"{icon.get(step.status, '?')} Step {step.id}: {step.description}")
            if step.tool:
                lines.append(f"    Tool: {step.tool}")
            if step.result:
                lines.append(f"    Result: {step.result[:100]}")
        return "\n".join(lines)


@dataclass
class Artifact:
    """A structured output artifact."""
    id: str
    type: str
    title: str
    content: str
    language: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "content": self.content,
            "language": self.language,
            "metadata": self.metadata,
        }


class PlanMode:
    """
    Plan mode execution engine.

    Creates structured plans before execution. Executes independent
    steps in parallel, enforces per-step timeouts, and retries
    failed steps with exponential backoff.
    """

    def __init__(self):
        self.current_plan: Optional[ExecutionPlan] = None
        self.plans: List[ExecutionPlan] = []
        self._timeout_config = TimeoutConfig()

    def create_plan(self, title: str) -> ExecutionPlan:
        """Create a new execution plan."""
        plan = ExecutionPlan(title=title)
        self.plans.append(plan)
        self.current_plan = plan
        return plan

    async def execute_plan(self, plan: Optional[ExecutionPlan] = None) -> ExecutionPlan:
        """
        Execute a plan with parallel step execution.

        Independent steps (no unmet dependencies) run concurrently.
        Failed optional steps are skipped; failed required steps stop the plan.
        """
        plan = plan or self.current_plan
        if not plan:
            raise ValueError("No plan to execute")

        plan.status = "executing"

        while True:
            ready = plan.get_ready_steps()
            if not ready:
                break

            # Execute all ready steps in parallel
            if len(ready) == 1:
                await self._execute_step_with_retry(ready[0])
            else:
                tasks = [self._execute_step_with_retry(step) for step in ready]
                await asyncio.gather(*tasks, return_exceptions=True)

            # Check for required failures
            for step in ready:
                if step.status == "failed" and step.required:
                    plan.status = "failed"
                    return plan

        # Check final status
        if all(s.status in ("completed", "skipped") for s in plan.steps):
            plan.status = "completed"
        elif any(s.status == "failed" and s.required for s in plan.steps):
            plan.status = "failed"
        else:
            plan.status = "completed"

        return plan

    async def _execute_step_with_retry(self, step: PlanStep):
        """Execute a step with timeout enforcement and retry."""
        step.status = "in_progress"

        # Determine timeout
        timeout_ms = step.timeout_ms
        if not timeout_ms and step.tool:
            timeout_ms = self._timeout_config.get_timeout(
                step.tool, get_execution_mode().value
            )
        if not timeout_ms:
            timeout_ms = self._timeout_config.default_timeout_ms
        timeout_s = timeout_ms / 1000

        for attempt in range(step.max_retries + 1):
            try:
                if step.tool:
                    result = await asyncio.wait_for(
                        self._execute_step(step),
                        timeout=timeout_s,
                    )
                    step.result = str(result)[:500]
                    step.status = "completed"
                    return
                else:
                    step.status = "completed"
                    step.result = "Manual step - marked complete"
                    return

            except asyncio.TimeoutError:
                if attempt < step.max_retries:
                    delay = step.retry_delay_s * (2 ** attempt)
                    logger.warning(
                        f"Step {step.id} timeout, retrying in {delay:.1f}s "
                        f"(attempt {attempt + 1}/{step.max_retries + 1})"
                    )
                    await asyncio.sleep(delay)
                else:
                    step.status = "timeout"
                    step.result = f"Timed out after {timeout_s}s"
                    if not step.required:
                        step.status = "skipped"
                        step.result = f"Optional step timed out after {timeout_s}s"

            except Exception as e:
                if attempt < step.max_retries:
                    delay = step.retry_delay_s * (2 ** attempt)
                    logger.warning(
                        f"Step {step.id} failed ({e}), retrying in {delay:.1f}s "
                        f"(attempt {attempt + 1}/{step.max_retries + 1})"
                    )
                    await asyncio.sleep(delay)
                else:
                    step.status = "failed"
                    step.result = str(e)
                    if not step.required:
                        step.status = "skipped"
                        step.result = f"Optional step failed: {e}"

    async def _execute_step(self, step: PlanStep) -> str:
        """Execute a single plan step."""
        from python.helpers.rust_bridge import get_bridge
        bridge = get_bridge()
        if not bridge.is_connected:
            await bridge.connect()

        method = getattr(bridge, step.tool, None)
        if method:
            result = await method(**step.args)
            return json.dumps(result, default=str)
        return f"Unknown tool: {step.tool}"


class ArtifactManager:
    """Manages structured output artifacts."""

    def __init__(self):
        self.artifacts: List[Artifact] = []

    def create(self, type: str, title: str, content: str,
               language: str = None, metadata: Dict = None) -> Artifact:
        import uuid
        artifact = Artifact(
            id=str(uuid.uuid4())[:8],
            type=type,
            title=title,
            content=content,
            language=language,
            metadata=metadata or {},
        )
        self.artifacts.append(artifact)
        return artifact

    def get(self, artifact_id: str) -> Optional[Artifact]:
        for a in self.artifacts:
            if a.id == artifact_id:
                return a
        return None

    def list_artifacts(self, type: Optional[str] = None) -> List[Dict]:
        arts = self.artifacts
        if type:
            arts = [a for a in arts if a.type == type]
        return [a.to_dict() for a in arts]


# Global instances
_plan_mode = PlanMode()
_artifact_manager = ArtifactManager()
_reasoning_effort = ReasoningEffort.MEDIUM
_execution_mode = ExecutionModeType.FAST
_review_policy = ReviewPolicy.ON_ERROR
_timeout_config = TimeoutConfig()


def get_plan_mode() -> PlanMode:
    return _plan_mode


def get_artifact_manager() -> ArtifactManager:
    return _artifact_manager


def get_reasoning_effort() -> ReasoningEffort:
    return _reasoning_effort


def set_reasoning_effort(level: ReasoningEffort):
    global _reasoning_effort
    _reasoning_effort = level


def get_execution_mode() -> ExecutionModeType:
    return _execution_mode


def set_execution_mode(mode: ExecutionModeType):
    global _execution_mode
    _execution_mode = mode


def get_review_policy() -> ReviewPolicy:
    return _review_policy


def set_review_policy(policy: ReviewPolicy):
    global _review_policy
    _review_policy = policy


def get_timeout_config() -> TimeoutConfig:
    return _timeout_config


def set_timeout_config(config: TimeoutConfig):
    global _timeout_config
    _timeout_config = config
