"""
Prompt Templates API — REST endpoints for CRUD operations on prompt templates.

Provides HTTP endpoints for creating, reading, updating, deleting prompt
templates, version history tracking, rollback, and a built-in template library.
"""

import logging
import time
import uuid
from typing import Any, Dict, List

logger = logging.getLogger("FusionPromptsAPI")

# In-memory storage (would be persisted in production)
_templates: Dict[str, Dict[str, Any]] = {}
_template_versions: Dict[str, List[Dict[str, Any]]] = {}


def register_prompt_routes(app):
    """Register prompt template API routes."""

    @app.route("/api/prompts/list", methods=["GET"])
    async def prompts_list():
        """List all prompt templates."""
        templates = list(_templates.values())
        return {"templates": templates, "count": len(templates)}

    @app.route("/api/prompts/<template_id>", methods=["GET"])
    async def prompts_get(template_id: str):
        """Get a single prompt template by ID."""
        template = _templates.get(template_id)
        if not template:
            return {"error": "Template not found", "id": template_id}, 404
        return {"template": template}

    @app.route("/api/prompts", methods=["POST"])
    async def prompts_create():
        """Create a new prompt template."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        template_id = str(uuid.uuid4())[:8]
        now = time.time()
        template = {
            "id": template_id,
            "name": data.get("name", "Untitled"),
            "description": data.get("description", ""),
            "content": data.get("content", ""),
            "category": data.get("category", "custom"),
            "variables": data.get("variables", []),
            "version": 1,
            "created_at": now,
            "updated_at": now,
        }
        _templates[template_id] = template
        _template_versions[template_id] = [{"version": 1, "content": template["content"], "timestamp": now}]
        return {"status": "created", "template": template}, 201

    @app.route("/api/prompts/<template_id>", methods=["PUT"])
    async def prompts_update(template_id: str):
        """Update an existing prompt template."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        template = _templates.get(template_id)
        if not template:
            return {"error": "Template not found", "id": template_id}, 404
        now = time.time()
        new_version = template["version"] + 1
        if "name" in data:
            template["name"] = data["name"]
        if "description" in data:
            template["description"] = data["description"]
        if "content" in data:
            template["content"] = data["content"]
        if "category" in data:
            template["category"] = data["category"]
        if "variables" in data:
            template["variables"] = data["variables"]
        template["version"] = new_version
        template["updated_at"] = now
        _templates[template_id] = template
        if template_id not in _template_versions:
            _template_versions[template_id] = []
        _template_versions[template_id].append({
            "version": new_version,
            "content": template["content"],
            "timestamp": now,
        })
        return {"status": "updated", "template": template}

    @app.route("/api/prompts/<template_id>", methods=["DELETE"])
    async def prompts_delete(template_id: str):
        """Delete a prompt template."""
        if template_id not in _templates:
            return {"error": "Template not found", "id": template_id}, 404
        del _templates[template_id]
        _template_versions.pop(template_id, None)
        return {"status": "deleted", "id": template_id}

    @app.route("/api/prompts/<template_id>/versions", methods=["GET"])
    async def prompts_versions(template_id: str):
        """Get version history for a prompt template."""
        if template_id not in _templates:
            return {"error": "Template not found", "id": template_id}, 404
        versions = _template_versions.get(template_id, [])
        return {"id": template_id, "versions": versions, "count": len(versions)}

    @app.route("/api/prompts/<template_id>/rollback", methods=["POST"])
    async def prompts_rollback(template_id: str):
        """Rollback a prompt template to a specific version."""
        from flask import request
        data = request.json if hasattr(request, 'json') else {}
        template = _templates.get(template_id)
        if not template:
            return {"error": "Template not found", "id": template_id}, 404
        target_version = data.get("version")
        if target_version is None:
            return {"error": "Missing 'version' in request body"}, 400
        versions = _template_versions.get(template_id, [])
        target = None
        for v in versions:
            if v["version"] == target_version:
                target = v
                break
        if not target:
            return {"error": f"Version {target_version} not found", "id": template_id}, 404
        now = time.time()
        new_version = template["version"] + 1
        template["content"] = target["content"]
        template["version"] = new_version
        template["updated_at"] = now
        _templates[template_id] = template
        _template_versions[template_id].append({
            "version": new_version,
            "content": target["content"],
            "timestamp": now,
        })
        return {"status": "rolled_back", "template": template, "from_version": target_version}

    @app.route("/api/prompts/library", methods=["GET"])
    async def prompts_library():
        """Get the built-in prompt template library."""
        return {"library": _builtin_library(), "count": len(_builtin_library())}

    logger.info("Prompt template API routes registered")


