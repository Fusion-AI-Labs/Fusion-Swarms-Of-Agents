"""
Sandboxed Execution - Isolated command execution via Docker or firejail.

Provides secure execution environments for untrusted commands with
resource limits, network isolation, and filesystem restrictions.
"""

import asyncio
import json
import logging
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionSandbox")


@dataclass
class SandboxConfig:
    """Configuration for a sandboxed execution environment."""
    timeout_seconds: int = 30
    memory_limit_mb: int = 256
    cpu_limit: float = 1.0  # CPU cores
    network_enabled: bool = False
    writable_paths: List[str] = field(default_factory=list)
    readonly_paths: List[str] = field(default_factory=list)
    env_vars: Dict[str, str] = field(default_factory=dict)
    backend: str = "auto"  # "auto", "docker", "firejail", "none"


@dataclass
class SandboxResult:
    """Result from a sandboxed command execution."""
    exit_code: int = -1
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    backend_used: str = "none"
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.exit_code == 0 and not self.timed_out and self.error is None


class SandboxExecutor:
    """
    Executes commands in isolated sandbox environments.

    Supports Docker and firejail backends with automatic fallback.
    """

    def __init__(self, config: Optional[SandboxConfig] = None):
        self.config = config or SandboxConfig()
        self._docker_available: Optional[bool] = None
        self._firejail_available: Optional[bool] = None

    async def execute(
        self,
        command: str,
        config: Optional[SandboxConfig] = None,
        workdir: Optional[str] = None,
    ) -> SandboxResult:
        """Execute a command in the configured sandbox."""
        cfg = config or self.config
        backend = cfg.backend

        if backend == "auto":
            backend = await self._detect_backend()

        if backend == "docker":
            return await self._execute_docker(command, cfg, workdir)
        elif backend == "firejail":
            return await self._execute_firejail(command, cfg, workdir)
        else:
            return await self._execute_direct(command, cfg, workdir)

    async def _detect_backend(self) -> str:
        """Detect the best available sandbox backend."""
        if self._docker_available is None:
            self._docker_available = shutil.which("docker") is not None
        if self._firejail_available is None:
            self._firejail_available = shutil.which("firejail") is not None

        if self._docker_available:
            return "docker"
        elif self._firejail_available:
            return "firejail"
        else:
            logger.warning("No sandbox backend available, running unsandboxed")
            return "none"

    async def _execute_docker(
        self, command: str, cfg: SandboxConfig, workdir: Optional[str]
    ) -> SandboxResult:
        """Execute in a Docker container."""
        result = SandboxResult(backend_used="docker")

        docker_args = [
            "docker", "run", "--rm",
            f"--memory={cfg.memory_limit_mb}m",
            f"--cpus={cfg.cpu_limit}",
        ]

        if not cfg.network_enabled:
            docker_args.append("--network=none")

        # Mount writable paths
        for path in cfg.writable_paths:
            abspath = os.path.abspath(path)
            docker_args.extend(["-v", f"{abspath}:{abspath}:rw"])

        # Mount readonly paths
        for path in cfg.readonly_paths:
            abspath = os.path.abspath(path)
            docker_args.extend(["-v", f"{abspath}:{abspath}:ro"])

        # Workdir
        if workdir:
            docker_args.extend(["-w", os.path.abspath(workdir)])

        # Env vars
        for key, value in cfg.env_vars.items():
            docker_args.extend(["-e", f"{key}={value}"])

        # Use a minimal image
        docker_args.extend(["python:3.11-slim", "bash", "-c", command])

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=cfg.timeout_seconds
                )
                result.exit_code = proc.returncode or 0
                result.stdout = stdout.decode("utf-8", errors="replace")[:50000]
                result.stderr = stderr.decode("utf-8", errors="replace")[:50000]
            except asyncio.TimeoutError:
                proc.kill()
                result.timed_out = True
                result.error = f"Timed out after {cfg.timeout_seconds}s"
        except Exception as e:
            result.error = str(e)
            logger.error(f"Docker sandbox error: {e}")

        return result

    async def _execute_firejail(
        self, command: str, cfg: SandboxConfig, workdir: Optional[str]
    ) -> SandboxResult:
        """Execute in a firejail sandbox."""
        result = SandboxResult(backend_used="firejail")

        fj_args = ["firejail", "--quiet", "--noprofile"]

        if not cfg.network_enabled:
            fj_args.append("--net=none")

        # Resource limits
        fj_args.append(f"--rlimit-as={cfg.memory_limit_mb * 1024 * 1024}")

        # Filesystem restrictions
        for path in cfg.readonly_paths:
            fj_args.append(f"--read-only={os.path.abspath(path)}")

        fj_args.extend(["--", "bash", "-c", command])

        try:
            proc = await asyncio.create_subprocess_exec(
                *fj_args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=workdir,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=cfg.timeout_seconds
                )
                result.exit_code = proc.returncode or 0
                result.stdout = stdout.decode("utf-8", errors="replace")[:50000]
                result.stderr = stderr.decode("utf-8", errors="replace")[:50000]
            except asyncio.TimeoutError:
                proc.kill()
                result.timed_out = True
                result.error = f"Timed out after {cfg.timeout_seconds}s"
        except Exception as e:
            result.error = str(e)
            logger.error(f"Firejail sandbox error: {e}")

        return result

    async def _execute_direct(
        self, command: str, cfg: SandboxConfig, workdir: Optional[str]
    ) -> SandboxResult:
        """Execute directly (no sandbox) as fallback."""
        result = SandboxResult(backend_used="none")

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=workdir,
                env={**os.environ, **cfg.env_vars} if cfg.env_vars else None,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=cfg.timeout_seconds
                )
                result.exit_code = proc.returncode or 0
                result.stdout = stdout.decode("utf-8", errors="replace")[:50000]
                result.stderr = stderr.decode("utf-8", errors="replace")[:50000]
            except asyncio.TimeoutError:
                proc.kill()
                result.timed_out = True
                result.error = f"Timed out after {cfg.timeout_seconds}s"
        except Exception as e:
            result.error = str(e)

        return result


# Default executor
_executor: Optional[SandboxExecutor] = None


def get_sandbox(config: Optional[SandboxConfig] = None) -> SandboxExecutor:
    """Get or create the sandbox executor."""
    global _executor
    if _executor is None:
        _executor = SandboxExecutor(config)
    return _executor
