"""
Agent Router - Rule-based task-to-agent dispatch.

Routes incoming tasks to the most appropriate subagent based on
configurable rules, task analysis, and agent capabilities.

Optimized with:
- Pre-compiled regex patterns (avoid recompilation per route)
- LRU cache for repeated task signatures
- Circuit breaker per agent to skip failing agents
- Keyword index for O(1) initial filtering
"""

import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Dict, List, Optional, Pattern

from python.helpers.circuit_breaker import get_circuit_breaker, CircuitBreaker

logger = logging.getLogger("FusionAgentRouter")


@dataclass
class RoutingRule:
    """A rule for routing tasks to agents."""
    name: str
    agent: str
    priority: int = 0
    patterns: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    tools_required: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    # Pre-compiled patterns (set during registration)
    _compiled: List[re.Pattern] = field(default_factory=list, repr=False)

    def __post_init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        """Pre-compile regex patterns for fast matching."""
        self._compiled = []
        for p in self.patterns:
            try:
                self._compiled.append(re.compile(p))
            except re.error as e:
                logger.warning(f"Invalid pattern '{p}' in rule '{self.name}': {e}")


class AgentRouter:
    """
    Rule-based router that dispatches tasks to appropriate subagents.

    Rules are evaluated in priority order. First match wins.
    Uses circuit breakers to skip agents that are failing.
    """

    def __init__(self):
        self._rules: List[RoutingRule] = []
        self._keyword_index: Dict[str, List[RoutingRule]] = {}
        self._agent_breakers: Dict[str, CircuitBreaker] = {}
        self._register_defaults()

    def _register_defaults(self):
        """Register default routing rules."""
        defaults = [
            RoutingRule(
                name="verify_code",
                agent="verifier",
                priority=90,
                keywords=["verify", "lint", "check", "test", "validate"],
                patterns=[r"(?i)(run|check|verify)\s+(tests?|lints?|types?)"],
            ),
            RoutingRule(
                name="review_code",
                agent="code_reviewer",
                priority=85,
                keywords=["review", "critique", "assess"],
                patterns=[r"(?i)(review|critique)\s+(this|the|my)\s+(code|changes?|pr)"],
            ),
            RoutingRule(
                name="explore_codebase",
                agent="explorer",
                priority=80,
                keywords=["explore", "find", "search", "where", "how does"],
                patterns=[r"(?i)(find|search|where|locate)\s+.*(file|function|class|module)"],
            ),
            RoutingRule(
                name="browser_task",
                agent="browser",
                priority=75,
                keywords=["browse", "screenshot", "navigate", "click", "webpage"],
                patterns=[r"(?i)(open|navigate|browse|screenshot|click)\s+"],
            ),
        ]
        for rule in defaults:
            self.add_rule(rule)

    def _build_keyword_index(self):
        """Build inverted index: keyword -> [rules]."""
        self._keyword_index.clear()
        for rule in self._rules:
            if not rule.enabled:
                continue
            for kw in rule.keywords:
                self._keyword_index.setdefault(kw, []).append(rule)

    def add_rule(self, rule: RoutingRule):
        """Add a routing rule."""
        self._rules.append(rule)
        self._rules.sort(key=lambda r: -r.priority)
        self._build_keyword_index()
        # Clear route cache when rules change
        self._route_cached.cache_clear()

    def remove_rule(self, name: str) -> bool:
        """Remove a routing rule by name."""
        before = len(self._rules)
        self._rules = [r for r in self._rules if r.name != name]
        removed = len(self._rules) < before
        if removed:
            self._build_keyword_index()
            self._route_cached.cache_clear()
        return removed

    def _get_agent_breaker(self, agent: str) -> CircuitBreaker:
        """Get circuit breaker for an agent."""
        if agent not in self._agent_breakers:
            self._agent_breakers[agent] = get_circuit_breaker(
                f"agent_router:{agent}",
                failure_threshold=3,
                recovery_timeout_s=60.0,
            )
        return self._agent_breakers[agent]

    @staticmethod
    def _task_signature(task: str) -> str:
        """Create a cache key from task text (first 8 words lowercase)."""
        words = task.lower().split()[:8]
        return " ".join(words)

    @lru_cache(maxsize=256)
    def _route_cached(self, sig: str) -> Optional[str]:
        """Cache-backed route lookup by task signature."""
        return self._route_inner(sig)

    def _route_inner(self, task_lower: str) -> Optional[str]:
        """Core routing logic without caching."""
        # Phase 1: Fast keyword pre-filter to find candidate rules
        candidate_rules = set()
        for word in task_lower.split():
            if word in self._keyword_index:
                for rule in self._keyword_index[word]:
                    candidate_rules.add(id(rule))

        for rule in self._rules:
            if not rule.enabled:
                continue

            # Check keyword match (use index hit or fallback)
            keyword_match = id(rule) in candidate_rules if rule.keywords else False

            # Check pre-compiled pattern match
            pattern_match = False
            if rule._compiled:
                for compiled_pat in rule._compiled:
                    if compiled_pat.search(task_lower):
                        pattern_match = True
                        break

            if not (keyword_match or pattern_match):
                continue

            # Check agent health via circuit breaker
            breaker = self._get_agent_breaker(rule.agent)
            if not breaker.can_execute():
                logger.debug(f"Agent '{rule.agent}' circuit open, skipping rule '{rule.name}'")
                continue

            return rule.agent

        return None

    def route(self, task: str, context: Dict[str, Any] = None) -> Optional[str]:
        """
        Route a task to the best matching agent.

        Returns the agent name or None if no match.
        Uses LRU cache for repeated task signatures.
        """
        context = context or {}

        # Use cache for context-free routing
        if not context:
            sig = self._task_signature(task)
            result = self._route_cached(sig)
        else:
            # Context-dependent routing bypasses cache
            result = self._route_inner(task.lower())
            # Check conditions against context
            if result:
                for rule in self._rules:
                    if rule.agent == result and rule.conditions:
                        for key, value in rule.conditions.items():
                            if context.get(key) != value:
                                result = None
                                break
                        break

        if result:
            logger.debug(f"Task routed to '{result}'")
        return result

    def report_agent_success(self, agent: str):
        """Report that an agent completed a task successfully."""
        breaker = self._get_agent_breaker(agent)
        breaker.record_success()

    def report_agent_failure(self, agent: str):
        """Report that an agent failed a task."""
        breaker = self._get_agent_breaker(agent)
        breaker.record_failure()

    def route_with_details(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Route a task and return detailed match info."""
        context = context or {}
        agent = self.route(task, context)
        if agent:
            breaker = self._get_agent_breaker(agent)
            return {
                "agent": agent,
                "matched": True,
                "task": task,
                "agent_health": breaker.state.value,
            }
        return {
            "agent": None,
            "matched": False,
            "task": task,
            "available_agents": [r.agent for r in self._rules if r.enabled],
        }

    def list_rules(self) -> List[Dict[str, Any]]:
        """List all routing rules with agent health info."""
        return [
            {
                "name": r.name,
                "agent": r.agent,
                "priority": r.priority,
                "keywords": r.keywords,
                "enabled": r.enabled,
                "agent_health": self._get_agent_breaker(r.agent).state.value,
            }
            for r in self._rules
        ]

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get routing cache statistics."""
        info = self._route_cached.cache_info()
        return {
            "hits": info.hits,
            "misses": info.misses,
            "size": info.currsize,
            "maxsize": info.maxsize,
            "hit_rate": info.hits / max(info.hits + info.misses, 1),
        }


# Singleton
_router: Optional[AgentRouter] = None


def get_agent_router() -> AgentRouter:
    global _router
    if _router is None:
        _router = AgentRouter()
    return _router
