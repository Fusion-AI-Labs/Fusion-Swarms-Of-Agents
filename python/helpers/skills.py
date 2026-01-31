"""
Skills System for Fusion Swarms.

Skills are reusable, composable agent capabilities that can be
invoked by name. They combine tool calls and logic into higher-level
operations.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Awaitable

logger = logging.getLogger("FusionSkills")


@dataclass
class Skill:
    """A reusable agent skill."""
    name: str
    description: str
    handler: Callable[..., Awaitable[str]]
    tags: List[str] = field(default_factory=list)
    requires_tools: List[str] = field(default_factory=list)
    precedence: int = 0  # Higher = runs first


# Global skill registry
_skills: Dict[str, Skill] = {}


def register_skill(name: str, description: str, tags: List[str] = None,
                   requires_tools: List[str] = None, precedence: int = 0):
    """Decorator to register a skill."""
    def decorator(fn):
        _skills[name] = Skill(
            name=name,
            description=description,
            handler=fn,
            tags=tags or [],
            requires_tools=requires_tools or [],
            precedence=precedence,
        )
        return fn
    return decorator


async def invoke_skill(name: str, **kwargs) -> str:
    """Invoke a skill by name."""
    skill = _skills.get(name)
    if not skill:
        return f"Unknown skill: {name}. Available: {', '.join(_skills.keys())}"
    try:
        return await skill.handler(**kwargs)
    except Exception as e:
        logger.error(f"Skill '{name}' failed: {e}")
        return f"Skill '{name}' error: {e}"


def list_skills(tag: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all registered skills."""
    skills = sorted(_skills.values(), key=lambda s: -s.precedence)
    if tag:
        skills = [s for s in skills if tag in s.tags]
    return [{"name": s.name, "description": s.description, "tags": s.tags} for s in skills]


# Built-in skills

@register_skill("verify", "Run verification checks on the codebase", tags=["code", "quality"], precedence=10)
async def skill_verify(**kwargs) -> str:
    from python.verification.verify_loop import verify
    path = kwargs.get("path", ".")
    language = kwargs.get("language", "python")
    result = await verify(path=path, language=language)
    return f"Verification {'passed' if result.passed else 'failed'}: {result.total_issues} issues, {result.total_fixed} fixed in {result.cycles} cycles"


@register_skill("explore", "Explore and map the codebase", tags=["code", "analysis"])
async def skill_explore(**kwargs) -> str:
    from python.subagents.explorer import Explorer
    explorer = Explorer()
    result = await explorer.execute("overview", path=kwargs.get("path", "."), mode="overview")
    return result.to_text()


@register_skill("review", "Review code changes", tags=["code", "quality"])
async def skill_review(**kwargs) -> str:
    from python.subagents.code_reviewer import CodeReviewer
    reviewer = CodeReviewer()
    result = await reviewer.execute("review diff", mode="diff", path=kwargs.get("path", "."))
    return result.to_text()


@register_skill("checkpoint", "Create a named checkpoint", tags=["git", "safety"])
async def skill_checkpoint(**kwargs) -> str:
    from python.helpers.git_checkpoint import create_checkpoint
    name = kwargs.get("name", "auto")
    result = create_checkpoint(name)
    return f"Checkpoint {'created' if result['success'] else 'failed'}: {result.get('tag', result.get('error', ''))}"


@register_skill("deploy", "Deploy to an environment", tags=["deploy"])
async def skill_deploy(**kwargs) -> str:
    from python.deployment.deploy import get_deployment_manager
    manager = get_deployment_manager()
    env = kwargs.get("environment", "dev")
    dep = await manager.deploy(env)
    return f"Deployment {dep.id}: {dep.status}\n" + "\n".join(dep.logs[-5:])
