"""
Hooks System for Fusion Swarms.

Hooks allow custom logic to run before/after tool executions,
agent actions, and system events. Hooks are ordered by precedence.
"""

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Awaitable

logger = logging.getLogger("FusionHooks")


@dataclass
class Hook:
    """A hook that runs at a specific point."""
    name: str
    event: str  # "before_tool", "after_tool", "before_agent", "after_agent", "on_error", "on_message"
    handler: Callable[..., Awaitable[Optional[Dict]]]
    precedence: int = 0  # Higher = runs first
    enabled: bool = True


# Global hook registry
_hooks: Dict[str, List[Hook]] = {}


def register_hook(name: str, event: str, precedence: int = 0):
    """Decorator to register a hook."""
    def decorator(fn):
        hook = Hook(name=name, event=event, handler=fn, precedence=precedence)
        if event not in _hooks:
            _hooks[event] = []
        _hooks[event].append(hook)
        _hooks[event].sort(key=lambda h: -h.precedence)
        return fn
    return decorator


async def run_hooks(event: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """Run all hooks for an event. Returns merged context."""
    ctx = context or {}
    hooks = _hooks.get(event, [])

    for hook in hooks:
        if not hook.enabled:
            continue
        try:
            result = await hook.handler(**ctx)
            if result and isinstance(result, dict):
                ctx.update(result)
        except Exception as e:
            logger.error(f"Hook '{hook.name}' failed: {e}")
            ctx["hook_error"] = str(e)

    return ctx


def list_hooks(event: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all registered hooks."""
    result = []
    for evt, hooks in _hooks.items():
        if event and evt != event:
            continue
        for hook in hooks:
            result.append({
                "name": hook.name,
                "event": hook.event,
                "precedence": hook.precedence,
                "enabled": hook.enabled,
            })
    return result


def enable_hook(name: str, enabled: bool = True):
    """Enable or disable a hook by name."""
    for hooks in _hooks.values():
        for hook in hooks:
            if hook.name == name:
                hook.enabled = enabled
                return True
    return False


class RuleLayer(Enum):
    """Rule precedence layers (higher value = higher priority)."""
    SYSTEM = 0       # System-level built-in rules
    PROJECT = 10     # Project-level rules (.fusion/rules)
    AGENT = 20       # Agent-specific rules
    USER = 30        # User overrides


def set_hook_layer(name: str, layer: "RuleLayer"):
    """Set the rule layer for a hook, adjusting its precedence."""
    for hooks in _hooks.values():
        for hook in hooks:
            if hook.name == name:
                hook.precedence = layer.value * 100 + (hook.precedence % 100)
                return True
    return False


def resolve_precedence(event: str) -> List[Dict[str, Any]]:
    """
    Resolve hook execution order for an event using rule layers.

    Hooks are sorted by: layer (descending), then precedence (descending).
    """
    hooks = _hooks.get(event, [])
    sorted_hooks = sorted(hooks, key=lambda h: -h.precedence)
    return [
        {
            "name": h.name,
            "event": h.event,
            "precedence": h.precedence,
            "layer": _get_layer_name(h.precedence),
            "enabled": h.enabled,
        }
        for h in sorted_hooks
    ]


def _get_layer_name(precedence: int) -> str:
    """Get the layer name from a precedence value."""
    layer_value = precedence // 100
    for layer in RuleLayer:
        if layer.value == layer_value:
            return layer.name.lower()
    return "unknown"


# Built-in hooks

@register_hook("audit_before_tool", "before_tool", precedence=100)
async def audit_before_tool(**kwargs) -> Optional[Dict]:
    """Log tool invocation to audit trail."""
    tool_name = kwargs.get("tool_name", "unknown")
    logger.debug(f"Tool invoked: {tool_name}")
    return None


@register_hook("permission_check", "before_tool", precedence=90)
async def permission_check(**kwargs) -> Optional[Dict]:
    """Check permissions before tool execution."""
    from python.security.permissions import get_policy
    policy = get_policy()
    tool_name = kwargs.get("tool_name", "")
    args = kwargs.get("args", {})
    allowed, reason = policy.check_tool(tool_name, args)
    if not allowed:
        return {"blocked": True, "reason": reason}
    return None


@register_hook("secrets_mask", "after_tool", precedence=100)
async def secrets_mask(**kwargs) -> Optional[Dict]:
    """Mask secrets in tool output."""
    from python.security.permissions import get_secrets_protection
    protection = get_secrets_protection()
    result = kwargs.get("result", "")
    if isinstance(result, str):
        return {"result": protection.mask(result)}
    return None
