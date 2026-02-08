"""
Swarm Executor — Runs plan steps in dependency order with worker dispatch.

Supports per-execution timeouts and external cancellation.
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

from python.swarms.config import EXECUTION_TIMEOUT
from python.swarms.models import (
    PlanStatus,
    StepStatus,
    SwarmExecution,
    SwarmPlan,
    SwarmStep,
    WorkerType,
)
from python.swarms.storage import SwarmStorage
from python.swarms.workers.claude_worker import ClaudeWorker
from python.swarms.workers.gemini_worker import GeminiWorker
from python.swarms.workers.ollama_worker import OllamaWorker
from python.swarms.workers.opencode_worker import OpenCodeWorker
from python.swarms.workers.provider_worker import ProviderWorker
from python.helpers.swarm_activity_log import log_swarm_event

logger = logging.getLogger("Swarm.Executor")


class SwarmExecutor:
    """Executes swarm plans step by step."""

    def __init__(self, on_update: Optional[Callable] = None):
        self._workers = {
            WorkerType.CLAUDE: ClaudeWorker(),
            WorkerType.OLLAMA: OllamaWorker(),
            WorkerType.GEMINI: GeminiWorker(),
            WorkerType.OPENCODE: OpenCodeWorker(),
            WorkerType.PROVIDER: ProviderWorker(),
        }
        self._storage = SwarmStorage.get_instance()
        self._on_update = on_update  # callback for SocketIO events

    async def execute_plan(self, plan: SwarmPlan) -> SwarmExecution:
        """Execute all steps in a plan, respecting dependencies and timeouts."""
        execution = SwarmExecution(
            plan_id=plan.id,
            plan=plan,
        )
        log_swarm_event(f"plan_start plan_id={plan.id} steps={len(plan.steps)} priority={plan.priority}")
        plan.status = PlanStatus.EXECUTING
        self._storage.save_plan(plan)
        self._storage.save_execution(execution)
        self._emit_update(execution)

        execution.add_log("info", f"Starting execution of plan {plan.id}: {plan.task[:80]}")

        deadline = (time.monotonic() + EXECUTION_TIMEOUT) if EXECUTION_TIMEOUT > 0 else None

        # Build context accumulator
        step_results: Dict[str, str] = {}

        for i, step in enumerate(plan.steps):
            execution.current_step_index = i

            # Check for external cancellation
            if execution.status == PlanStatus.CANCELLED:
                self._cancel_remaining(plan.steps[i:], execution)
                break

            # Check execution-level timeout
            if deadline and time.monotonic() > deadline:
                execution.add_log("error", f"Execution timed out after {EXECUTION_TIMEOUT}s")
                self._cancel_remaining(plan.steps[i:], execution)
                execution.status = PlanStatus.FAILED
                break

            # Check dependencies
            if not self._deps_met(step, plan.steps):
                step.status = StepStatus.SKIPPED
                step.error = "Dependencies not met (upstream step failed)"
                execution.add_log("warning", f"Skipping step {step.id}: deps not met", step.id)
                self._emit_update(execution)
                continue

            # Build context from previous results
            context_parts = []
            for dep_id in step.depends_on:
                if dep_id in step_results:
                    context_parts.append(step_results[dep_id])
            context = "\n---\n".join(context_parts)

            # Execute step (with remaining time budget if deadline set)
            remaining = (deadline - time.monotonic()) if deadline else None
            result = await self._execute_step(step, context, execution, timeout=remaining)

            if step.status == StepStatus.COMPLETED:
                step_results[step.id] = result
            else:
                execution.add_log("error", f"Step {step.id} failed after {step.retries} retries", step.id)

            self._storage.save_execution(execution)
            self._emit_update(execution)

        # Determine final status (if not already set by cancellation/timeout)
        if execution.status == PlanStatus.EXECUTING:
            failed = any(s.status == StepStatus.FAILED for s in plan.steps)
            execution.status = PlanStatus.FAILED if failed else PlanStatus.COMPLETED

        execution.finished_at = datetime.now(timezone.utc).isoformat()
        plan.status = execution.status
        plan.updated_at = execution.finished_at

        execution.add_log("info", f"Execution finished: {execution.status.value}")
        self._storage.save_plan(plan)
        self._storage.save_execution(execution)
        self._emit_update(execution)

        log_swarm_event(
            f"plan_finish plan_id={plan.id} status={execution.status.value} "
            f"completed_steps={sum(1 for s in plan.steps if s.status == StepStatus.COMPLETED)}"
        )
        return execution

    async def _execute_step(
        self,
        step: SwarmStep,
        context: str,
        execution: SwarmExecution,
        timeout: Optional[float] = None,
    ) -> str:
        """Execute a single step with retry logic and optional timeout."""
        step.status = StepStatus.RUNNING
        step.started_at = datetime.now(timezone.utc).isoformat()
        execution.add_log("info", f"Running step {step.id}: {step.description[:60]}", step.id)
        self._emit_update(execution)
        log_swarm_event(
            f"step_start plan_id={execution.plan_id} step_id={step.id} worker={step.worker_type.value}"
        )

        worker = self._workers.get(step.worker_type)
        if not worker:
            step.status = StepStatus.FAILED
            step.error = f"No worker for type {step.worker_type.value}"
            step.finished_at = datetime.now(timezone.utc).isoformat()
            return ""

        last_error = ""
        for attempt in range(step.max_retries + 1):
            step.retries = attempt

            # Check cancellation between retries
            if execution.status == PlanStatus.CANCELLED:
                step.status = StepStatus.SKIPPED
                step.error = "Cancelled"
                step.finished_at = datetime.now(timezone.utc).isoformat()
                return ""

            try:
                coro = worker.execute(step, context)
                if timeout and timeout > 0:
                    result = await asyncio.wait_for(coro, timeout=timeout)
                else:
                    result = await coro
            except asyncio.TimeoutError:
                result = {"response": "", "error": f"Step timed out ({timeout:.0f}s remaining budget)"}
            except Exception as e:
                result = {"response": "", "error": str(e)}

            error = result.get("error", "")
            response = result.get("response", "")

            if not error and response:
                step.status = StepStatus.COMPLETED
                step.result = response
                step.finished_at = datetime.now(timezone.utc).isoformat()
                execution.add_log("info", f"Step {step.id} completed (attempt {attempt + 1})", step.id)
                log_swarm_event(
                    f"step_complete plan_id={execution.plan_id} step_id={step.id} "
                    f"worker={step.worker_type.value} attempts={attempt + 1}"
                )
                return response

            last_error = error or "Empty response"
            execution.add_log(
                "warning",
                f"Step {step.id} attempt {attempt + 1} failed: {last_error[:200]}",
                step.id,
            )

            if attempt < step.max_retries:
                execution.add_log("info", f"Retrying step {step.id} (attempt {attempt + 2})", step.id)
                self._emit_update(execution)

        # All retries exhausted
        step.status = StepStatus.FAILED
        step.error = last_error
        step.finished_at = datetime.now(timezone.utc).isoformat()
        log_swarm_event(
            f"step_failed plan_id={execution.plan_id} step_id={step.id} "
            f"worker={step.worker_type.value} error={last_error[:120]}"
        )
        return ""

    def _deps_met(self, step: SwarmStep, all_steps: list) -> bool:
        """Check if all dependencies for a step have completed successfully."""
        if not step.depends_on:
            return True
        step_map = {s.id: s for s in all_steps}
        for dep_id in step.depends_on:
            dep = step_map.get(dep_id)
            if not dep or dep.status != StepStatus.COMPLETED:
                return False
        return True

    def _cancel_remaining(self, steps: list, execution: SwarmExecution):
        """Mark all pending/running steps as skipped."""
        for step in steps:
            if step.status in (StepStatus.PENDING, StepStatus.RUNNING):
                step.status = StepStatus.SKIPPED
                step.error = "Cancelled or timed out"
                step.finished_at = datetime.now(timezone.utc).isoformat()
        execution.add_log("info", f"Cancelled {len(steps)} remaining step(s)")

    def _emit_update(self, execution: SwarmExecution):
        """Emit a SocketIO event if callback is configured."""
        if self._on_update:
            try:
                self._on_update(execution.to_dict())
            except Exception as e:
                logger.debug(f"Failed to emit update: {e}")
