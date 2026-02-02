"""
Swarm Planner — Decomposes tasks into multi-step plans with worker assignments.
"""

import logging
from typing import Any, Dict, List, Optional

from python.swarms.config import (
    get_available_providers,
    get_opencode_models,
    get_worker_availability,
    is_gemini_available,
    is_opencode_available,
)
from python.swarms.models import (
    PlanStatus,
    SwarmPlan,
    SwarmStep,
    WorkerMode,
    WorkerType,
)

logger = logging.getLogger("Swarm.Planner")

# Task type keywords for heuristic matching
_CODE_KEYWORDS = ["implement", "code", "write", "create", "build", "function", "class", "refactor", "fix", "bug"]
_DOC_KEYWORDS = ["document", "readme", "comment", "explain", "docs"]
_TEST_KEYWORDS = ["test", "spec", "verify", "validate", "check"]
_ANALYSIS_KEYWORDS = ["analyze", "review", "audit", "inspect", "understand"]


class SwarmPlanner:
    """Creates execution plans from task descriptions."""

    async def create_plan(
        self,
        task: str,
        priority: str = "medium",
        context: str = "",
    ) -> SwarmPlan:
        """Decompose a task into a SwarmPlan with 1-6 steps.

        Args:
            task: Natural language task description.
            priority: "low", "medium", "high", or "critical".
            context: Optional additional context.

        Returns:
            A SwarmPlan with assigned steps.
        """
        availability = get_worker_availability()
        ollama_models = await self._get_ollama_models()
        opencode_models = get_opencode_models() if is_opencode_available() else []
        providers = get_available_providers()

        task_type = self._classify_task(task)
        is_complex = priority in ("high", "critical") or len(task.split()) > 30

        steps: List[SwarmStep] = []

        # Step 1: Plan / understand (always Claude)
        steps.append(SwarmStep(
            description=f"Understand and plan: {task[:100]}",
            worker_type=WorkerType.CLAUDE,
            worker_mode=WorkerMode.EXECUTE,
            reason="Claude handles planning and decomposition",
            prompt=f"Analyze this task and restate the goal clearly. Task: {task}\nContext: {context}",
        ))

        # Step 2: Main execution
        exec_worker, exec_model, exec_reason = self._select_main_worker(
            task_type, priority, is_complex, availability, ollama_models, opencode_models, providers
        )
        steps.append(SwarmStep(
            description=f"Execute main task: {task[:80]}",
            worker_type=exec_worker,
            worker_mode=WorkerMode.EXECUTE,
            model=exec_model,
            reason=exec_reason,
            prompt=task,
            depends_on=[steps[0].id],
        ))

        # Step 3: Documentation (for code tasks, use cheaper worker)
        if task_type in ("code", "test"):
            doc_worker, doc_model = self._select_doc_worker(availability, ollama_models)
            steps.append(SwarmStep(
                description="Update documentation/comments as needed",
                worker_type=doc_worker,
                worker_mode=WorkerMode.EXECUTE,
                model=doc_model,
                reason="Documentation with cheaper worker",
                prompt=f"Review and add necessary documentation for: {task[:80]}",
                depends_on=[steps[1].id],
            ))

        # Step 4: Review (always Claude)
        steps.append(SwarmStep(
            description="Review all outputs for correctness",
            worker_type=WorkerType.CLAUDE,
            worker_mode=WorkerMode.REVIEW,
            reason="Claude reviews for correctness and build rules",
            prompt="Review all previous step outputs. Check for: correctness, build rule compliance (Yarn only, no npm), code quality, completeness.",
            depends_on=[steps[-1].id],
        ))

        plan = SwarmPlan(
            task=task,
            priority=priority,
            context=context,
            steps=steps,
            status=PlanStatus.READY,
        )

        logger.info(f"Created plan {plan.id} with {len(steps)} steps for task: {task[:60]}")
        return plan

    def _classify_task(self, task: str) -> str:
        """Classify task type by keyword matching."""
        lower = task.lower()
        if any(k in lower for k in _CODE_KEYWORDS):
            return "code"
        if any(k in lower for k in _DOC_KEYWORDS):
            return "documentation"
        if any(k in lower for k in _TEST_KEYWORDS):
            return "testing"
        if any(k in lower for k in _ANALYSIS_KEYWORDS):
            return "analysis"
        return "code"  # default

    def _select_main_worker(
        self,
        task_type: str,
        priority: str,
        is_complex: bool,
        availability: Dict[str, bool],
        ollama_models: List[Dict],
        opencode_models: List[str],
        providers: Optional[Dict] = None,
    ) -> tuple:
        """Select the best worker for the main execution step.

        Returns (worker_type, model, reason).
        Considers all available providers (OpenAI, Anthropic, Google, Groq, DeepSeek, etc.)
        in addition to Ollama, Gemini CLI, and OpenCode CLI.
        """
        providers = providers or {}

        # Complex/critical tasks -> strongest available
        if is_complex or priority in ("high", "critical"):
            # Prefer Claude for critical work
            if priority == "critical":
                return (WorkerType.CLAUDE, "", "Critical priority — using Claude for reliability")

            # Try Gemini CLI for complex code
            if task_type == "code" and availability.get("gemini"):
                return (WorkerType.GEMINI, "auto", "Complex code task — Gemini CLI for strong reasoning")

            # Try direct provider API for high-priority (faster than CLI)
            provider_pick = self._pick_provider_model(providers, task_type, strong=True)
            if provider_pick:
                return (WorkerType.PROVIDER, provider_pick[0], f"High priority — {provider_pick[0]} via provider API")

            # Try OpenCode for code tasks
            if task_type == "code" and availability.get("opencode") and opencode_models:
                model = self._pick_opencode_model(opencode_models, strong=True)
                return (WorkerType.OPENCODE, model, f"Code task — OpenCode with {model}")

            # Fall back to Claude
            return (WorkerType.CLAUDE, "", "Using Claude for complex task")

        # Medium priority — try provider APIs for speed and cost balance
        if task_type == "code":
            # Prefer fast code-focused providers: Groq, Cerebras, DeepSeek
            fast_pick = self._pick_provider_model(providers, task_type, strong=False)
            if fast_pick:
                return (WorkerType.PROVIDER, fast_pick[0], f"Code task — {fast_pick[0]} via provider API")

        # Simple tasks -> use cheaper workers
        if task_type == "documentation" and ollama_models:
            model = self._pick_ollama_model(ollama_models, small=True)
            return (WorkerType.OLLAMA, model, f"Documentation — cheap Ollama model {model}")

        if task_type == "documentation":
            doc_pick = self._pick_provider_model(providers, "documentation", strong=False)
            if doc_pick:
                return (WorkerType.PROVIDER, doc_pick[0], f"Documentation — {doc_pick[0]} via provider API")

        if task_type == "code" and availability.get("opencode") and opencode_models:
            model = self._pick_opencode_model(opencode_models, strong=False)
            return (WorkerType.OPENCODE, model, f"Code task — OpenCode with {model}")

        if ollama_models:
            model = self._pick_ollama_model(ollama_models, small=False)
            return (WorkerType.OLLAMA, model, f"Using Ollama model {model}")

        # Try any available provider as fallback
        any_pick = self._pick_provider_model(providers, task_type, strong=False)
        if any_pick:
            return (WorkerType.PROVIDER, any_pick[0], f"Fallback — {any_pick[0]} via provider API")

        return (WorkerType.CLAUDE, "", "Fallback to Claude")

    def _pick_provider_model(
        self,
        providers: Dict,
        task_type: str,
        strong: bool = False,
    ) -> Optional[tuple]:
        """Pick the best provider/model combo for a task type.

        Returns ("provider/model",) single-element tuple, or None if no
        providers are configured with an API key.  Callers access [0] to
        get the "provider/model" string for WorkerType.PROVIDER steps.
        """
        if not providers:
            return None

        # Priority order for strong models (complex/high-priority tasks)
        strong_preferences = [
            ("openai", ["gpt-5.2", "gpt-5.1", "gpt-5", "gpt-4.1", "o3"]),
            ("anthropic", ["claude-opus-4-5-20251101", "claude-sonnet-4-20250514"]),
            ("google", ["gemini-3-pro-preview", "gemini-2.5-pro"]),
            ("deepseek", ["deepseek-reasoner", "deepseek-chat"]),
            ("mistral", ["mistral-large-latest", "magistral-medium-latest"]),
            ("xai", ["grok-3", "grok-2"]),
        ]

        # Priority order for fast/cheap models (simple tasks)
        fast_preferences = [
            ("groq", ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]),
            ("cerebras", ["llama-3.3-70b", "llama-3.1-8b"]),
            ("deepseek", ["deepseek-chat"]),
            ("openai", ["gpt-4.1-mini", "gpt-4.1-nano"]),
            ("google", ["gemini-2.5-flash"]),
            ("mistral", ["ministral-8b-latest", "devstral-small-latest"]),
            ("together", []),  # use whatever is available
            ("sambanova", []),
        ]

        preferences = strong_preferences if strong else fast_preferences

        for prov_name, model_prefs in preferences:
            prov_info = providers.get(prov_name)
            if not prov_info or not prov_info.get("has_key"):
                continue

            available_models = prov_info.get("models", [])
            if not available_models:
                continue

            # Try preferred models first
            for model in model_prefs:
                if model in available_models:
                    return (f"{prov_name}/{model}",)

            # Fall back to first available model
            return (f"{prov_name}/{available_models[0]}",)

        return None

    def _select_doc_worker(
        self, availability: Dict[str, bool], ollama_models: List[Dict]
    ) -> tuple:
        """Select worker for documentation step."""
        if ollama_models:
            model = self._pick_ollama_model(ollama_models, small=True)
            return (WorkerType.OLLAMA, model)
        return (WorkerType.CLAUDE, "")

    def _pick_ollama_model(self, models: List[Dict], small: bool = False) -> str:
        """Pick an Ollama model from available list."""
        if not models:
            return ""
        # Prefer cloud models
        cloud = [m for m in models if m.get("is_cloud")]
        if cloud and not small:
            return cloud[0]["name"]
        # For small tasks, pick smallest local model
        if small:
            sorted_models = sorted(models, key=lambda m: m.get("size", 0))
            return sorted_models[0]["name"]
        return models[0]["name"]

    def _pick_opencode_model(self, models: List[str], strong: bool = False) -> str:
        """Pick an OpenCode model."""
        preferred_strong = ["opencode/grok-code", "opencode/big-pickle", "openai/gpt-5.1-codex"]
        preferred_light = ["openai/gpt-5.1-codex-mini", "openai/codex-mini-latest"]
        target = preferred_strong if strong else preferred_light
        for m in target:
            if m in models:
                return m
        return models[0] if models else ""

    async def _get_ollama_models(self) -> List[Dict]:
        """Get current Ollama models."""
        try:
            from python.mcp_hub.ollama_mcp_server import ollama_list
            result = await ollama_list()
            return result.get("models", [])
        except Exception:
            return []
