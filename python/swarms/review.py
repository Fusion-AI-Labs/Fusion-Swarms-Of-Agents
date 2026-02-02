"""
Swarm Review Loop — Post-execution review with fix escalation.

Implements the three-tries rule: up to 3 fix attempts with cheaper workers,
then Claude takes over directly.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from python.swarms.config import MAX_FIX_ATTEMPTS
from python.swarms.models import (
    PlanStatus,
    StepStatus,
    SwarmExecution,
    SwarmPlan,
    SwarmStep,
    WorkerMode,
    WorkerType,
)
from python.swarms.storage import SwarmStorage
from python.swarms.workers.claude_worker import ClaudeWorker

logger = logging.getLogger("Swarm.Review")


class SwarmReviewer:
    """Reviews execution output and orchestrates fix loops."""

    def __init__(self):
        self._claude = ClaudeWorker()
        self._storage = SwarmStorage.get_instance()

    async def review_execution(self, execution: SwarmExecution) -> Dict[str, Any]:
        """Review all completed step outputs in an execution.

        Returns:
            {
                "passed": bool,
                "issues": [{"step_id": ..., "issue": ..., "severity": ...}],
                "summary": str,
            }
        """
        if not execution.plan:
            return {"passed": False, "issues": [], "summary": "No plan attached to execution"}

        execution.status = PlanStatus.REVIEW
        execution.review_passes += 1
        self._storage.save_execution(execution)

        # Collect all step results
        results_text = ""
        for step in execution.plan.steps:
            if step.status == StepStatus.COMPLETED and step.result:
                results_text += f"\n## Step: {step.description}\nWorker: {step.worker_type.value} ({step.model or 'default'})\nResult:\n{step.result[:2000]}\n"
            elif step.status == StepStatus.FAILED:
                results_text += f"\n## Step: {step.description}\nSTATUS: FAILED\nError: {step.error}\n"

        if not results_text.strip():
            return {"passed": False, "issues": [], "summary": "No step results to review"}

        # Ask Claude to review
        review_step = SwarmStep(
            description="Review all outputs",
            worker_type=WorkerType.CLAUDE,
            worker_mode=WorkerMode.REVIEW,
            prompt=f"""Review the following execution outputs for correctness and compliance.

CHECK:
1. Code correctness and completeness
2. Build rules: Yarn only for Node.js (NEVER npm/npx/pnpm), Cargo for Rust
3. Any failed steps or errors
4. Security issues

TASK WAS: {execution.plan.task}

RESULTS:
{results_text}

Respond in this exact format:
PASSED: yes/no
ISSUES:
- [step description]: [issue description] (severity: low/medium/high/critical)
SUMMARY: [one paragraph summary]
""",
        )

        result = await self._claude.execute(review_step)
        response = result.get("response", "")

        # Parse review response
        passed = "PASSED: yes" in response.lower() or "passed: yes" in response
        issues = self._parse_issues(response)

        execution.add_log(
            "info" if passed else "warning",
            f"Review pass {execution.review_passes}: {'PASSED' if passed else 'FAILED'} ({len(issues)} issues)",
        )
        self._storage.save_execution(execution)

        return {
            "passed": passed,
            "issues": issues,
            "summary": response,
        }

    async def fix_issues(
        self,
        execution: SwarmExecution,
        issues: List[Dict[str, Any]],
    ) -> bool:
        """Attempt to fix issues found during review.

        Uses cheaper workers first, escalates to Claude after MAX_FIX_ATTEMPTS.

        Returns True if fixes were applied (execution should be re-reviewed).
        """
        if not issues or not execution.plan:
            return False

        any_fixed = False

        for issue in issues:
            step_desc = issue.get("step_id", "unknown")
            issue_text = issue.get("issue", "")
            severity = issue.get("severity", "medium")

            # Track fix attempts per issue
            issue_key = f"{step_desc}:{issue_text[:50]}"
            attempts = execution.fix_attempts.get(issue_key, 0)

            if attempts >= MAX_FIX_ATTEMPTS:
                # Escalate to Claude
                execution.add_log("info", f"Escalating fix to Claude after {attempts} attempts: {issue_text[:80]}")
                fix_step = SwarmStep(
                    description=f"Fix (escalated): {issue_text[:60]}",
                    worker_type=WorkerType.CLAUDE,
                    worker_mode=WorkerMode.FIX,
                    prompt=f"Fix this issue directly. The issue has failed {attempts} fix attempts by other workers.\n\nIssue: {issue_text}\nSeverity: {severity}\nContext: {step_desc}",
                )
            else:
                # Try cheaper worker first
                fix_step = SwarmStep(
                    description=f"Fix: {issue_text[:60]}",
                    worker_type=WorkerType.OLLAMA,
                    worker_mode=WorkerMode.FIX,
                    prompt=f"Fix this issue:\n{issue_text}\nSeverity: {severity}\nContext: {step_desc}",
                )

            # Execute fix — escalation strategy:
            #   Attempts 0..MAX_FIX_ATTEMPTS-1 → cheap OllamaWorker (fix_step.worker_type == OLLAMA)
            #   Attempt MAX_FIX_ATTEMPTS+     → ClaudeWorker (fix_step.worker_type == CLAUDE)
            if fix_step.worker_type == WorkerType.CLAUDE:
                worker = self._claude
            else:
                from python.swarms.workers.ollama_worker import OllamaWorker
                worker = OllamaWorker()

            result = await worker.execute(fix_step)

            execution.fix_attempts[issue_key] = attempts + 1

            if result.get("response") and not result.get("error"):
                execution.add_log("info", f"Fix applied for: {issue_text[:60]}")
                any_fixed = True
            else:
                execution.add_log("warning", f"Fix failed for: {issue_text[:60]}: {result.get('error', 'empty')}")

        self._storage.save_execution(execution)
        return any_fixed

    def _parse_issues(self, review_text: str) -> List[Dict[str, Any]]:
        """Parse issues from Claude's review response."""
        issues = []
        in_issues = False
        for line in review_text.splitlines():
            stripped = line.strip()
            if stripped.upper().startswith("ISSUES:"):
                in_issues = True
                continue
            if stripped.upper().startswith("SUMMARY:"):
                in_issues = False
                continue
            if in_issues and stripped.startswith("-"):
                # Parse "- [step]: [issue] (severity: X)"
                text = stripped.lstrip("- ").strip()
                severity = "medium"
                if "(severity:" in text.lower():
                    parts = text.lower().split("(severity:")
                    sev = parts[-1].strip().rstrip(")")
                    if sev in ("low", "medium", "high", "critical"):
                        severity = sev
                    text = text[:text.lower().index("(severity:")].strip()

                if ":" in text:
                    step_id, issue = text.split(":", 1)
                    issues.append({"step_id": step_id.strip(), "issue": issue.strip(), "severity": severity})
                else:
                    issues.append({"step_id": "", "issue": text, "severity": severity})

        return issues
