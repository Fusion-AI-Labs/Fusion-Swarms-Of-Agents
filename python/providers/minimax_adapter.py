"""
MiniMax Provider Adapter — MiniMax-M2.1 Agentic Coding Specialist.

OpenAI-compatible API at api.minimax.chat/v1.
Known for exceptional agentic capabilities:
- 74.0% SWE-bench Verified (near-Claude level)
- 72.5% SWE-bench Multilingual (beats Claude Sonnet 4.5)
- 88.6% VIBE benchmark (full-stack app development)
- 43.5% Toolathlon (long-horizon tool use)
- 47.4% BrowseComp (web research)

Supports both API and local deployment (vLLM/SGLang).
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.MiniMax")


class MiniMaxProvider(OpenAIProvider):
    """
    MiniMax API provider for M2.1 and future models.

    API Docs: https://platform.minimax.io/docs/guides/text-generation
    Model: https://huggingface.co/MiniMaxAI/MiniMax-M2.1

    Recommended parameters (from MiniMax):
    - temperature: 1.0
    - top_p: 0.95
    - top_k: 40

    Best for:
    - Multilingual software engineering
    - Full-stack application development
    - Long-horizon tool use and planning
    - Complex coding with multiple files
    """

    MODEL_CAPS = {
        "MiniMax-M2.1": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 1000000,  # 1M context window
            "params": "Proprietary",
            "reasoning": True,
        },
        "MiniMax-Text-01": {
            "vision": False,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 1000000,
            "params": "Proprietary",
        },
        # Local deployment variants
        "minimax-m2.1": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 1000000,
            "params": "Proprietary",
            "reasoning": True,
        },
    }

    ALIASES = {
        "minimax": "MiniMax-M2.1",
        "m2.1": "MiniMax-M2.1",
        "m21": "MiniMax-M2.1",
        "minimax-latest": "MiniMax-M2.1",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "minimax"
        self._api_key = api_key or os.environ.get("MINIMAX_API_KEY", "")
        # Default to official API, but allow override for local deployments
        self.base_url = base_url or os.environ.get("MINIMAX_API_BASE", "https://api.minimax.chat/v1")
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        return "MiniMax-M2.1"

    def _resolve_model(self, model: str) -> str:
        """Resolve model aliases to canonical names."""
        return self.ALIASES.get(model, model)

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        """Return capabilities for MiniMax models."""
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["MiniMax-M2.1"])
        
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)

        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", False),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 1000000),
            max_output=32768,
            supported_modalities=modalities,
            batch_api=False,
            fine_tuning=False,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        """List available MiniMax models with capabilities."""
        return [
            {
                "id": "MiniMax-M2.1",
                "provider": "minimax",
                "capabilities": {
                    "coding": 0.74,  # SWE-bench Verified
                    "multilingual": 0.725,  # SWE-bench Multilingual
                    "tool_use": 0.435,  # Toolathlon
                    "fullstack": 0.886,  # VIBE benchmark
                    "web_research": 0.474,  # BrowseComp
                },
                "notes": "Flagship agentic model. Best for coding and tool use.",
            },
            {
                "id": "MiniMax-Text-01",
                "provider": "minimax",
                "capabilities": {"text_generation": 0.88},
                "notes": "Text-only variant for simpler tasks.",
            },
        ]

    def get_provider_info(self) -> Dict[str, Any]:
        """Return detailed provider information."""
        return {
            "name": "MiniMax",
            "description": "MiniMax-M2.1 - Agentic coding specialist with superior multilingual capabilities",
            "tier": "frontier_lab",
            "region": "China",
            "api_format": "openai",
            "api_base": self.base_url,
            "website": "https://platform.minimax.io",
            "model_page": "https://huggingface.co/MiniMaxAI/MiniMax-M2.1",
            "best_for": [
                "multilingual_software_development",
                "full_stack_application_development",
                "long_horizon_tool_use",
                "web_research_and_browsing",
                "complex_code_refactoring",
            ],
            "benchmarks": {
                "swe_bench_verified": 0.74,
                "swe_bench_multilingual": 0.725,
                "multi_swe_bench": 0.494,
                "vibe_average": 0.886,
                "vibe_web": 0.915,
                "vibe_android": 0.897,
                "toolathlon": 0.435,
                "browsecomp": 0.474,
            },
        }
