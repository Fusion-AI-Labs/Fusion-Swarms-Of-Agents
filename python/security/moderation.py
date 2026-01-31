"""
Content Moderation Pipeline — MOD-001 through MOD-007.

Multi-layer input/output moderation with category detection,
PII redaction, custom rules, API bridges, and audit trails.
"""

import hashlib
import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("FusionModeration")


class ModerationAction(Enum):
    """Action to take when content is flagged."""
    ALLOW = "allow"
    WARN = "warn"
    REDACT = "redact"
    BLOCK = "block"


class ContentCategory(Enum):
    """Content categories for moderation."""
    HATE = "hate"
    HARASSMENT = "harassment"
    VIOLENCE = "violence"
    SEXUAL = "sexual"
    SELF_HARM = "self_harm"
    ILLEGAL = "illegal"
    PII = "pii"
    CUSTOM = "custom"


@dataclass
class ModerationResult:
    """Result of a moderation check."""
    flagged: bool = False
    action: ModerationAction = ModerationAction.ALLOW
    categories: List[str] = field(default_factory=list)
    scores: Dict[str, float] = field(default_factory=dict)
    redacted_text: Optional[str] = None
    original_text: Optional[str] = None
    explanation: str = ""
    rule_name: str = ""


@dataclass
class ModerationRule:
    """A custom moderation rule."""
    name: str
    patterns: List[str] = field(default_factory=list)  # Regex patterns
    keywords: List[str] = field(default_factory=list)
    category: str = "custom"
    action: ModerationAction = ModerationAction.BLOCK
    enabled: bool = True


@dataclass
class AuditEntry:
    """Audit log entry for moderation decisions."""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    direction: str = ""  # "input" or "output"
    flagged: bool = False
    action: str = ""
    categories: List[str] = field(default_factory=list)
    text_hash: str = ""  # Hash of text (don't store raw text)
    rule: str = ""


# --- PII Patterns (MOD-004) ---

PII_PATTERNS = {
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "phone_us": r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
    "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "api_key_generic": r"\b(?:sk|pk|api|key|token|secret|password)[-_]?[A-Za-z0-9]{20,}\b",
    "aws_key": r"\bAKIA[0-9A-Z]{16}\b",
    "jwt": r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
}

# --- Keyword-based category detection (MOD-003) ---

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "hate": ["racial slur", "hate speech", "white supremac", "nazi"],
    "harassment": ["kill yourself", "kys", "doxx", "swat"],
    "violence": ["bomb threat", "mass shooting", "how to make a bomb"],
    "self_harm": ["suicide method", "how to kill myself", "self harm instruction"],
    "illegal": ["hack into", "steal credit card", "counterfeit", "illegal drug synthesis"],
}


