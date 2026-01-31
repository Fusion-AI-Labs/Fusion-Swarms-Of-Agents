"""
Serverless Functions - Deploy and manage serverless function endpoints.

Supports lightweight function deployment via Docker containers
or cloud provider APIs.
"""

import asyncio
import json
import logging
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionServerless")


@dataclass
class ServerlessFunction:
    """A serverless function definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    runtime: str = "python3.11"  # python3.11, node20, etc.
    handler: str = ""  # Function handler (e.g., "main.handler")
    code_path: str = ""  # Path to function code
    env_vars: Dict[str, str] = field(default_factory=dict)
    memory_mb: int = 128
    timeout_seconds: int = 30
    status: str = "inactive"  # inactive, deploying, active, error
    url: Optional[str] = None
    deployed_at: Optional[str] = None


class ServerlessManager:
    """
    Manages serverless function deployment and execution.

    Deploys functions as lightweight Docker containers with
    HTTP endpoints for invocation.
    """

    def __init__(self, base_port: int = 5200):
        self._functions: Dict[str, ServerlessFunction] = {}
        self._base_port = base_port
        self._next_port = base_port

    async def deploy(self, func: ServerlessFunction) -> ServerlessFunction:
        """Deploy a serverless function."""
        self._functions[func.id] = func
        func.status = "deploying"

        try:
            port = self._next_port
            self._next_port += 1

            # Create a minimal Dockerfile for the function
            dockerfile = self._generate_dockerfile(func)
            build_dir = f"/tmp/fusion_fn_{func.id}"
            os.makedirs(build_dir, exist_ok=True)

            with open(os.path.join(build_dir, "Dockerfile"), "w") as f:
                f.write(dockerfile)

            # Copy function code
            if func.code_path and os.path.exists(func.code_path):
                import shutil
                if os.path.isdir(func.code_path):
                    shutil.copytree(func.code_path, os.path.join(build_dir, "app"), dirs_exist_ok=True)
                else:
                    os.makedirs(os.path.join(build_dir, "app"), exist_ok=True)
                    shutil.copy2(func.code_path, os.path.join(build_dir, "app/"))

            # Build and deploy
            result = await self._run_cmd(
                f"docker build -t fusion-fn-{func.id} {build_dir}"
            )
            if "error" in result.lower() and "error" not in func.name.lower():
                func.status = "error"
                return func

            # Run container
            env_str = " ".join(f"-e {k}={v}" for k, v in func.env_vars.items())
            await self._run_cmd(f"docker stop fusion-fn-{func.id} 2>/dev/null || true")
            await self._run_cmd(f"docker rm fusion-fn-{func.id} 2>/dev/null || true")
            await self._run_cmd(
                f"docker run -d --name fusion-fn-{func.id} "
                f"-p {port}:8080 "
                f"--memory={func.memory_mb}m "
                f"{env_str} "
                f"fusion-fn-{func.id}"
            )

            func.url = f"http://localhost:{port}"
            func.status = "active"
            func.deployed_at = datetime.now(timezone.utc).isoformat()
            logger.info(f"Function '{func.name}' deployed at {func.url}")

        except Exception as e:
            func.status = "error"
            logger.error(f"Serverless deploy error: {e}")

        return func

    async def invoke(self, func_id: str, payload: Dict = None) -> Dict:
        """Invoke a serverless function."""
        func = self._functions.get(func_id)
        if not func or not func.url:
            return {"error": "Function not found or not deployed"}

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    func.url,
                    json=payload or {},
                    timeout=aiohttp.ClientTimeout(total=func.timeout_seconds),
                ) as resp:
                    return await resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def undeploy(self, func_id: str) -> bool:
        """Stop and remove a deployed function."""
        func = self._functions.get(func_id)
        if not func:
            return False
        await self._run_cmd(f"docker stop fusion-fn-{func_id} 2>/dev/null || true")
        await self._run_cmd(f"docker rm fusion-fn-{func_id} 2>/dev/null || true")
        func.status = "inactive"
        func.url = None
        return True

    def list_functions(self) -> List[Dict]:
        return [
            {
                "id": f.id, "name": f.name, "runtime": f.runtime,
                "status": f.status, "url": f.url, "deployed_at": f.deployed_at,
            }
            for f in self._functions.values()
        ]

    def _generate_dockerfile(self, func: ServerlessFunction) -> str:
        if "python" in func.runtime:
            return f"""FROM python:3.11-slim
WORKDIR /app
COPY app/ /app/
RUN pip install flask 2>/dev/null || true
EXPOSE 8080
CMD ["python", "-c", "from flask import Flask, request, jsonify; import importlib; app = Flask(__name__); @app.route('/', methods=['POST']); exec(open('/app/{func.handler.split('.')[0]}.py').read()); app.run(host='0.0.0.0', port=8080)"]
"""
        elif "node" in func.runtime:
            return f"""FROM node:20-slim
WORKDIR /app
COPY app/ /app/
EXPOSE 8080
CMD ["node", "-e", "const http=require('http');const s=http.createServer((q,r)=>{{r.end('OK')}});s.listen(8080)"]
"""
        return "FROM alpine\nCMD echo 'unsupported runtime'"

    async def _run_cmd(self, command: str) -> str:
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            return stdout.decode("utf-8", errors="replace")
        except Exception as e:
            return str(e)


# Singleton
_manager: Optional[ServerlessManager] = None


def get_serverless_manager(**kwargs) -> ServerlessManager:
    global _manager
    if _manager is None:
        _manager = ServerlessManager(**kwargs)
    return _manager
