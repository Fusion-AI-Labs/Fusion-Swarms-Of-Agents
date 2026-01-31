"""
Workflow Triggers - Schedule and event-based workflow activation.

Supports cron-based scheduling, webhook triggers, and app event triggers.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("FusionWorkflowTriggers")


@dataclass
class ScheduleTrigger:
    """Cron-based schedule trigger."""
    workflow_id: str
    cron_expression: str  # "*/5 * * * *" style
    name: str = ""
    enabled: bool = True
    last_run: Optional[str] = None
    next_run: Optional[str] = None


@dataclass
class WebhookTrigger:
    """Webhook-based trigger."""
    workflow_id: str
    path: str  # URL path for the webhook
    method: str = "POST"
    secret: str = ""  # Shared secret for verification
    name: str = ""
    enabled: bool = True


@dataclass
class AppEventTrigger:
    """Application event trigger."""
    workflow_id: str
    event: str  # "file_changed", "agent_completed", "error_occurred", etc.
    filter: Dict[str, Any] = field(default_factory=dict)
    name: str = ""
    enabled: bool = True


class TriggerManager:
    """
    Manages workflow triggers - schedules, webhooks, and app events.

    Integrates with the existing task_scheduler for cron jobs.
    """

    def __init__(self):
        self._schedules: Dict[str, ScheduleTrigger] = {}
        self._webhooks: Dict[str, WebhookTrigger] = {}
        self._events: Dict[str, List[AppEventTrigger]] = {}
        self._schedule_task: Optional[asyncio.Task] = None

    def add_schedule(self, trigger: ScheduleTrigger):
        """Add a cron-based schedule trigger."""
        key = f"{trigger.workflow_id}:{trigger.cron_expression}"
        self._schedules[key] = trigger
        logger.info(f"Schedule trigger added: {trigger.name or key}")

    def add_webhook(self, trigger: WebhookTrigger):
        """Add a webhook trigger."""
        self._webhooks[trigger.path] = trigger
        logger.info(f"Webhook trigger added: {trigger.path}")

    def add_event_trigger(self, trigger: AppEventTrigger):
        """Add an app event trigger."""
        if trigger.event not in self._events:
            self._events[trigger.event] = []
        self._events[trigger.event].append(trigger)
        logger.info(f"Event trigger added: {trigger.event} -> {trigger.workflow_id}")

    def remove_schedule(self, workflow_id: str) -> int:
        """Remove all schedule triggers for a workflow."""
        keys = [k for k, v in self._schedules.items() if v.workflow_id == workflow_id]
        for k in keys:
            del self._schedules[k]
        return len(keys)

    def remove_webhook(self, path: str) -> bool:
        return self._webhooks.pop(path, None) is not None

    async def fire_event(self, event: str, data: Dict[str, Any] = None):
        """Fire an app event, triggering matching workflows."""
        triggers = self._events.get(event, [])
        for trigger in triggers:
            if not trigger.enabled:
                continue

            # Check filter
            if trigger.filter:
                match = all(
                    (data or {}).get(k) == v
                    for k, v in trigger.filter.items()
                )
                if not match:
                    continue

            # Execute workflow
            try:
                from python.workflows.engine import get_workflow_engine
                engine = get_workflow_engine()
                context = {"trigger_event": event, "trigger_data": data or {}}
                await engine.execute(trigger.workflow_id, context)
            except Exception as e:
                logger.error(f"Event trigger execution error: {e}")

    async def handle_webhook(self, path: str, data: Dict[str, Any] = None, headers: Dict = None) -> Dict:
        """Handle an incoming webhook request."""
        trigger = self._webhooks.get(path)
        if not trigger:
            return {"error": "Unknown webhook path", "status": 404}
        if not trigger.enabled:
            return {"error": "Webhook disabled", "status": 403}

        # Verify secret if configured
        if trigger.secret:
            provided = (headers or {}).get("X-Webhook-Secret", "")
            if provided != trigger.secret:
                return {"error": "Invalid secret", "status": 401}

        # Execute workflow
        try:
            from python.workflows.engine import get_workflow_engine
            engine = get_workflow_engine()
            context = {"webhook_path": path, "webhook_data": data or {}}
            execution = await engine.execute(trigger.workflow_id, context)
            return {"execution_id": execution.id, "status": execution.status}
        except Exception as e:
            return {"error": str(e), "status": 500}

    async def start_scheduler(self):
        """Start the cron schedule checker."""
        self._schedule_task = asyncio.create_task(self._schedule_loop())

    async def stop_scheduler(self):
        if self._schedule_task:
            self._schedule_task.cancel()
            self._schedule_task = None

    async def _schedule_loop(self):
        """Check schedules every minute."""
        while True:
            try:
                now = datetime.now(timezone.utc)
                for key, trigger in self._schedules.items():
                    if not trigger.enabled:
                        continue
                    if self._cron_matches(trigger.cron_expression, now):
                        trigger.last_run = now.isoformat()
                        try:
                            from python.workflows.engine import get_workflow_engine
                            engine = get_workflow_engine()
                            await engine.execute(trigger.workflow_id, {"trigger": "schedule"})
                        except Exception as e:
                            logger.error(f"Schedule trigger error: {e}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Schedule loop error: {e}")
            await asyncio.sleep(60)

    @staticmethod
    def _cron_matches(expression: str, now: datetime) -> bool:
        """Simple cron expression matching (minute hour day month weekday)."""
        parts = expression.split()
        if len(parts) != 5:
            return False

        fields = [now.minute, now.hour, now.day, now.month, now.weekday()]

        for part, field_val in zip(parts, fields):
            if part == "*":
                continue
            if "/" in part:
                _, step = part.split("/")
                if field_val % int(step) != 0:
                    return False
            elif "," in part:
                if str(field_val) not in part.split(","):
                    return False
            elif part.isdigit() and int(part) != field_val:
                return False

        return True

    def list_triggers(self) -> Dict[str, List]:
        return {
            "schedules": [
                {"workflow_id": t.workflow_id, "cron": t.cron_expression, "enabled": t.enabled, "name": t.name}
                for t in self._schedules.values()
            ],
            "webhooks": [
                {"workflow_id": t.workflow_id, "path": t.path, "method": t.method, "enabled": t.enabled}
                for t in self._webhooks.values()
            ],
            "events": [
                {"workflow_id": t.workflow_id, "event": t.event, "enabled": t.enabled}
                for triggers in self._events.values()
                for t in triggers
            ],
        }


# Singleton
_trigger_manager: Optional[TriggerManager] = None


def get_trigger_manager() -> TriggerManager:
    global _trigger_manager
    if _trigger_manager is None:
        _trigger_manager = TriggerManager()
    return _trigger_manager