class ModerationPipeline:
    """
    Multi-layer content moderation pipeline.

    Screens input before sending to models and output before returning to users.
    """

    def __init__(self):
        self._rules: List[ModerationRule] = []
        self._audit_log: List[AuditEntry] = []
        self._max_audit: int = 10000
        self._pii_enabled: bool = True
        self._category_enabled: bool = True
        self._api_bridge: Optional[Callable] = None

    # --- MOD-001 & MOD-002: Input/Output Moderation ---

    async def moderate_input(self, text: str) -> ModerationResult:
        """Screen user input before sending to model."""
        return await self._moderate(text, direction="input")

    async def moderate_output(self, text: str) -> ModerationResult:
        """Screen model output before returning to user."""
        return await self._moderate(text, direction="output")

    async def _moderate(self, text: str, direction: str) -> ModerationResult:
        results: List[ModerationResult] = []

        # Layer 1: Custom rules (MOD-005)
        rule_result = self._check_custom_rules(text)
        if rule_result.flagged:
            results.append(rule_result)

        # Layer 2: Category detection (MOD-003)
        if self._category_enabled:
            cat_result = self._check_categories(text)
            if cat_result.flagged:
                results.append(cat_result)

        # Layer 3: PII detection (MOD-004)
        if self._pii_enabled:
            pii_result = self._check_pii(text)
            if pii_result.flagged:
                results.append(pii_result)

        # Layer 4: External API bridge (MOD-006)
        if self._api_bridge:
            try:
                api_result = await self._api_bridge(text)
                if api_result and api_result.flagged:
                    results.append(api_result)
            except Exception as e:
                logger.warning(f"Moderation API bridge error: {e}")

        # Combine results
        if not results:
            final = ModerationResult(flagged=False, action=ModerationAction.ALLOW)
        else:
            # Take the most severe action
            severity = {ModerationAction.ALLOW: 0, ModerationAction.WARN: 1,
                        ModerationAction.REDACT: 2, ModerationAction.BLOCK: 3}
            worst = max(results, key=lambda r: severity.get(r.action, 0))
            all_cats = []
            all_scores = {}
            for r in results:
                all_cats.extend(r.categories)
                all_scores.update(r.scores)

            redacted = text
            for r in results:
                if r.redacted_text:
                    redacted = r.redacted_text

            final = ModerationResult(
                flagged=True,
                action=worst.action,
                categories=list(set(all_cats)),
                scores=all_scores,
                redacted_text=redacted if any(r.redacted_text for r in results) else None,
                original_text=text,
                explanation="; ".join(r.explanation for r in results if r.explanation),
                rule_name=worst.rule_name,
            )

        # Audit trail (MOD-007)
        self._audit(direction, final, text)
        return final

    # --- MOD-003: Category Detection ---

    def _check_categories(self, text: str) -> ModerationResult:
        text_lower = text.lower()
        flagged_cats = []
        scores = {}
        for category, keywords in CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    flagged_cats.append(category)
                    scores[category] = 1.0
                    break
        if flagged_cats:
            return ModerationResult(
                flagged=True,
                action=ModerationAction.BLOCK,
                categories=flagged_cats,
                scores=scores,
                explanation=f"Category match: {', '.join(flagged_cats)}",
            )
        return ModerationResult()

    # --- MOD-004: PII Detection ---

    def _check_pii(self, text: str) -> ModerationResult:
        found_types = []
        redacted = text
        for pii_type, pattern in PII_PATTERNS.items():
            matches = re.findall(pattern, text)
            if matches:
                found_types.append(pii_type)
                for match in matches:
                    redacted = redacted.replace(match, f"[{pii_type.upper()}_REDACTED]")
        if found_types:
            return ModerationResult(
                flagged=True,
                action=ModerationAction.REDACT,
                categories=["pii"],
                scores={t: 1.0 for t in found_types},
                redacted_text=redacted,
                explanation=f"PII detected: {', '.join(found_types)}",
            )
        return ModerationResult()

    # --- MOD-005: Custom Rules ---

    def add_rule(self, rule: ModerationRule):
        self._rules.append(rule)

    def remove_rule(self, name: str) -> bool:
        before = len(self._rules)
        self._rules = [r for r in self._rules if r.name != name]
        return len(self._rules) < before

    def _check_custom_rules(self, text: str) -> ModerationResult:
        text_lower = text.lower()
        for rule in self._rules:
            if not rule.enabled:
                continue
            # Check keywords
            for kw in rule.keywords:
                if kw.lower() in text_lower:
                    return ModerationResult(
                        flagged=True, action=rule.action,
                        categories=[rule.category],
                        explanation=f"Custom rule '{rule.name}' keyword match: {kw}",
                        rule_name=rule.name,
                    )
            # Check patterns
            for pattern in rule.patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return ModerationResult(
                        flagged=True, action=rule.action,
                        categories=[rule.category],
                        explanation=f"Custom rule '{rule.name}' pattern match",
                        rule_name=rule.name,
                    )
        return ModerationResult()

    # --- MOD-006: Moderation API Bridge ---

    def set_api_bridge(self, bridge_fn: Callable):
        """Set an external moderation API bridge function.

        The function should accept text and return a ModerationResult.
        """
        self._api_bridge = bridge_fn

    # --- MOD-007: Audit Trail ---

    def _audit(self, direction: str, result: ModerationResult, text: str):
        entry = AuditEntry(
            direction=direction,
            flagged=result.flagged,
            action=result.action.value,
            categories=result.categories,
            text_hash=hashlib.sha256(text.encode()).hexdigest()[:16],
            rule=result.rule_name,
        )
        self._audit_log.append(entry)
        if len(self._audit_log) > self._max_audit:
            self._audit_log = self._audit_log[-self._max_audit:]

    def get_audit_log(self, limit: int = 100, flagged_only: bool = False) -> List[Dict]:
        logs = self._audit_log
        if flagged_only:
            logs = [e for e in logs if e.flagged]
        return [
            {
                "timestamp": e.timestamp, "direction": e.direction,
                "flagged": e.flagged, "action": e.action,
                "categories": e.categories, "rule": e.rule,
            }
            for e in logs[-limit:]
        ]

    def get_stats(self) -> Dict[str, Any]:
        total = len(self._audit_log)
        flagged = sum(1 for e in self._audit_log if e.flagged)
        blocked = sum(1 for e in self._audit_log if e.action == "block")
        return {
            "total_checks": total,
            "flagged": flagged,
            "blocked": blocked,
            "flag_rate": round(flagged / total, 3) if total else 0,
            "rules_count": len(self._rules),
        }

    def list_rules(self) -> List[Dict]:
        return [
            {"name": r.name, "category": r.category, "action": r.action.value, "enabled": r.enabled}
            for r in self._rules
        ]


# Singleton
_pipeline: Optional[ModerationPipeline] = None


def get_moderation_pipeline() -> ModerationPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = ModerationPipeline()
    return _pipeline
