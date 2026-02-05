"""
Error Detector — analyzes agent output for errors.
Classifies severity and suggests fixes using known patterns.
"""

import re
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ErrorReport:
    signature: str       # Unique error signature for dedup
    description: str     # Human-readable description
    severity: str        # "critical", "high", "medium", "low"
    category: str        # Maps to Book chapter
    raw_text: str        # Original error text (truncated)
    suggestion: str      # Quick fix suggestion
    timestamp: float = field(default_factory=time.time)
    context: dict = field(default_factory=dict)


# Error patterns: (regex, category, severity, suggestion)
ERROR_PATTERNS = [
    # Python errors
    (r"NameError: name '(\w+)' is not defined",
     "python_env", "high",
     "Import the missing name '{0}' or check for typos."),
    (r"ModuleNotFoundError: No module named '([\w.]+)'",
     "python_env", "high",
     "Install the module: .venv/bin/python -m pip install {0}"),
    (r"ImportError: cannot import name '(\w+)'",
     "python_env", "high",
     "Check if '{0}' exists in the target module. The API may have changed."),
    (r"TypeError: .+ got an unexpected keyword argument '(\w+)'",
     "python_env", "medium",
     "Remove or rename the unexpected argument '{0}'."),
    (r"AttributeError: '(\w+)' object has no attribute '(\w+)'",
     "python_env", "medium",
     "Check the '{0}' object — '{1}' may be misspelled or not yet initialized."),
    (r"SyntaxError: (.+)",
     "python_env", "high",
     "Fix the syntax error: {0}"),
    (r"IndentationError: (.+)",
     "python_env", "medium",
     "Fix indentation: {0}"),

    # Docker / Infrastructure
    (r"connection refused.*(?:8080|5433|5432)",
     "docker_infra", "high",
     "Docker container likely down. Start DB first, then restart app."),
    (r"docker.*(?:not found|no such)",
     "docker_infra", "medium",
     "Docker container or image not found. Check docker compose status."),
    (r"duplicate key value violates unique constraint",
     "docker_infra", "low",
     "Record already exists. Query first before inserting."),

    # API / Network
    (r"(?:ConnectionError|ConnectionRefused|HTTPConnectionPool)",
     "api_network", "high",
     "Network connection failed. Check if the target service is running."),
    (r"(?:429|Too Many Requests|rate.?limit)",
     "api_network", "medium",
     "Rate limited. Back off and retry after a delay."),
    (r"(?:401|Unauthorized|invalid.?api.?key)",
     "api_network", "high",
     "Authentication failed. Check API key configuration."),
    (r"(?:timeout|timed? ?out|ReadTimeout)",
     "api_network", "medium",
     "Request timed out. Increase timeout or check service health."),

    # Memory / Knowledge
    (r"No memories found|empty recall",
     "memory_knowledge", "low",
     "FAISS search returned nothing. Try different query terms or check imports."),
    (r"embedding.*(?:error|fail)",
     "memory_knowledge", "medium",
     "Embedding generation failed. Check sentence-transformers model."),

    # Agent behavior
    (r"Message misformat.*tool_name.*missing",
     "agent_behavior", "high",
     "Model failed to format tool call. May need prompt adjustment or model switch."),
    (r"Model repeatedly failed",
     "agent_behavior", "critical",
     "Model is consistently failing. Consider switching to a different provider."),
    (r"Critical error occurred, retrying",
     "agent_behavior", "high",
     "Agent hit a critical error in its loop. Check recent tool outputs."),
    (r"break_loop.*True",
     "agent_behavior", "medium",
     "Agent loop was forcibly broken. Check the triggering condition."),

    # UI / Frontend
    (r"CSRF token missing|403 Forbidden",
     "ui_frontend", "medium",
     "CSRF protection triggered. Ensure token is included in requests."),

    # Provider / Model
    (r"(?:model|provider).*(?:not found|unavailable|not supported)",
     "provider_model", "high",
     "Model or provider not available. Check provider status and API key."),
    (r"context.?length.?exceeded|token.?limit",
     "provider_model", "medium",
     "Context length exceeded. Reduce input size or use a model with larger context."),
]

# Category to Book chapter mapping
CATEGORY_TO_CHAPTER = {
    "python_env": "ch1",
    "docker_infra": "ch2",
    "agent_behavior": "ch3",
    "api_network": "ch4",
    "memory_knowledge": "ch5",
    "ui_frontend": "ch6",
    "provider_model": "ch7",
    "misc": "ch8",
}


class ErrorDetector:
    def __init__(self):
        self._seen_signatures: dict[str, float] = {}  # dedup within 60s
        self._compiled = [
            (re.compile(pat, re.IGNORECASE), cat, sev, sug)
            for pat, cat, sev, sug in ERROR_PATTERNS
        ]

    def analyze(self, text: str) -> Optional[ErrorReport]:
        """Analyze text for known error patterns. Returns ErrorReport or None."""
        if not text:
            return None

        text_lower = text.lower()
        # Quick check: does this text even contain error indicators?
        if not any(kw in text_lower for kw in
                    ["error", "failed", "traceback", "exception", "refused",
                     "timeout", "misformat", "critical"]):
            return None

        for pattern, category, severity, suggestion_template in self._compiled:
            match = pattern.search(text)
            if match:
                groups = match.groups()
                try:
                    suggestion = suggestion_template.format(*groups)
                except (IndexError, KeyError):
                    suggestion = suggestion_template

                # Create a stable signature for dedup
                signature = f"{category}:{pattern.pattern[:50]}:{','.join(groups[:2])}"

                # Dedup: don't report the same error within 60s
                now = time.time()
                if signature in self._seen_signatures:
                    if now - self._seen_signatures[signature] < 60:
                        return None
                self._seen_signatures[signature] = now

                return ErrorReport(
                    signature=signature,
                    description=match.group(0)[:300],
                    severity=severity,
                    category=category,
                    raw_text=text[:1000],
                    suggestion=suggestion,
                    context={"chapter": CATEGORY_TO_CHAPTER.get(category, "ch8")},
                )

        return None

    def classify_severity(self, error: ErrorReport) -> str:
        """Returns severity classification."""
        return error.severity

    def suggest_fix(self, error: ErrorReport) -> str:
        """Returns the quick fix suggestion."""
        return error.suggestion

    def matches_known_solution(self, error: ErrorReport, book) -> Optional[dict]:
        """Check if the Book has a known solution for this error."""
        if not book:
            return None
        results = book.search(error.signature)
        for result in results:
            if result.get("type") == "solution" and result.get("status") == "fixed":
                return result
        return None
