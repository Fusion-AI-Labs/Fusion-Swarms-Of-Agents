"""
Claude Worker — Uses the existing agent/LLM system.
"""

import logging
from typing import Any, Dict

from python.swarms.models import SwarmStep

logger = logging.getLogger("Swarm.Worker.Claude")


class ClaudeWorker:
    """Executes steps using the local Claude/LiteLLM chat model."""

    async def execute(self, step: SwarmStep, context: str = "") -> Dict[str, Any]:
        """Run a step using the configured chat model via call_llm."""
        prompt = step.prompt or step.description
        if context:
            prompt = f"Context from previous steps:\n{context}\n\n{prompt}"

        system = self._build_system_prompt(step)

        try:
            from python.helpers.call_llm import call_llm
            from python.swarms.models import SwarmStep
            from python.swarms.models import ModelType, ModelConfig
            from python.helpers import settings
            current_settings = settings.get_settings()
            
            # Use the root models.py get_chat_model to avoid import conflicts
            import models as root_models
            
            model_config = ModelConfig(
                type=ModelType.CHAT,
                provider=current_settings["util_model_provider"],
                name=step.model or current_settings["util_model_name"],
                api_base=current_settings["util_model_api_base"],
                ctx_length=current_settings.get("util_model_ctx_length", 128000),
            )
            model = root_models.get_chat_model(
                provider=current_settings["util_model_provider"],
                name=step.model or current_settings["util_model_name"],
                model_config=model_config
            )

            response = await call_llm(
                system=system,
                model=model,
                message=prompt,
            )

            return {"response": response, "error": ""}

        except Exception as e:
            logger.error(f"Claude worker error: {e}")
            return {"response": "", "error": str(e)}

    def _build_system_prompt(self, step: SwarmStep) -> str:
        mode = step.worker_mode.value
        base = "You are a skilled software engineer working as part of a swarm orchestration system."

        if mode == "review":
            return f"{base} Your task is to REVIEW the provided code/output. Check for correctness, build rule compliance (Yarn only for Node, no npm/npx/pnpm; Cargo for Rust), and test results. Report issues clearly."
        elif mode == "fix":
            return f"{base} Your task is to FIX the described issues. Provide corrected code or configuration. Follow build rules strictly (Yarn only, no npm/npx/pnpm)."
        elif mode == "teach":
            return f"{base} Your task is to EXPLAIN the topic clearly and thoroughly."
        else:
            return f"{base} Your task is to EXECUTE the described work. Produce clean, working code. Use Yarn for Node projects, Cargo for Rust."
