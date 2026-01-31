"""
Custom Subagent Loader - Dynamic loading of subagents from YAML/Python.

Allows users to define custom subagents via configuration files
or Python modules that are loaded at runtime.
"""

import importlib
import importlib.util
import logging
import os
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None

from python.subagents.base_subagent import (
    BaseSubagent,
    SubagentResult,
    _REGISTRY,
    register_subagent,
)

logger = logging.getLogger("FusionCustomLoader")


class DynamicSubagent(BaseSubagent):
    """A subagent dynamically created from YAML configuration."""

    def __init__(self, agent=None, config: Dict[str, Any] = None):
        super().__init__(agent=agent, config=config)
        self._name = config.get("name", "Custom Agent") if config else "Custom Agent"
        self._role = config.get("role", "Custom task execution") if config else "Custom task execution"
        self._tools_list = config.get("tools", []) if config else []
        self._system_prompt = config.get("system_prompt", "") if config else ""
        self._steps = config.get("steps", []) if config else []

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> str:
        return self._role

    @property
    def tools(self) -> List[str]:
        return self._tools_list

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Execute the custom subagent's task using configured steps."""
        self.log(f"Executing task: {task}")
        results = []

        if self._steps:
            for step in self._steps:
                tool = step.get("tool")
                args = step.get("args", {})
                # Interpolate task into args
                for k, v in args.items():
                    if isinstance(v, str) and "{task}" in v:
                        args[k] = v.replace("{task}", task)
                if tool:
                    result = await self._run_tool(tool, **args)
                    results.append(result)

        return SubagentResult(
            success=all(r.get("error") is None for r in results) if results else True,
            summary=f"Custom agent '{self._name}' completed task",
            details={"steps_run": len(results), "results": results},
        )


class CustomSubagentLoader:
    """Loads custom subagents from YAML files and Python modules."""

    def __init__(self, search_paths: List[str] = None):
        self.search_paths = search_paths or [
            "agents/custom",
            ".fusion/agents",
            os.path.expanduser("~/.fusion/agents"),
        ]

    def load_all(self) -> List[str]:
        """Discover and load all custom subagents. Returns list of loaded names."""
        loaded = []
        for path in self.search_paths:
            if not os.path.exists(path):
                continue
            # Load YAML definitions
            for f in os.listdir(path):
                fp = os.path.join(path, f)
                if f.endswith((".yml", ".yaml")):
                    name = self._load_yaml(fp)
                    if name:
                        loaded.append(name)
                elif f.endswith(".py") and not f.startswith("_"):
                    name = self._load_python(fp)
                    if name:
                        loaded.append(name)
        if loaded:
            logger.info(f"Loaded {len(loaded)} custom subagents: {loaded}")
        return loaded

    def _load_yaml(self, path: str) -> Optional[str]:
        """Load a subagent from a YAML definition file."""
        if yaml is None:
            logger.warning("PyYAML not installed, skipping YAML agent loading")
            return None
        try:
            with open(path, "r") as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict):
                return None
            name = data.get("name", "").lower().replace(" ", "_")
            if not name:
                return None

            # Create a factory class for this config
            config = data

            def factory(agent=None, cfg=None):
                merged = {**config, **(cfg or {})}
                return DynamicSubagent(agent=agent, config=merged)

            _REGISTRY[name] = factory
            logger.info(f"Loaded YAML subagent: {name} from {path}")
            return name
        except Exception as e:
            logger.error(f"Failed to load YAML subagent from {path}: {e}")
            return None

    def _load_python(self, path: str) -> Optional[str]:
        """Load a subagent from a Python module."""
        try:
            module_name = os.path.basename(path).replace(".py", "")
            spec = importlib.util.spec_from_file_location(
                f"custom_agent_{module_name}", path
            )
            if not spec or not spec.loader:
                return None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Look for BaseSubagent subclasses
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type)
                    and issubclass(attr, BaseSubagent)
                    and attr is not BaseSubagent
                ):
                    name = attr_name.lower()
                    _REGISTRY[name] = attr
                    logger.info(f"Loaded Python subagent: {name} from {path}")
                    return name
            return None
        except Exception as e:
            logger.error(f"Failed to load Python subagent from {path}: {e}")
            return None

    def load_from_config(self, config: Dict[str, Any]) -> Optional[str]:
        """Load a subagent directly from a config dict."""
        name = config.get("name", "").lower().replace(" ", "_")
        if not name:
            return None

        def factory(agent=None, cfg=None):
            merged = {**config, **(cfg or {})}
            return DynamicSubagent(agent=agent, config=merged)

        _REGISTRY[name] = factory
        return name


# Singleton loader
_loader: Optional[CustomSubagentLoader] = None


def get_custom_loader() -> CustomSubagentLoader:
    global _loader
    if _loader is None:
        _loader = CustomSubagentLoader()
    return _loader
