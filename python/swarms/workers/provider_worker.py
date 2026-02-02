"""
Provider Worker — Calls any LLM provider via the universal provider MCP bridge.

Supports all 30+ providers: OpenAI, Anthropic, Google, Groq, DeepSeek,
Mistral, Cohere, xAI, NVIDIA, Together, OpenRouter, Cerebras, etc.

The model field uses the format "provider/model" (e.g. "openai/gpt-4.1-mini",
"anthropic/claude-haiku-3-5-20241022", "google/gemini-2.5-flash").
"""

import logging
from typing import Any, Dict

from python.swarms.models import SwarmStep

logger = logging.getLogger("Swarm.Worker.Provider")


class ProviderWorker:
    """Executes steps using any LLM provider via the provider MCP bridge."""

    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """Run a step by calling a provider model.

        The step.model should be in "provider/model" format.
        If no "/" is found, assumes openai as the provider.
        """
        prompt = step.prompt or step.description
        if context:
            prompt = f"Context from previous steps:\n{context}\n\n{prompt}"

        system = self._build_system_prompt(step)

        # Parse provider/model from step.model
        provider_name, model_name = self._parse_model(step.model)
        if not provider_name or not model_name:
            return {"response": "", "error": f"Invalid model format: '{step.model}'. Use 'provider/model' (e.g. 'openai/gpt-4.1-mini')"}

        try:
            from python.mcp_hub.provider_mcp_bridge import call_any_provider

            result = await call_any_provider(
                provider_name=provider_name,
                model=model_name,
                prompt=prompt,
                system=system,
            )

            if result.get("error"):
                return {"response": "", "error": result["error"]}

            return {"response": result.get("response", ""), "error": ""}

        except Exception as e:
            logger.error(f"Provider worker error ({provider_name}/{model_name}): {e}")
            return {"response": "", "error": str(e)}

    def _parse_model(self, model_str: str) -> tuple:
        """Parse 'provider/model' into (provider, model).

        Returns (provider_name, model_name) or ("", "") on failure.
        """
        if not model_str:
            return ("", "")

        if "/" in model_str:
            parts = model_str.split("/", 1)
            return (parts[0].strip(), parts[1].strip())

        # No slash — check if it looks like a known provider model
        # Default to openai for unqualified model names
        return ("openai", model_str)

    def _build_system_prompt(self, step: SwarmStep) -> str:
        mode = step.worker_mode.value
        base = "You are a skilled software engineer working as part of a swarm orchestration system."

        if mode == "review":
            return f"{base} Review the provided code/output for correctness and build rule compliance (Yarn only, no npm/npx/pnpm; Cargo for Rust)."
        elif mode == "fix":
            return f"{base} Fix the described issues. Use Yarn for Node, Cargo for Rust. No npm/npx."
        elif mode == "teach":
            return f"{base} Explain the topic clearly and thoroughly."
        else:
            return f"{base} Execute the described work. Produce clean, working code. Use Yarn for Node, Cargo for Rust."
