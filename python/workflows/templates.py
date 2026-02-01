"""
Workflow Templates - Preset workflow definitions.

Provides ready-to-use workflow templates for common automation patterns.
"""

import logging
from typing import Dict, List, Optional

from python.workflows.engine import Workflow, WorkflowNode, WorkflowEdge

logger = logging.getLogger("FusionWorkflowTemplates")


# Template registry
TEMPLATES: Dict[str, Dict] = {}


def register_template(name: str, description: str, factory):
    """Register a workflow template."""
    TEMPLATES[name] = {"description": description, "factory": factory}


def get_template(name: str) -> Optional[Workflow]:
    """Create a workflow from a template."""
    tmpl = TEMPLATES.get(name)
    if tmpl:
        return tmpl["factory"]()
    return None


def list_templates() -> List[Dict]:
    """List available templates."""
    return [{"name": k, "description": v["description"]} for k, v in TEMPLATES.items()]


# --- Built-in templates ---

def _create_ci_pipeline() -> Workflow:
    """CI pipeline: lint -> test -> build -> deploy."""
    wf = Workflow(name="CI Pipeline", description="Lint, test, build, and deploy")
    lint = WorkflowNode(id="lint", type="code", name="Lint", config={
        "language": "python", "code": "import subprocess; subprocess.run(['ruff', 'check', '.'])"
    })
    test = WorkflowNode(id="test", type="code", name="Test", config={
        "language": "python", "code": "import subprocess; subprocess.run(['python', '-m', 'pytest', '-q'])"
    })
    build = WorkflowNode(id="build", type="code", name="Build", config={
        "language": "python", "code": "print('Build complete')"
    })
    deploy = WorkflowNode(id="deploy", type="agent", name="Deploy", config={
        "agent": "deploy", "task": "Deploy to staging"
    })
    wf.nodes = [lint, test, build, deploy]
    wf.edges = [
        WorkflowEdge(source="lint", target="test", condition="success"),
        WorkflowEdge(source="test", target="build", condition="success"),
        WorkflowEdge(source="build", target="deploy", condition="success"),
    ]
    return wf


def _create_code_review() -> Workflow:
    """Code review: analyze changes -> run verifier -> generate report."""
    wf = Workflow(name="Code Review", description="Automated code review pipeline")
    analyze = WorkflowNode(id="analyze", type="code", name="Analyze Changes", config={
        "language": "python", "code": "import subprocess; subprocess.run(['git', 'diff', '--stat'])"
    })
    verify = WorkflowNode(id="verify", type="agent", name="Verify", config={
        "agent": "verifier", "task": "Verify recent code changes"
    })
    review = WorkflowNode(id="review", type="agent", name="Review", config={
        "agent": "code_reviewer", "task": "Review code quality and suggest improvements"
    })
    wf.nodes = [analyze, verify, review]
    wf.edges = [
        WorkflowEdge(source="analyze", target="verify"),
        WorkflowEdge(source="verify", target="review"),
    ]
    return wf


def _create_scheduled_backup() -> Workflow:
    """Scheduled backup: git snapshot -> compress -> notify."""
    wf = Workflow(name="Scheduled Backup", description="Automated backup with notification")
    snapshot = WorkflowNode(id="snapshot", type="code", name="Git Snapshot", config={
        "language": "python",
        "code": "import subprocess; subprocess.run(['git', 'add', '-A']); subprocess.run(['git', 'commit', '-m', 'auto-backup'])",
    })
    notify = WorkflowNode(id="notify", type="code", name="Notify", config={
        "language": "python", "code": "print('Backup completed successfully')"
    })
    wf.nodes = [snapshot, notify]
    wf.edges = [WorkflowEdge(source="snapshot", target="notify")]
    wf.trigger = {"type": "schedule", "cron": "0 */6 * * *"}
    return wf


def _create_webhook_handler() -> Workflow:
    """Webhook handler: receive -> validate -> process -> respond."""
    wf = Workflow(name="Webhook Handler", description="Generic webhook processing")
    validate = WorkflowNode(id="validate", type="code", name="Validate", config={
        "language": "python", "code": "print('Validating webhook data...')"
    })
    process = WorkflowNode(id="process", type="agent", name="Process", config={
        "agent": "explorer", "task": "Process incoming webhook data"
    })
    wf.nodes = [validate, process]
    wf.edges = [WorkflowEdge(source="validate", target="process", condition="success")]
    wf.trigger = {"type": "webhook", "path": "/hooks/generic"}
    return wf


def _create_monitoring_check() -> Workflow:
    """Monitoring: health check -> alert on failure."""
    wf = Workflow(name="Health Monitor", description="Periodic health checks with alerts")
    check = WorkflowNode(id="check", type="http", name="Health Check", config={
        "url": "http://localhost:9009/health", "method": "GET", "timeout": 10,
    })
    alert = WorkflowNode(id="alert", type="code", name="Alert", config={
        "language": "python", "code": "print('ALERT: Health check failed!')"
    })
    wf.nodes = [check, alert]
    wf.edges = [WorkflowEdge(source="check", target="alert", condition="error")]
    wf.trigger = {"type": "schedule", "cron": "*/5 * * * *"}
    return wf


# Register built-in templates
register_template("ci_pipeline", "CI/CD pipeline: lint, test, build, deploy", _create_ci_pipeline)
register_template("code_review", "Automated code review pipeline", _create_code_review)
register_template("scheduled_backup", "Scheduled git backup with notifications", _create_scheduled_backup)
register_template("webhook_handler", "Generic webhook processing workflow", _create_webhook_handler)
register_template("health_monitor", "Periodic health monitoring with alerts", _create_monitoring_check)
