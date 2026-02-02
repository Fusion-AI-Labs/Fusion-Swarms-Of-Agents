"""
Thread-safe storage for swarm plans and executions.

Persists to disk as JSON files in tmp/swarms/ so history survives restarts.
Lazy-loads from disk on first access; writes through on every mutation.
"""

import json
import logging
import os
import threading
from typing import Dict, List, Optional

from python.helpers.files import get_abs_path
from python.swarms.models import SwarmExecution, SwarmPlan

logger = logging.getLogger("Swarm.Storage")

SWARMS_DIR = get_abs_path("tmp/swarms")
PLANS_DIR = os.path.join(SWARMS_DIR, "plans")
EXECUTIONS_DIR = os.path.join(SWARMS_DIR, "executions")


class SwarmStorage:
    """Singleton storage for swarm state with disk persistence."""

    _instance: Optional["SwarmStorage"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "SwarmStorage":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._plans: Dict[str, SwarmPlan] = {}
                cls._instance._executions: Dict[str, SwarmExecution] = {}
                cls._instance._data_lock = threading.Lock()
                cls._instance._loaded = False
        return cls._instance

    @classmethod
    def get_instance(cls) -> "SwarmStorage":
        return cls()

    def _ensure_dirs(self):
        os.makedirs(PLANS_DIR, exist_ok=True)
        os.makedirs(EXECUTIONS_DIR, exist_ok=True)

    def _ensure_loaded(self):
        """Lazy-load from disk on first access."""
        if self._loaded:
            return
        self._loaded = True
        self._ensure_dirs()
        self._load_from_disk()

    def _load_from_disk(self):
        """Load all plans and executions from JSON files."""
        # Load plans
        for fname in os.listdir(PLANS_DIR):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(PLANS_DIR, fname)
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                plan = SwarmPlan.from_dict(data)
                self._plans[plan.id] = plan
            except Exception as e:
                logger.warning(f"Failed to load plan {fname}: {e}")

        # Load executions
        for fname in os.listdir(EXECUTIONS_DIR):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(EXECUTIONS_DIR, fname)
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                execution = SwarmExecution.from_dict(data)
                # Re-link plan reference if available
                if execution.plan_id and execution.plan_id in self._plans:
                    execution.plan = self._plans[execution.plan_id]
                self._executions[execution.id] = execution
            except Exception as e:
                logger.warning(f"Failed to load execution {fname}: {e}")

        logger.info(f"Loaded {len(self._plans)} plans and {len(self._executions)} executions from disk")

    def _persist_plan(self, plan: SwarmPlan):
        """Write a single plan to disk."""
        self._ensure_dirs()
        path = os.path.join(PLANS_DIR, f"{plan.id}.json")
        try:
            with open(path, "w") as f:
                json.dump(plan.to_dict(), f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to persist plan {plan.id}: {e}")

    def _persist_execution(self, execution: SwarmExecution):
        """Write a single execution to disk."""
        self._ensure_dirs()
        path = os.path.join(EXECUTIONS_DIR, f"{execution.id}.json")
        try:
            with open(path, "w") as f:
                json.dump(execution.to_dict(), f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to persist execution {execution.id}: {e}")

    def _delete_plan_file(self, plan_id: str):
        path = os.path.join(PLANS_DIR, f"{plan_id}.json")
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception as e:
            logger.warning(f"Failed to delete plan file {plan_id}: {e}")

    def _delete_execution_file(self, execution_id: str):
        path = os.path.join(EXECUTIONS_DIR, f"{execution_id}.json")
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception as e:
            logger.warning(f"Failed to delete execution file {execution_id}: {e}")

    # -- Plans --

    def save_plan(self, plan: SwarmPlan) -> SwarmPlan:
        with self._data_lock:
            self._ensure_loaded()
            self._plans[plan.id] = plan
            self._persist_plan(plan)
        return plan

    def get_plan(self, plan_id: str) -> Optional[SwarmPlan]:
        with self._data_lock:
            self._ensure_loaded()
            return self._plans.get(plan_id)

    def list_plans(self) -> List[SwarmPlan]:
        with self._data_lock:
            self._ensure_loaded()
            return list(self._plans.values())

    def delete_plan(self, plan_id: str) -> bool:
        with self._data_lock:
            self._ensure_loaded()
            removed = self._plans.pop(plan_id, None) is not None
            if removed:
                self._delete_plan_file(plan_id)
            return removed

    # -- Executions --

    def save_execution(self, execution: SwarmExecution) -> SwarmExecution:
        with self._data_lock:
            self._ensure_loaded()
            self._executions[execution.id] = execution
            self._persist_execution(execution)
        return execution

    def get_execution(self, execution_id: str) -> Optional[SwarmExecution]:
        with self._data_lock:
            self._ensure_loaded()
            return self._executions.get(execution_id)

    def list_executions(self) -> List[SwarmExecution]:
        with self._data_lock:
            self._ensure_loaded()
            return list(self._executions.values())

    def delete_execution(self, execution_id: str) -> bool:
        with self._data_lock:
            self._ensure_loaded()
            removed = self._executions.pop(execution_id, None) is not None
            if removed:
                self._delete_execution_file(execution_id)
            return removed
