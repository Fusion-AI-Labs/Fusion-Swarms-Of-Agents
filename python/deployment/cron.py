"""
Cron Jobs - Cloud scheduler integration for recurring tasks.

Manages cron-based task scheduling that integrates with the
existing task_scheduler and workflow trigger system.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("FusionCron")


@dataclass
class CronJob:
    """A cron job definition."""
    name: str
    schedule: str  # Cron expression "*/5 * * * *"
    command: str = ""  # Shell command to run
    workflow_id: str = ""  # Or trigger a workflow
    enabled: bool = True
    last_run: Optional[str] = None
    next_run: Optional[str] = None
    run_count: int = 0
    last_status: str = ""  # "success", "error"
    last_error: Optional[str] = None


class CronManager:
    """
    Cron job manager with scheduling and execution.

    Integrates with the workflow trigger system for workflow-based crons.
    """

    def __init__(self):
        self._jobs: Dict[str, CronJob] = {}
        self._task: Optional[asyncio.Task] = None
        self._running = False

    def add_job(self, job: CronJob):
        """Add a cron job."""
        self._jobs[job.name] = job
        logger.info(f"Cron job added: {job.name} ({job.schedule})")

    def remove_job(self, name: str) -> bool:
        return self._jobs.pop(name, None) is not None

    def get_job(self, name: str) -> Optional[CronJob]:
        return self._jobs.get(name)

    def list_jobs(self) -> List[Dict]:
        return [
            {
                "name": j.name, "schedule": j.schedule,
                "enabled": j.enabled, "last_run": j.last_run,
                "run_count": j.run_count, "last_status": j.last_status,
            }
            for j in self._jobs.values()
        ]

    async def start(self):
        """Start the cron scheduler."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("Cron scheduler started")

    async def stop(self):
        """Stop the cron scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None

    async def _loop(self):
        """Main scheduler loop - checks every 60 seconds."""
        while self._running:
            try:
                now = datetime.now(timezone.utc)
                for name, job in self._jobs.items():
                    if not job.enabled:
                        continue
                    if self._matches(job.schedule, now):
                        await self._execute_job(job)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cron loop error: {e}")
            await asyncio.sleep(60)

    async def _execute_job(self, job: CronJob):
        """Execute a single cron job."""
        job.last_run = datetime.now(timezone.utc).isoformat()
        job.run_count += 1

        try:
            if job.workflow_id:
                from python.workflows.engine import get_workflow_engine
                engine = get_workflow_engine()
                execution = await engine.execute(job.workflow_id, {"trigger": "cron", "job": job.name})
                job.last_status = execution.status
                if execution.error:
                    job.last_error = execution.error
            elif job.command:
                proc = await asyncio.create_subprocess_shell(
                    job.command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
                job.last_status = "success" if proc.returncode == 0 else "error"
                if proc.returncode != 0:
                    job.last_error = stderr.decode("utf-8", errors="replace")[:500]
        except Exception as e:
            job.last_status = "error"
            job.last_error = str(e)
            logger.error(f"Cron job '{job.name}' failed: {e}")

    @staticmethod
    def _matches(expression: str, now: datetime) -> bool:
        """Simple cron matching."""
        parts = expression.split()
        if len(parts) != 5:
            return False
        fields = [now.minute, now.hour, now.day, now.month, now.weekday()]
        for part, val in zip(parts, fields):
            if part == "*":
                continue
            if "/" in part:
                _, step = part.split("/")
                if val % int(step) != 0:
                    return False
            elif "," in part:
                if str(val) not in part.split(","):
                    return False
            elif part.isdigit() and int(part) != val:
                return False
        return True


# Singleton
_cron: Optional[CronManager] = None


def get_cron_manager() -> CronManager:
    global _cron
    if _cron is None:
        _cron = CronManager()
    return _cron