def _builtin_library() -> List[Dict[str, Any]]:
    """Built-in prompt template library."""
    return [
        {
            "id": "lib-system-prompt",
            "name": "System Prompt",
            "category": "system",
            "description": "Base system prompt template for agent identity and behavior",
            "content": (
                "You are {{agent_name}}, a helpful AI assistant.\n"
                "Your role: {{role_description}}\n"
                "Respond in a {{tone}} tone. Follow these rules:\n"
                "{{rules}}"
            ),
            "variables": ["agent_name", "role_description", "tone", "rules"],
        },
        {
            "id": "lib-task-decomposition",
            "name": "Task Decomposition",
            "category": "planning",
            "description": "Break complex tasks into ordered sub-tasks with dependencies",
            "content": (
                "Decompose the following task into clear, actionable sub-tasks:\n\n"
                "Task: {{task_description}}\n\n"
                "For each sub-task provide:\n"
                "1. A short title\n"
                "2. Description of what needs to be done\n"
                "3. Dependencies (which sub-tasks must complete first)\n"
                "4. Estimated complexity: low / medium / high\n"
                "5. Suggested worker type: {{available_workers}}"
            ),
            "variables": ["task_description", "available_workers"],
        },
        {
            "id": "lib-code-review",
            "name": "Code Review",
            "category": "review",
            "description": "Structured code review with severity ratings and suggestions",
            "content": (
                "Review the following {{language}} code for:\n"
                "- Correctness and bugs\n"
                "- Security vulnerabilities\n"
                "- Performance issues\n"
                "- Code style and readability\n"
                "- Test coverage gaps\n\n"
                "Code:\n```{{language}}\n{{code}}\n```\n\n"
                "For each finding, provide:\n"
                "- Severity: critical / warning / info\n"
                "- Line number(s)\n"
                "- Description\n"
                "- Suggested fix"
            ),
            "variables": ["language", "code"],
        },
        {
            "id": "lib-summarization",
            "name": "Summarization",
            "category": "utility",
            "description": "Summarize text at configurable detail levels",
            "content": (
                "Summarize the following text.\n\n"
                "Detail level: {{detail_level}}\n"
                "Format: {{output_format}}\n"
                "Max length: {{max_length}} words\n\n"
                "Text:\n{{text}}"
            ),
            "variables": ["detail_level", "output_format", "max_length", "text"],
        },
        {
            "id": "lib-translation",
            "name": "Translation",
            "category": "utility",
            "description": "Translate text between languages preserving tone and context",
            "content": (
                "Translate the following text from {{source_language}} to {{target_language}}.\n\n"
                "Preserve the original tone and meaning.\n"
                "If technical terms have standard translations in {{target_language}}, use them.\n\n"
                "Text:\n{{text}}"
            ),
            "variables": ["source_language", "target_language", "text"],
        },
        {
            "id": "lib-creative-writing",
            "name": "Creative Writing",
            "category": "creative",
            "description": "Generate creative content with configurable style and constraints",
            "content": (
                "Write a {{content_type}} with the following parameters:\n\n"
                "Topic: {{topic}}\n"
                "Style: {{style}}\n"
                "Tone: {{tone}}\n"
                "Length: {{length}}\n"
                "Audience: {{audience}}\n\n"
                "Additional instructions:\n{{instructions}}"
            ),
            "variables": ["content_type", "topic", "style", "tone", "length", "audience", "instructions"],
        },
    ]
