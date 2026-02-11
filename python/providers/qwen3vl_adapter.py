"""
Qwen3-VL Provider Adapter — State-of-the-Art Vision-Language Model.

Optimized for visual UI understanding, screenshot-to-code generation,
and pixel-perfect web development replication.

Supports local Ollama deployment and cloud API via DashScope.

Models:
- qwen3-vl-235b-a22b: Best quality, MoE architecture (48B active)
- qwen3-vl-32b: Balanced performance/cost
- qwen3-vl-8b: Fast inference, good for prototyping
- qwen3-vl-4b: Edge deployment

Features:
- Native high-resolution image support (up to 1.8M pixels)
- Visual grounding with exact coordinates
- HTML/CSS/JS generation from screenshots
- Multi-image comparison (design vs implementation)
- Document parsing with layout preservation
"""

import logging
import os
from typing import Any, Dict, List, Optional

from python.providers.base import (
    Modality,
    ProviderCapabilities,
)
from python.providers.openai_adapter import OpenAIProvider

logger = logging.getLogger("FusionProviders.Qwen3VL")


class Qwen3VLProvider(OpenAIProvider):
    """
    Qwen3-VL provider for advanced vision-language tasks.

    Best for:
    - Screenshot → HTML/CSS/JS conversion
    - UI design replication with pixel precision
    - Multi-image design comparison
    - High-resolution document analysis
    - Visual element detection and grounding

    API: OpenAI-compatible via Ollama or DashScope
    Docs: https://github.com/QwenLM/Qwen3-VL
    """

    MODEL_CAPS = {
        # Full-size models
        "qwen3-vl-235b-a22b-instruct": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 1000000,  # 1M context with YaRN
            "params": "235B (48B active MoE)",
            "description": "Best quality for complex visual tasks",
        },
        "qwen3-vl-32b-instruct": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 256000,
            "params": "32B",
            "description": "Balanced performance and speed",
        },
        # Medium models
        "qwen3-vl-8b-instruct": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 256000,
            "params": "8B",
            "description": "Fast inference, good for prototyping",
        },
        "qwen3-vl-4b-instruct": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 128000,
            "params": "4B",
            "description": "Edge deployment friendly",
        },
        # Ollama model names (user has these installed)
        "qwen3-vl:8b": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 256000,
            "params": "8B",
            "description": "Ollama local deployment",
        },
        "qwen3-vl:4b": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 128000,
            "params": "4B",
            "description": "Ollama local deployment",
        },
        "qwen3-vl:235b-instruct-cloud": {
            "vision": True,
            "tools": True,
            "json": True,
            "structured": True,
            "ctx": 1000000,
            "params": "235B (48B active MoE)",
            "description": "Cloud API via Ollama",
        },
    }

    ALIASES = {
        # Canonical names
        "qwen3-vl": "qwen3-vl-8b-instruct",
        "qwen3-vl-large": "qwen3-vl-235b-a22b-instruct",
        "qwen3-vl-medium": "qwen3-vl-32b-instruct",
        "qwen3-vl-small": "qwen3-vl-8b-instruct",
        "qwen3-vl-tiny": "qwen3-vl-4b-instruct",
        # Ollama aliases
        "qwen3-vl:latest": "qwen3-vl:8b",
    }

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        super().__init__(api_key=api_key, base_url=base_url)
        self.name = "qwen3vl"
        self._api_key = api_key or os.environ.get("DASHSCOPE_API_KEY", "")
        # Default to Ollama for local deployment
        self.base_url = base_url or os.environ.get("QWEN3VL_API_BASE", "http://localhost:11434/v1")
        self._client = None

    def _get_default_model(self) -> Optional[str]:
        """Default to 8B model for optimal local performance."""
        return "qwen3-vl:8b"

    def _resolve_model(self, model: str) -> str:
        """Resolve model aliases to canonical names."""
        # First check direct alias
        if model in self.ALIASES:
            return self.ALIASES[model]
        # Check if it's already a valid model name
        if model in self.MODEL_CAPS:
            return model
        # Try common variations
        variations = [
            model.replace("-", ":"),  # qwen3-vl-8b -> qwen3-vl:8b
            model.replace(":", "-"),  # qwen3-vl:8b -> qwen3-vl-8b
            f"qwen3-vl:{model}",       # 8b -> qwen3-vl:8b
            f"qwen3-vl-{model}",       # 8b -> qwen3-vl-8b
        ]
        for var in variations:
            if var in self.MODEL_CAPS:
                return var
            if var in self.ALIASES:
                return self.ALIASES[var]
        return model

    def get_capabilities(self, model: str = "") -> ProviderCapabilities:
        """Return capabilities for Qwen3-VL models."""
        resolved = self._resolve_model(model)
        caps = self.MODEL_CAPS.get(resolved, self.MODEL_CAPS["qwen3-vl-8b-instruct"])
        
        modalities = [Modality.TEXT]
        if caps.get("vision"):
            modalities.append(Modality.IMAGE)

        return ProviderCapabilities(
            text_generation=True,
            streaming=True,
            tool_calling=caps.get("tools", True),
            vision=caps.get("vision", True),
            json_mode=caps.get("json", True),
            structured_output=caps.get("structured", True),
            max_context=caps.get("ctx", 256000),
            max_output=8192,
            supported_modalities=modalities,
            batch_api=False,
            fine_tuning=False,
        )

    def list_models(self) -> List[Dict[str, Any]]:
        """List available Qwen3-VL models with capabilities."""
        return [
            {
                "id": "qwen3-vl:8b",
                "provider": "qwen3vl",
                "capabilities": {
                    "vision": 0.85,
                    "ui_generation": 0.80,
                    "document_parsing": 0.82,
                    "visual_grounding": 0.78,
                },
                "notes": "Best for local deployment. 6GB VRAM.",
                "ollama_compatible": True,
            },
            {
                "id": "qwen3-vl:4b",
                "provider": "qwen3vl",
                "capabilities": {
                    "vision": 0.75,
                    "ui_generation": 0.70,
                    "document_parsing": 0.72,
                    "visual_grounding": 0.68,
                },
                "notes": "Edge deployment. 3GB VRAM.",
                "ollama_compatible": True,
            },
            {
                "id": "qwen3-vl-32b-instruct",
                "provider": "qwen3vl",
                "capabilities": {
                    "vision": 0.92,
                    "ui_generation": 0.90,
                    "document_parsing": 0.91,
                    "visual_grounding": 0.88,
                },
                "notes": "Balanced performance. ~70GB VRAM.",
                "ollama_compatible": False,
            },
            {
                "id": "qwen3-vl-235b-a22b-instruct",
                "provider": "qwen3vl",
                "capabilities": {
                    "vision": 0.97,
                    "ui_generation": 0.95,
                    "document_parsing": 0.96,
                    "visual_grounding": 0.94,
                },
                "notes": "Best quality. MoE architecture. ~100GB VRAM.",
                "ollama_compatible": False,
            },
        ]

    def get_provider_info(self) -> Dict[str, Any]:
        """Return detailed provider information."""
        return {
            "name": "Qwen3-VL",
            "description": "State-of-the-art vision-language model for UI/code generation",
            "tier": "frontier_lab",
            "region": "China",
            "api_format": "openai",
            "api_base": self.base_url,
            "website": "https://github.com/QwenLM/Qwen3-VL",
            "best_for": [
                "screenshot_to_html_css",
                "ui_design_replication",
                "visual_element_detection",
                "document_parsing",
                "multi_image_comparison",
                "visual_grounding",
            ],
            "benchmarks": {
                "opencompass": 0.776,  # Beats GPT-4o
                "mmmu": 0.676,         # College-level reasoning
                "mathvista": 0.801,    # Visual math
                "docvqa": 0.947,       # Document understanding
                "textvqa": 0.838,      # Text in images
            },
            "supported_resolutions": {
                "max_pixels": 1800000,  # 1.8M pixels
                "dynamic_resolution": True,
            },
            "special_features": [
                "visual_coding_boost",
                "precise_object_grounding",
                "multi_image_comparison",
                "long_context_video",
            ],
        }

    def get_vision_prompt_template(self, task_type: str = "ui_generation") -> str:
        """Get optimized prompts for vision tasks."""
        templates = {
            "ui_generation": """Analyze this UI design image and generate production-ready HTML/CSS/JS code.

Requirements:
1. Replicate the design with pixel-perfect precision
2. Use modern CSS (Flexbox/Grid) for layout
3. Include responsive breakpoints
4. Match colors exactly (provide hex values)
5. Match typography (font families, sizes, weights)
6. Add hover/active states for interactive elements
7. Include ARIA labels for accessibility

Output format:
1. Visual Analysis (describe what you see)
2. Color Palette (extract all colors)
3. Typography (fonts and sizes)
4. Component Structure (HTML)
5. Styling (CSS)
6. Interactions (JavaScript if needed)

Generate complete, production-ready code.""",

            "design_comparison": """Compare these two images and identify all differences.

Image 1: Reference design
Image 2: Current implementation

Analyze:
1. Layout differences (spacing, alignment)
2. Color differences
3. Typography differences
4. Missing elements
5. Extra elements
6. Sizing discrepancies

Provide specific, actionable feedback for fixing the implementation.""",

            "element_detection": """Identify and locate all UI elements in this screenshot.

For each element:
1. Element type (button, input, text, image, etc.)
2. Bounding box coordinates [[x1, y1, x2, y2]]
3. Text content (if any)
4. CSS properties (if visible)
5. Interactive state (normal, hover, disabled)

Format: Structured list with coordinates for automation.""",

            "document_parsing": """Extract all text and structure from this document image.

Preserve:
1. Document hierarchy (headings, sections)
2. Text formatting (bold, italic, lists)
3. Tables (structure and content)
4. Layout information
5. Metadata (page numbers, headers, footers)

Output: Structured markdown with layout annotations.""",
        }
        return templates.get(task_type, templates["ui_generation"])
