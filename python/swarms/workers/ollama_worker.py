"""
Ollama Worker — Calls Ollama models via HTTP API or MCP tools.
"""

import logging
from typing import Any, Dict

from python.swarms.models import SwarmStep

logger = logging.getLogger("Swarm.Worker.Ollama")


class OllamaWorker:
    """Executes steps using Ollama models."""

    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """Run a step by calling an Ollama model."""
        prompt = step.prompt or step.description
        if context:
            prompt = f"Context from previous steps:\n{context}\n\n{prompt}"

        system = self._build_system_prompt(step)
        model = step.model

        if not model:
            # Pick a default — try to find one from available models
            model = await self._pick_default_model()

        if not model:
            return {"response": "", "error": "No Ollama model specified and none found"}

        try:
            from python.mcp_hub.ollama_mcp_server import ollama_call
            result = await ollama_call(
                model=model,
                prompt=prompt,
                system=system,
            )

            if result.get("error"):
                return {"response": "", "error": result["error"]}

            return {"response": result.get("response", ""), "error": ""}

        except Exception as e:
            logger.error(f"Ollama worker error: {e}")
            return {"response": "", "error": str(e)}

    async def _pick_default_model(self) -> str:
        """Pick a reasonable default Ollama model from what's available."""
        try:
            from python.mcp_hub.ollama_mcp_server import ollama_list
            result = await ollama_list()
            models = result.get("models", [])
            if not models:
                return ""
            # Prefer cloud-backed models, then largest local
            cloud = [m for m in models if m.get("is_cloud")]
            if cloud:
                return cloud[0]["name"]
            return models[0]["name"]
        except Exception:
            return ""

    def _build_system_prompt(self, step: SwarmStep) -> str:
        mode = step.worker_mode.value
        base = "You are a helpful coding assistant in a swarm orchestration system."

        if mode == "fix":
            return f"{base} Fix the described issues. Use Yarn for Node, Cargo for Rust. No npm/npx."
        elif mode == "teach":
            return f"{base} Explain the topic clearly."
        elif mode == "review":
            return f"{base} Review the code/output for correctness and build rule compliance."
        else:
            return f"{base} Execute the described task. Produce clean code. Use Yarn for Node, Cargo for Rust."
