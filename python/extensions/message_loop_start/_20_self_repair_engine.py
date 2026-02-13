"""
Self-Repair Engine — Auto-trigger mechanism for task complexity classification,
error learning, and self-repair.

Injection point: message_loop_start position _20 (after iteration counter _10).

This extension:
1. Classifies task complexity (simple/medium/complex/massive) WITHOUT an LLM call
2. Tracks error accumulation and triggers auto-repair when threshold exceeded
3. Persists error+solution pairs to Rust unlimited memory across sessions
4. Runs self-diagnostic on first message of a session
"""

import os
import re
import time
import asyncio
from typing import Optional
from python.helpers.extension import Extension
from agent import LoopData


# ═══════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════

# Error thresholds
ERROR_THRESHOLD_WARN = 3       # Inject caution after 3 errors
ERROR_THRESHOLD_REPAIR = 5     # Trigger auto-repair after 5 errors
ERROR_THRESHOLD_ESCALATE = 8   # Escalate to subordinate after 8 errors
MAX_TRACKED_ERRORS = 50        # Max errors to track in session

# Complexity classification keywords
COMPLEX_KEYWORDS = [
    "refactor", "rewrite", "redesign", "architect", "migrate",
    "build", "implement", "create", "develop", "scaffold",
    "integrate", "pipeline", "workflow", "system", "framework",
    "security audit", "penetration test", "performance",
    "multi-file", "across all", "entire codebase", "all files",
    "docker", "kubernetes", "deploy", "ci/cd",
]

MASSIVE_KEYWORDS = [
    "swarm", "orchestrate", "entire project", "full rewrite",
    "from scratch", "complete overhaul", "all services",
    "monorepo", "microservices", "scale", "10000",
]

SIMPLE_PATTERNS = [
    r"^(hi|hello|hey|sup|yo|what'?s up)\b",
    r"^(thanks|thank you|ok|okay|got it|understood)\b",
    r"^(what is|what are|how do|how does|explain|define|describe)\b",
    r"^(yes|no|sure|nah|nope)\b",
    r"^(show me|tell me|list)\b.{0,50}$",
]

# Rust memory API
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"

# Session state keys
DATA_COMPLEXITY = "_task_complexity"
DATA_ERROR_COUNT = "_repair_error_count"
DATA_ERROR_TYPES = "_repair_error_types"
DATA_REPAIR_MODE = "_repair_mode_active"
DATA_SESSION_DIAGNOSED = "_session_diagnosed"
DATA_LAST_REPAIR_TIME = "_last_repair_time"


# ═══════════════════════════════════════════════════════════════════
# COMPLEXITY LEVELS
# ═══════════════════════════════════════════════════════════════════

class Complexity:
    SIMPLE = "simple"       # Direct answer, 1 tool call max
    MEDIUM = "medium"       # 2-4 tool calls, single focus
    COMPLEX = "complex"     # 5+ tool calls, multi-step, may need delegation
    MASSIVE = "massive"     # Swarm-worthy, needs decomposition


# ═══════════════════════════════════════════════════════════════════
# MAIN EXTENSION
# ═══════════════════════════════════════════════════════════════════

