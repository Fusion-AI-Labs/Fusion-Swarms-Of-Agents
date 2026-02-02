"""
Configuration for the swarm orchestration system.
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional


# Ollama defaults
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "120"))

# Worker execution timeouts (seconds)
WORKER_TIMEOUT = int(os.environ.get("SWARM_WORKER_TIMEOUT", "300"))
GEMINI_TIMEOUT = int(os.environ.get("SWARM_GEMINI_TIMEOUT", "180"))
OPENCODE_TIMEOUT = int(os.environ.get("SWARM_OPENCODE_TIMEOUT", "180"))

# Execution-level timeout (seconds). 0 = no limit.
EXECUTION_TIMEOUT = int(os.environ.get("SWARM_EXECUTION_TIMEOUT", "600"))

# Review loop
MAX_FIX_ATTEMPTS = 3

# OpenCode working models file
OPENCODE_MODELS_FILE = Path.home() / "opencode-working-models.txt"


def get_ollama_host() -> str:
    return OLLAMA_HOST


def is_gemini_available() -> bool:
    return shutil.which("gemini") is not None


def is_opencode_available() -> bool:
    return shutil.which("opencode") is not None


def get_opencode_models() -> List[str]:
    """Read available OpenCode models from the working-models file."""
    if not OPENCODE_MODELS_FILE.exists():
        return []
    try:
        lines = OPENCODE_MODELS_FILE.read_text().strip().splitlines()
        return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]
    except Exception:
        return []


def get_worker_availability() -> Dict[str, bool]:
    """Check which worker types are available."""
    return {
        "claude": True,  # always available
        "ollama": True,  # we check connectivity at call time
        "gemini": is_gemini_available(),
        "opencode": is_opencode_available(),
    }


def get_available_providers() -> Dict[str, Dict]:
    """Get all available LLM provider adapters with API key status.

    Returns dict of {provider_name: {"has_key": bool, "models": [...]}}.
    """
    try:
        from python.mcp_hub.provider_mcp_bridge import _discover_providers, _check_api_key
        providers = _discover_providers()
        result = {}
        for name, cls in providers.items():
            models = list(cls.MODEL_CAPS.keys()) if hasattr(cls, "MODEL_CAPS") else []
            result[name] = {
                "has_key": _check_api_key(name),
                "models": models,
            }
        return result
    except Exception:
        return {}
