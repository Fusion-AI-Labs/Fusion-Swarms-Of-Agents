"""
Deployment Manager - Handles deployment lifecycle for Fusion Swarms.

Supports:
- One-click deploy via Docker
- Preview deployments for branches/PRs
- Environment management (dev/staging/prod)
- Serverless function deployment
- Log aggregation and monitoring
"""

import json
import logging
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionDeploy")


@dataclass
class Environment:
    """Deployment environment configuration."""
    name: str  # dev, staging, prod
    url: Optional[str] = None
    docker_tag: str = "latest"
    port: int = 5000
    env_vars: Dict[str, str] = field(default_factory=dict)
    status: str = "stopped"  # stopped, deploying, running, error
    deployed_at: Optional[str] = None
    commit: Optional[str] = None


@dataclass
class Deployment:
    """A deployment record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    environment: str = "dev"
    status: str = "pending"  # pending, building, deploying, running, failed, stopped
    commit: str = ""
    branch: str = ""
    url: Optional[str] = None
    logs: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: Optional[str] = None

    def add_log(self, message: str):
        self.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")


class DeploymentManager:
    """Manages deployment lifecycle."""

    def __init__(self, project_root: str = "."):
        self.project_root = project_root
        self.environments: Dict[str, Environment] = {
            "dev": Environment(name="dev", port=9009, docker_tag="dev"),
            "staging": Environment(name="staging", port=5001, docker_tag="staging"),
            "prod": Environment(name="prod", port=80, docker_tag="latest"),
        }
        self.deployments: List[Deployment] = []
        self._monitoring: Dict[str, Dict] = {}

    async def deploy(self, env_name: str = "dev", branch: str = "master") -> Deployment:
        """
        Deploy to an environment.

        Steps:
        1. Build Docker image
        2. Tag and push (if remote)
        3. Deploy container
        4. Health check
        5. Update environment status
        """
        env = self.environments.get(env_name)
        if not env:
            dep = Deployment(environment=env_name, status="failed")
            dep.add_log(f"Unknown environment: {env_name}")
            return dep

        dep = Deployment(environment=env_name, branch=branch)
        self.deployments.append(dep)

        try:
            # Get current commit
            dep.status = "building"
            dep.add_log(f"Starting deployment to {env_name}")

            commit = await self._get_commit()
            dep.commit = commit
            dep.add_log(f"Commit: {commit}")

            # Build
            dep.add_log("Building Docker image...")
            build_result = await self._build(env)
            if not build_result:
                dep.status = "failed"
                dep.add_log("Build failed")
                return dep

            # Deploy
            dep.status = "deploying"
            dep.add_log("Deploying container...")
            deploy_result = await self._deploy_container(env)
            if not deploy_result:
                dep.status = "failed"
                dep.add_log("Container deployment failed")
                return dep

            # Health check
            dep.add_log("Running health check...")
            healthy = await self._health_check(env)
            if healthy:
                dep.status = "running"
                dep.url = f"http://localhost:{env.port}"
                env.status = "running"
                env.deployed_at = datetime.now(timezone.utc).isoformat()
                env.commit = commit
                env.url = dep.url
                dep.add_log(f"Deployment successful: {dep.url}")
            else:
                dep.status = "failed"
                dep.add_log("Health check failed")

        except Exception as e:
            dep.status = "failed"
            dep.add_log(f"Error: {e}")
            logger.error(f"Deploy failed: {e}")

        dep.finished_at = datetime.now(timezone.utc).isoformat()
        return dep

    async def create_preview(self, branch: str, pr_number: Optional[int] = None) -> Deployment:
        """Create a preview deployment for a branch or PR."""
        env_name = f"preview-{branch.replace('/', '-')}"
        port = 5100 + len([e for e in self.environments if e.startswith("preview-")])

        self.environments[env_name] = Environment(
            name=env_name,
            port=port,
            docker_tag=f"preview-{branch}",
        )

        dep = await self.deploy(env_name, branch)
        if dep.status == "running":
            dep.add_log(f"Preview available at http://localhost:{port}")
        return dep

    async def stop(self, env_name: str) -> bool:
        """Stop a deployment."""
        env = self.environments.get(env_name)
        if not env:
            return False

        try:
            await self._run_cmd(f"docker stop fusion-{env_name} 2>/dev/null || true")
            env.status = "stopped"
            return True
        except Exception:
            return False

    def get_status(self) -> Dict[str, Any]:
        """Get status of all environments."""
        return {
            "environments": {
                name: {
                    "status": env.status,
                    "url": env.url,
                    "commit": env.commit,
                    "deployed_at": env.deployed_at,
                }
                for name, env in self.environments.items()
            },
            "recent_deployments": [
                {
                    "id": d.id,
                    "env": d.environment,
                    "status": d.status,
                    "commit": d.commit[:8] if d.commit else "",
                    "created": d.created_at,
                }
                for d in self.deployments[-10:]
            ],
        }

    def get_logs(self, env_name: str, lines: int = 100) -> List[str]:
        """Get logs for an environment."""
        relevant = [d for d in self.deployments if d.environment == env_name]
        if relevant:
            return relevant[-1].logs[-lines:]
        return []

    # Build Output API
    async def get_build_artifacts(self, env_name: str) -> Dict[str, Any]:
        """Get build artifacts and output for an environment."""
        relevant = [d for d in self.deployments if d.environment == env_name]
        if not relevant:
            return {"error": "No deployments found"}

        latest = relevant[-1]
        result = await self._run_cmd(f"docker images fusion-swarms:{env_name} --format '{{{{json .}}}}'")
        try:
            image_info = json.loads(result) if result.strip() else {}
        except Exception:
            image_info = {}

        return {
            "environment": env_name,
            "deployment_id": latest.id,
            "status": latest.status,
            "commit": latest.commit,
            "branch": latest.branch,
            "url": latest.url,
            "image": image_info,
            "logs": latest.logs[-20:],
            "created_at": latest.created_at,
            "finished_at": latest.finished_at,
        }

    # Monitoring
    def set_monitor(self, env_name: str, config: Dict):
        """Configure monitoring for an environment."""
        self._monitoring[env_name] = config

    async def get_metrics(self, env_name: str) -> Dict:
        """Get metrics for an environment."""
        result = await self._run_cmd(
            f"docker stats fusion-{env_name} --no-stream --format '{{{{json .}}}}' 2>/dev/null || echo '{{}}'"
        )
        try:
            return json.loads(result)
        except Exception:
            return {"error": "No metrics available"}

    # Internal helpers

    async def _get_commit(self) -> str:
        result = await self._run_cmd("git rev-parse HEAD")
        return result.strip()[:12]

    async def _build(self, env: Environment) -> bool:
        result = await self._run_cmd(
            f"docker build -t fusion-swarms:{env.docker_tag} "
            f"-f {self.project_root}/docker/rust/Dockerfile {self.project_root}"
        )
        return "error" not in result.lower()

    async def _deploy_container(self, env: Environment) -> bool:
        # Stop existing
        await self._run_cmd(f"docker stop fusion-{env.name} 2>/dev/null || true")
        await self._run_cmd(f"docker rm fusion-{env.name} 2>/dev/null || true")

        # Build env vars string
        env_str = " ".join(f"-e {k}={v}" for k, v in env.env_vars.items())

        result = await self._run_cmd(
            f"docker run -d --name fusion-{env.name} "
            f"-p {env.port}:5679 {env_str} "
            f"fusion-swarms:{env.docker_tag}"
        )
        return bool(result.strip()) and "error" not in result.lower()

    async def _health_check(self, env: Environment) -> bool:
        import asyncio
        for _ in range(5):
            result = await self._run_cmd(f"curl -sf http://localhost:{env.port}/health 2>/dev/null || echo 'fail'")
            if "fail" not in result and result.strip():
                return True
            await asyncio.sleep(2)
        return False

    async def _run_cmd(self, command: str) -> str:
        """Run a shell command."""
        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            if not bridge.is_connected:
                await bridge.connect()
            result = await bridge.bash(command=command, timeout_ms=120000)
            return result.get("payload", {}).get("data", {}).get("stdout", "")
        except Exception as e:
            return str(e)


# Singleton
_manager: Optional[DeploymentManager] = None


def get_deployment_manager(project_root: str = ".") -> DeploymentManager:
    global _manager
    if _manager is None:
        _manager = DeploymentManager(project_root)
    return _manager