class SelfRepairEngine(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only run for main agent (agent 0)
        if self.agent.number != 0:
            return

        # ── Step 1: Self-diagnostic on first message ──
        if not self.agent.get_data(DATA_SESSION_DIAGNOSED):
            await self._run_self_diagnostic(loop_data)
            self.agent.set_data(DATA_SESSION_DIAGNOSED, True)

        # ── Step 2: Classify task complexity (first iteration only) ──
        if loop_data.iteration == 0:
            user_msg = ""
            if loop_data.user_message:
                user_msg = loop_data.user_message.output_text()
            complexity = self._classify_complexity(user_msg)
            self.agent.set_data(DATA_COMPLEXITY, complexity)
            self._inject_complexity_hints(loop_data, complexity)

        # ── Step 3: Check error accumulation ──
        self._check_error_accumulation(loop_data)

    # ═══════════════════════════════════════════════════════════════
    # TASK COMPLEXITY CLASSIFICATION (no LLM call — pure heuristics)
    # ═══════════════════════════════════════════════════════════════

    def _classify_complexity(self, message: str) -> str:
        """Classify task complexity based on message content."""
        if not message:
            return Complexity.SIMPLE

        msg_lower = message.lower().strip()
        msg_len = len(message)

        # Check simple patterns first
        for pattern in SIMPLE_PATTERNS:
            if re.match(pattern, msg_lower, re.IGNORECASE):
                return Complexity.SIMPLE

        # Check for massive task indicators
        massive_score = sum(1 for kw in MASSIVE_KEYWORDS if kw in msg_lower)
        if massive_score >= 2 or (massive_score >= 1 and msg_len > 500):
            return Complexity.MASSIVE

        # Check for complex task indicators
        complex_score = sum(1 for kw in COMPLEX_KEYWORDS if kw in msg_lower)
        if complex_score >= 3 or (complex_score >= 2 and msg_len > 300):
            return Complexity.COMPLEX

        # Medium: has some action keywords or is moderately long
        if complex_score >= 1 or msg_len > 200:
            return Complexity.MEDIUM

        # Default to simple for short messages
        if msg_len < 100:
            return Complexity.SIMPLE

        return Complexity.MEDIUM

    def _inject_complexity_hints(self, loop_data: LoopData, complexity: str):
        """Inject resource allocation hints based on complexity."""
        if complexity == Complexity.SIMPLE:
            # No extra hints needed — agent will just respond
            return

        hints = {
            Complexity.MEDIUM: (
                "## Task Classification: MEDIUM\n"
                "This task may need 2-4 tool calls. Execute step by step. "
                "Search memory if this relates to past work."
            ),
            Complexity.COMPLEX: (
                "## Task Classification: COMPLEX\n"
                "This is a multi-step task. Plan carefully:\n"
                "1. Search memory for relevant past solutions\n"
                "2. Decompose into atomic steps (max 3 at a time)\n"
                "3. Consider delegating subtasks to subordinates\n"
                "4. Verify each step before moving to the next\n"
                "5. Save significant findings to memory when done"
            ),
            Complexity.MASSIVE: (
                "## Task Classification: MASSIVE\n"
                "This is a large-scale task requiring orchestration:\n"
                "1. Search memory for any prior work on this\n"
                "2. Decompose into independent subtasks\n"
                "3. Use swarm_orchestrate for parallel execution\n"
                "4. Delegate to subordinates (developer/hacker/researcher)\n"
                "5. Monitor progress via swarm_status\n"
                "6. Save all findings and solutions to memory"
            ),
        }

        hint = hints.get(complexity)
        if hint:
            loop_data.extras_persistent["_task_complexity"] = hint

    # ═══════════════════════════════════════════════════════════════
    # ERROR ACCUMULATION MONITOR
    # ═══════════════════════════════════════════════════════════════

    def _check_error_accumulation(self, loop_data: LoopData):
        """Monitor error accumulation and trigger repair when threshold exceeded."""
        error_count = self.agent.get_data(DATA_ERROR_COUNT) or 0
        error_types = self.agent.get_data(DATA_ERROR_TYPES) or {}

        # Scan recent history for new errors
        new_errors = self._scan_for_errors(loop_data)

        if new_errors:
            error_count += len(new_errors)
            for err_type, err_msg in new_errors:
                if err_type not in error_types:
                    error_types[err_type] = []
                error_types[err_type].append(err_msg[:200])
                # Cap per-type errors
                if len(error_types[err_type]) > 10:
                    error_types[err_type] = error_types[err_type][-10:]

            self.agent.set_data(DATA_ERROR_COUNT, min(error_count, MAX_TRACKED_ERRORS))
            self.agent.set_data(DATA_ERROR_TYPES, error_types)

        # Trigger repair modes based on accumulation
        if error_count >= ERROR_THRESHOLD_ESCALATE:
            self._inject_escalation_mode(loop_data, error_types)
        elif error_count >= ERROR_THRESHOLD_REPAIR:
            self._inject_repair_mode(loop_data, error_types)
        elif error_count >= ERROR_THRESHOLD_WARN:
            self._inject_caution_mode(loop_data, error_types)

    def _scan_for_errors(self, loop_data: LoopData) -> list:
        """Scan recent tool results for errors. Returns list of (type, message) tuples."""
        errors_found = []

        # Check the last response text for error indicators
        if not loop_data.last_response:
            return errors_found

        text = str(loop_data.last_response)[:3000]

        error_patterns = {
            "python": [
                (r"Traceback \(most recent call last\)", "Python traceback"),
                (r"(\w+Error): (.+)", "Python exception"),
                (r"(\w+Exception): (.+)", "Python exception"),
            ],
            "system": [
                (r"command not found", "Missing command"),
                (r"No such file or directory", "File not found"),
                (r"Permission denied", "Permission error"),
            ],
            "build": [
                (r"error\[E\d+\]", "Rust compilation error"),
                (r"cargo build.*failed", "Cargo build failure"),
                (r"SyntaxError", "Syntax error"),
            ],
            "api": [
                (r"status[_\s]?code[:\s]+[45]\d\d", "API error"),
                (r"ConnectionError|ConnectionRefused", "Connection error"),
                (r"TimeoutError|timed?\s*out", "Timeout error"),
            ],
            "agent": [
                (r"tool_name.*not found", "Unknown tool"),
                (r"Invalid JSON", "JSON parse error"),
                (r"Critical error occurred", "Agent critical error"),
            ],
        }

        for category, patterns in error_patterns.items():
            for pattern, label in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    # Extract a compact error message
                    err_context = text[max(0, match.start() - 50):match.end() + 100].strip()
                    errors_found.append((category, f"[{label}] {err_context[:200]}"))

        return errors_found

    def _inject_caution_mode(self, loop_data: LoopData, error_types: dict):
        """Inject caution after repeated errors."""
        type_summary = ", ".join(f"{k}: {len(v)}" for k, v in error_types.items())
        loop_data.extras_persistent["_repair_caution"] = (
            f"## CAUTION: {sum(len(v) for v in error_types.values())} errors detected\n"
            f"Error types: {type_summary}\n"
            "Consider changing your approach. Check memory for past solutions. "
            "If the same error repeats, try a fundamentally different strategy."
        )

    def _inject_repair_mode(self, loop_data: LoopData, error_types: dict):
        """Trigger auto-repair mode — strong instructions to fix root cause."""
        type_summary = "\n".join(
            f"- **{k}**: {len(v)} occurrences — latest: {v[-1][:100]}"
            for k, v in error_types.items()
        )
        loop_data.extras_persistent["_repair_mode"] = (
            "## AUTO-REPAIR MODE ACTIVATED\n"
            f"Multiple errors have accumulated:\n{type_summary}\n\n"
            "**MANDATORY ACTIONS:**\n"
            "1. STOP your current approach — it's not working\n"
            "2. Search memory (memory_load) for past solutions to these error types\n"
            "3. If a solution exists in memory, apply it immediately\n"
            "4. If no solution exists, analyze the root cause and try a different approach\n"
            "5. After fixing, SAVE the solution to memory (memory_save, area: solutions)\n"
            "6. Only continue with the original task after errors are resolved"
        )
        self.agent.set_data(DATA_REPAIR_MODE, True)

        # Log the repair trigger
        self.agent.context.log.log(
            type="warning",
            heading="Self-Repair Engine: Auto-repair triggered",
            content=f"Error threshold exceeded. Injecting repair instructions.\n{type_summary}",
        )

    def _inject_escalation_mode(self, loop_data: LoopData, error_types: dict):
        """Escalation — delegate repair to subordinate."""
        type_summary = "\n".join(
            f"- {k}: {len(v)} errors" for k, v in error_types.items()
        )
        loop_data.extras_persistent["_repair_escalate"] = (
            "## ESCALATION MODE — DELEGATE REPAIR\n"
            f"Errors have exceeded safe threshold:\n{type_summary}\n\n"
            "**MANDATORY: Delegate repair to a subordinate.**\n"
            "Use call_subordinate with profile='developer' to diagnose and fix.\n"
            "Include the full error context in the delegation message.\n"
            "After subordinate reports back, verify the fix and save to memory."
        )
        self.agent.set_data(DATA_REPAIR_MODE, True)

    # ═══════════════════════════════════════════════════════════════
    # SELF-DIAGNOSTIC (runs once per session)
    # ═══════════════════════════════════════════════════════════════

    async def _run_self_diagnostic(self, loop_data: LoopData):
        """Run system health checks on session start."""
        issues = []

        # Check 1: Rust memory API
        rust_ok = await self._check_rust_memory()
        if not rust_ok:
            issues.append("Rust memory API (port {}) is not responding — FAISS fallback will be used".format(_RUST_API_PORT))

        # Check 2: Project directory exists and is accessible
        project_root = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        if not os.path.isdir(project_root):
            issues.append(f"Project root not accessible: {project_root}")

        # Check 3: Critical files exist
        critical_files = [
            "agent.py",
            "run_ui.py",
            "python/helpers/settings.py",
        ]
        for f in critical_files:
            full_path = os.path.join(project_root, f)
            if not os.path.isfile(full_path):
                issues.append(f"Critical file missing: {f}")

        # Check 4: Search memory for known issues from last session
        known_issues = await self._search_recent_issues()

        if issues:
            diag_text = "## Self-Diagnostic Report (Session Start)\n"
            diag_text += "**Issues detected:**\n"
            diag_text += "\n".join(f"- {issue}" for issue in issues)
            if known_issues:
                diag_text += "\n\n**Known issues from previous sessions:**\n"
                diag_text += known_issues
            diag_text += (
                "\n\nAddress critical issues before proceeding with user tasks. "
                "If Rust memory is down, solutions will use FAISS fallback."
            )
            loop_data.extras_persistent["_self_diagnostic"] = diag_text

            self.agent.context.log.log(
                type="info",
                heading=f"Self-Diagnostic: {len(issues)} issue(s) found",
                content=diag_text,
            )

    async def _check_rust_memory(self) -> bool:
        """Check if Rust unlimited memory API is reachable."""
        try:
            import aiohttp
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=1.5)
            ) as session:
                async with session.get(f"{_RUST_API_BASE}/api/memory/health") as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def _search_recent_issues(self) -> str:
        """Search Rust memory for recent error solutions."""
        try:
            import aiohttp
            params = {"query": "error solution fix problem", "limit": 5}
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.get(
                    f"{_RUST_API_BASE}/api/memory/search", params=params
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("success") and data.get("data"):
                            observations = data["data"].get("observations", [])
                            if observations:
                                # Fetch content for top results
                                ids = [obs["id"] for obs in observations[:5] if "id" in obs]
                                if ids:
                                    async with session.post(
                                        f"{_RUST_API_BASE}/api/memory/observations/batch",
                                        json={"ids": ids}
                                    ) as batch_resp:
                                        if batch_resp.status == 200:
                                            batch_data = await batch_resp.json()
                                            if batch_data.get("success") and batch_data.get("data"):
                                                texts = [
                                                    obs.get("text", "")[:200]
                                                    for obs in batch_data["data"]
                                                    if obs.get("text")
                                                ]
                                                return "\n".join(f"- {t}" for t in texts[:5])
        except Exception:
            pass
        return ""


# ═══════════════════════════════════════════════════════════════════
# PUBLIC API — other extensions can use these
# ═══════════════════════════════════════════════════════════════════

def get_task_complexity(agent) -> str:
    """Get the classified complexity of the current task."""
    return agent.get_data(DATA_COMPLEXITY) or Complexity.MEDIUM


def is_repair_mode(agent) -> bool:
    """Check if the agent is in auto-repair mode."""
    return bool(agent.get_data(DATA_REPAIR_MODE))


def get_error_count(agent) -> int:
    """Get the current error count."""
    return agent.get_data(DATA_ERROR_COUNT) or 0


def reset_repair_mode(agent):
    """Reset repair mode after successful fix."""
    agent.set_data(DATA_REPAIR_MODE, False)
    agent.set_data(DATA_ERROR_COUNT, 0)
    agent.set_data(DATA_ERROR_TYPES, {})
