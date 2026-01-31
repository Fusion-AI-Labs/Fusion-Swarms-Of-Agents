"""
Workflow Engine - Core execution engine for workflow automation.

Executes workflow graphs with nodes, edges, error handling,
and state management.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("FusionWorkflowEngine")


@dataclass
class WorkflowNode:
    """A node in a workflow graph."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    type: str = "code"  # "code", "http", "agent", "condition", "transform"
    name: str = ""
    config: Dict[str, Any] = field(default_factory=dict)
    position: Dict[str, int] = field(default_factory=lambda: {"x": 0, "y": 0})


@dataclass
class WorkflowEdge:
    """An edge connecting two workflow nodes."""
    source: str  # Node ID
    target: str  # Node ID
    condition: Optional[str] = None  # "success", "error", "always", or expression


@dataclass
class WorkflowExecution:
    """Tracks the execution state of a workflow run."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    workflow_id: str = ""
    status: str = "pending"  # pending, running, completed, failed, cancelled
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    node_results: Dict[str, Dict] = field(default_factory=dict)
    error: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Workflow:
    """A complete workflow definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    description: str = ""
    nodes: List[WorkflowNode] = field(default_factory=list)
    edges: List[WorkflowEdge] = field(default_factory=list)
    trigger: Dict[str, Any] = field(default_factory=dict)
    error_workflow_id: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    enabled: bool = True

    def get_node(self, node_id: str) -> Optional[WorkflowNode]:
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def get_start_nodes(self) -> List[WorkflowNode]:
        """Get nodes with no incoming edges (start nodes)."""
        targets = {e.target for e in self.edges}
        return [n for n in self.nodes if n.id not in targets]

    def get_next_nodes(self, node_id: str, condition: str = "success") -> List[WorkflowNode]:
        """Get nodes connected after a given node."""
        next_ids = []
        for edge in self.edges:
            if edge.source == node_id:
                if edge.condition is None or edge.condition == condition or edge.condition == "always":
                    next_ids.append(edge.target)
        return [n for n in self.nodes if n.id in next_ids]

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "nodes": [{"id": n.id, "type": n.type, "name": n.name, "config": n.config, "position": n.position} for n in self.nodes],
            "edges": [{"source": e.source, "target": e.target, "condition": e.condition} for e in self.edges],
            "trigger": self.trigger,
            "enabled": self.enabled,
        }


class WorkflowEngine:
    """
    Core workflow execution engine.

    Executes workflow graphs by traversing nodes and edges,
    handling errors, and managing execution state.
    """

    def __init__(self):
        self._workflows: Dict[str, Workflow] = {}
        self._executions: List[WorkflowExecution] = []
        self._node_handlers: Dict[str, Callable] = {}
        self._register_default_handlers()

    def _register_default_handlers(self):
        """Register default node type handlers."""
        from python.workflows.nodes import execute_code_node, execute_http_node, execute_agent_node
        self._node_handlers["code"] = execute_code_node
        self._node_handlers["http"] = execute_http_node
        self._node_handlers["agent"] = execute_agent_node

    def register_node_handler(self, node_type: str, handler: Callable):
        """Register a custom node type handler."""
        self._node_handlers[node_type] = handler

    def add_workflow(self, workflow: Workflow):
        """Add or update a workflow."""
        self._workflows[workflow.id] = workflow

    def remove_workflow(self, workflow_id: str) -> bool:
        return self._workflows.pop(workflow_id, None) is not None

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        return self._workflows.get(workflow_id)

    def list_workflows(self) -> List[Dict]:
        return [wf.to_dict() for wf in self._workflows.values()]

    async def execute(
        self,
        workflow_id: str,
        initial_context: Dict[str, Any] = None,
    ) -> WorkflowExecution:
        """Execute a workflow."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            exec_record = WorkflowExecution(workflow_id=workflow_id, status="failed", error="Workflow not found")
            return exec_record

        execution = WorkflowExecution(
            workflow_id=workflow_id,
            status="running",
            started_at=datetime.now(timezone.utc).isoformat(),
            context=initial_context or {},
        )
        self._executions.append(execution)

        try:
            # Get start nodes
            current_nodes = workflow.get_start_nodes()
            if not current_nodes:
                execution.status = "failed"
                execution.error = "No start nodes found"
                return execution

            # Execute nodes in topological order
            visited = set()
            while current_nodes:
                next_batch = []
                for node in current_nodes:
                    if node.id in visited:
                        continue
                    visited.add(node.id)

                    result = await self._execute_node(node, execution)
                    execution.node_results[node.id] = result

                    if result.get("success"):
                        # Follow success edges
                        next_batch.extend(workflow.get_next_nodes(node.id, "success"))
                    else:
                        # Follow error edges
                        error_nodes = workflow.get_next_nodes(node.id, "error")
                        if error_nodes:
                            next_batch.extend(error_nodes)
                        else:
                            # Trigger error workflow if configured
                            if workflow.error_workflow_id:
                                await self._trigger_error_workflow(
                                    workflow.error_workflow_id,
                                    node, result, execution,
                                )

                current_nodes = next_batch

            execution.status = "completed"
        except Exception as e:
            execution.status = "failed"
            execution.error = str(e)
            logger.error(f"Workflow execution error: {e}")

        execution.finished_at = datetime.now(timezone.utc).isoformat()
        return execution

    async def _execute_node(self, node: WorkflowNode, execution: WorkflowExecution) -> Dict:
        """Execute a single workflow node."""
        handler = self._node_handlers.get(node.type)
        if not handler:
            return {"success": False, "error": f"Unknown node type: {node.type}"}

        try:
            result = await handler(node.config, execution.context)
            # Merge node output into workflow context
            if isinstance(result, dict) and "output" in result:
                execution.context[node.id] = result["output"]
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _trigger_error_workflow(
        self,
        error_workflow_id: str,
        failed_node: WorkflowNode,
        error_result: Dict,
        parent_execution: WorkflowExecution,
    ):
        """Trigger an error handling workflow."""
        error_context = {
            "error_node": failed_node.name,
            "error_type": failed_node.type,
            "error_message": error_result.get("error", ""),
            "parent_workflow": parent_execution.workflow_id,
            "parent_context": parent_execution.context,
        }
        await self.execute(error_workflow_id, error_context)

    def get_executions(self, workflow_id: Optional[str] = None, limit: int = 20) -> List[Dict]:
        execs = self._executions
        if workflow_id:
            execs = [e for e in execs if e.workflow_id == workflow_id]
        return [
            {
                "id": e.id,
                "workflow_id": e.workflow_id,
                "status": e.status,
                "started_at": e.started_at,
                "finished_at": e.finished_at,
                "error": e.error,
            }
            for e in execs[-limit:]
        ]


# Singleton
_engine: Optional[WorkflowEngine] = None


def get_workflow_engine() -> WorkflowEngine:
    global _engine
    if _engine is None:
        _engine = WorkflowEngine()
    return _engine
