"""
OpenCode Worker — Runs OpenCode CLI as a subprocess.
"""

import asyncio
import logging
import shlex
from typing import Any, Dict, List

from python.swarms.config import OPENCODE_TIMEOUT, get_opencode_models, is_opencode_available
from python.swarms.models import SwarmStep

logger = logging.getLogger("Swarm.Worker.OpenCode")

# Preferred model priority order
PREFERRED_MODELS = [
    "opencode/grok-code",
    "opencode/big-pickle",
    "openai/gpt-5.1-codex",
    "openai/gpt-5.1-codex-mini",
    "openai/codex-mini-latest",
]


class OpenCodeWorker:
    """Executes steps using the OpenCode CLI."""

    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """Run a step via `opencode run`."""
        if not is_opencode_available():
            return {"response": "", "error": "OpenCode CLI not found in PATH"}

        prompt = step.prompt or step.description
        if context:
            prompt = f"Context from previous steps:\n{context}\n\n{prompt}"

        prompt += "\n\nIMPORTANT: Use Yarn only for Node.js (never npm/npx/pnpm). Use Cargo for Rust."

        model = step.model or self._pick_model()
        if not model:
            return {"response": "", "error": "No OpenCode models available (check ~/opencode-working-models.txt)"}

        cmd = ["opencode", "run", "-m", model, "-p", prompt]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=OPENCODE_TIMEOUT)

            output = stdout.decode(errors="replace").strip() if stdout else ""
            err = stderr.decode(errors="replace").strip() if stderr else ""

            if proc.returncode != 0:
                return {"response": output, "error": f"OpenCode exited with code {proc.returncode}: {err}"}

            return {"response": output, "error": ""}

        except asyncio.TimeoutError:
            return {"response": "", "error": f"OpenCode CLI timed out after {OPENCODE_TIMEOUT}s"}
        except Exception as e:
            logger.error(f"OpenCode worker error: {e}")
            return {"response": "", "error": str(e)}

    def _pick_model(self) -> str:
        """Pick the best available OpenCode model."""
        available = get_opencode_models()
        if not available:
            return ""
        for preferred in PREFERRED_MODELS:
            if preferred in available:
                return preferred
        return available[0]
