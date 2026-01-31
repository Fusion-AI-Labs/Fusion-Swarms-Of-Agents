"""
Prompt Template System — PROMPT-001 through PROMPT-006.

Reusable versioned prompt templates with variable interpolation,
role-based templates, caching, and a built-in library.
"""

import hashlib
import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionPromptTemplates")

try:
    import yaml
except ImportError:
    yaml = None


@dataclass
class PromptTemplate:
    """A reusable prompt template."""
    name: str
    content: str  # Template text with {{variable}} placeholders
    role: str = "user"  # "system", "developer", "user"
    version: str = "1.0"
    description: str = ""
    required_vars: List[str] = field(default_factory=list)
    optional_vars: Dict[str, str] = field(default_factory=dict)  # var -> default value
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.required_vars:
            self.required_vars = self._extract_vars()

    def _extract_vars(self) -> List[str]:
        """Extract {{variable}} placeholders from content."""
        return list(set(re.findall(r"\{\{(\w+)\}\}", self.content)))


# --- PROMPT-001 & PROMPT-002: Template Registry + Variable Interpolation ---

class TemplateRegistry:
    """
    Store, retrieve, and render prompt templates.

    Templates can be loaded from YAML files, registered programmatically,
    or pulled from the built-in library.
    """

    def __init__(self, storage_dir: Optional[str] = None):
        self._templates: Dict[str, Dict[str, PromptTemplate]] = {}  # name -> {version -> template}
        self._cache: Dict[str, str] = {}
        self._cache_times: Dict[str, float] = {}
        self._storage_dir = storage_dir

    def register(self, template: PromptTemplate):
        """Register a template."""
        if template.name not in self._templates:
            self._templates[template.name] = {}
        self._templates[template.name][template.version] = template
        logger.debug(f"Registered template: {template.name} v{template.version}")

    def get(self, name: str, version: Optional[str] = None) -> Optional[PromptTemplate]:
        """Get a template by name, optionally pinning a version."""
        versions = self._templates.get(name)
        if not versions:
            return None
        if version:
            return versions.get(version)
        latest = max(versions.keys())
        return versions[latest]

    def render(self, name: str, variables: Dict[str, str] = None, version: Optional[str] = None) -> str:
        """
        Render a template with variable substitution.

        Validates required variables are present. Uses defaults for optional vars.
        """
        template = self.get(name, version)
        if not template:
            raise ValueError(f"Template not found: {name}")

        variables = variables or {}
        all_vars = {**template.optional_vars, **variables}

        # Validate required vars
        missing = [v for v in template.required_vars if v not in all_vars]
        if missing:
            raise ValueError(f"Missing required variables for '{name}': {missing}")

        result = template.content
        for var, value in all_vars.items():
            result = result.replace(f"{{{{{var}}}}}", str(value))

        return result

    def render_with_role(self, name: str, variables: Dict[str, str] = None, version: Optional[str] = None) -> Dict[str, str]:
        """Render and return with role information."""
        template = self.get(name, version)
        if not template:
            raise ValueError(f"Template not found: {name}")
        return {
            "role": template.role,
            "content": self.render(name, variables, version),
        }

    # --- PROMPT-003: Version Control ---

    def list_versions(self, name: str) -> List[str]:
        """List all versions of a template."""
        return sorted(self._templates.get(name, {}).keys())

    def diff(self, name: str, v1: str, v2: str) -> Dict[str, Any]:
        """Compare two versions of a template."""
        t1 = self.get(name, v1)
        t2 = self.get(name, v2)
        if not t1 or not t2:
            return {"error": "Version not found"}
        import difflib
        d = list(difflib.unified_diff(
            t1.content.splitlines(), t2.content.splitlines(),
            fromfile=f"{name} v{v1}", tofile=f"{name} v{v2}", lineterm="",
        ))
        return {"diff": d, "v1_vars": t1.required_vars, "v2_vars": t2.required_vars}

    # --- PROMPT-004: Prompt Caching ---

    def render_cached(self, name: str, variables: Dict[str, str] = None, ttl: int = 300) -> str:
        """Render with caching. Returns cached version if within TTL."""
        cache_key = hashlib.md5(
            f"{name}:{json.dumps(variables or {}, sort_keys=True)}".encode()
        ).hexdigest()
        now = time.time()
        if cache_key in self._cache and (now - self._cache_times.get(cache_key, 0)) < ttl:
            return self._cache[cache_key]
        result = self.render(name, variables)
        self._cache[cache_key] = result
        self._cache_times[cache_key] = now
        return result

    def clear_cache(self):
        self._cache.clear()
        self._cache_times.clear()

    # --- PROMPT-005: Role Templates ---

    def build_messages(self, templates: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Build a message list from multiple template references.

        Each entry: {"template": "name", "variables": {...}, "version": "1.0"}
        """
        messages = []
        for entry in templates:
            name = entry["template"]
            variables = entry.get("variables", {})
            version = entry.get("version")
            messages.append(self.render_with_role(name, variables, version))
        return messages

    # --- I/O ---

    def load_from_directory(self, directory: str):
        """Load all YAML template files from a directory."""
        if not os.path.exists(directory):
            return
        if yaml is None:
            logger.warning("PyYAML not installed, skipping YAML template loading")
            return
        for f in os.listdir(directory):
            if f.endswith((".yml", ".yaml")):
                self._load_yaml(os.path.join(directory, f))

    def _load_yaml(self, path: str):
        if yaml is None:
            return
        try:
            with open(path, "r") as f:
                data = yaml.safe_load(f)
            if isinstance(data, list):
                for item in data:
                    self._register_from_dict(item)
            elif isinstance(data, dict):
                if "templates" in data:
                    for item in data["templates"]:
                        self._register_from_dict(item)
                else:
                    self._register_from_dict(data)
        except Exception as e:
            logger.error(f"Failed to load template from {path}: {e}")

    def _register_from_dict(self, data: Dict):
        if not isinstance(data, dict) or "name" not in data:
            return
        template = PromptTemplate(
            name=data["name"],
            content=data.get("content", ""),
            role=data.get("role", "user"),
            version=data.get("version", "1.0"),
            description=data.get("description", ""),
            required_vars=data.get("required_vars", []),
            optional_vars=data.get("optional_vars", {}),
            tags=data.get("tags", []),
        )
        self.register(template)

    def list_templates(self) -> List[Dict[str, Any]]:
        result = []
        for name, versions in self._templates.items():
            latest_ver = max(versions.keys())
            t = versions[latest_ver]
            result.append({
                "name": name, "latest_version": latest_ver,
                "role": t.role, "description": t.description,
                "required_vars": t.required_vars, "tags": t.tags,
                "versions": sorted(versions.keys()),
            })
        return result


# --- PROMPT-006: Built-in Template Library ---

def _register_builtins(registry: TemplateRegistry):
    """Register built-in templates for common tasks."""
    builtins = [
        PromptTemplate(
            name="code_review",
            content="Review the following code for bugs, security issues, and improvements:\n\n```{{language}}\n{{code}}\n```\n\nProvide specific, actionable feedback.",
            role="user", description="Code review prompt", tags=["code"],
            required_vars=["language", "code"],
        ),
        PromptTemplate(
            name="summarize",
            content="Summarize the following text in {{length}} sentences:\n\n{{text}}",
            role="user", description="Text summarization", tags=["text"],
            required_vars=["text"], optional_vars={"length": "3"},
        ),
        PromptTemplate(
            name="extract_json",
            content="Extract the following information from the text and return as JSON:\nFields: {{fields}}\n\nText: {{text}}",
            role="user", description="Structured data extraction", tags=["extraction"],
            required_vars=["fields", "text"],
        ),
        PromptTemplate(
            name="translate",
            content="Translate the following text from {{source_lang}} to {{target_lang}}:\n\n{{text}}",
            role="user", description="Translation", tags=["text"],
            required_vars=["text", "target_lang"], optional_vars={"source_lang": "auto-detect"},
        ),
        PromptTemplate(
            name="explain_code",
            content="Explain what this {{language}} code does, line by line:\n\n```{{language}}\n{{code}}\n```",
            role="user", description="Code explanation", tags=["code"],
            required_vars=["language", "code"],
        ),
        PromptTemplate(
            name="system_expert",
            content="You are an expert {{domain}} assistant. {{constraints}}",
            role="system", description="Expert system prompt", tags=["system"],
            required_vars=["domain"], optional_vars={"constraints": "Be concise and accurate."},
        ),
        PromptTemplate(
            name="fix_code",
            content="Fix the following {{language}} code. The error is: {{error}}\n\n```{{language}}\n{{code}}\n```\n\nReturn only the corrected code.",
            role="user", description="Code fix prompt", tags=["code"],
            required_vars=["language", "code", "error"],
        ),
        PromptTemplate(
            name="generate_tests",
            content="Generate unit tests for the following {{language}} code using {{framework}}:\n\n```{{language}}\n{{code}}\n```",
            role="user", description="Test generation", tags=["code", "testing"],
            required_vars=["language", "code"], optional_vars={"framework": "pytest"},
        ),
    ]
    for t in builtins:
        registry.register(t)


# Singleton
_registry: Optional[TemplateRegistry] = None


def get_template_registry() -> TemplateRegistry:
    global _registry
    if _registry is None:
        _registry = TemplateRegistry()
        _register_builtins(_registry)
        _registry.load_from_directory("prompts")
    return _registry
