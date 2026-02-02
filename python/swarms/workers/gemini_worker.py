"""
Gemini Worker — Runs Gemini CLI as a subprocess, captures JSON output.
"""

import asyncio
import json
import logging
import os
import tempfile
from typing import Any, Dict

from python.swarms.config import GEMINI_TIMEOUT, is_gemini_available
from python.swarms.models import SwarmStep

logger = logging.getLogger("Swarm.Worker.Gemini")


class GeminiWorker:
    """Executes steps using the Gemini CLI."""

    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """Run a step via `gemini` CLI with JSON output."""
        if not is_gemini_available():
            return {"response": "", "error": "Gemini CLI not found in PATH"}

        prompt = step.prompt or step.description
        if context:
            prompt = f"Context from previous steps:\n{context}\n\n{prompt}"

        # Add build rules reminder
        prompt += "\n\nIMPORTANT: Use Yarn only for Node.js (never npm/npx/pnpm). Use Cargo for Rust."

        model = step.model or "auto"
        output_file = os.path.join(tempfile.gettempdir(), ".gemini_swarm_last.json")

        # Build command
        env = os.environ.copy()
        env["GEMINI_CLI_NO_SPINNER"] = "1"

        if model == "auto":
            cmd = f'gemini -o json {_shell_quote(prompt)} > {_shell_quote(output_file)}'
        else:
            cmd = f'gemini --model {_shell_quote(model)} -o json {_shell_quote(prompt)} > {_shell_quote(output_file)}'

        try:
            proc = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                cwd=os.getcwd(),
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=GEMINI_TIMEOUT)

            if proc.returncode != 0:
                err = stderr.decode(errors="replace").strip() if stderr else "Unknown error"
                return {"response": "", "error": f"Gemini CLI exited with code {proc.returncode}: {err}"}

            # Read JSON output
            try:
                with open(output_file, "r") as f:
                    data = json.load(f)
                response_text = data.get("response", "") or json.dumps(data, indent=2)
                return {"response": response_text, "error": ""}
            except (json.JSONDecodeError, FileNotFoundError) as e:
                # Try reading raw text
                try:
                    with open(output_file, "r") as f:
                        raw = f.read().strip()
                    if raw:
                        return {"response": raw, "error": ""}
                except FileNotFoundError:
                    pass
                return {"response": "", "error": f"Failed to parse Gemini output: {e}"}

        except asyncio.TimeoutError:
            return {"response": "", "error": f"Gemini CLI timed out after {GEMINI_TIMEOUT}s"}
        except Exception as e:
            logger.error(f"Gemini worker error: {e}")
            return {"response": "", "error": str(e)}


def _shell_quote(s: str) -> str:
    """Shell-quote a string for safe embedding in a shell command."""
    import shlex
    return shlex.quote(s)
