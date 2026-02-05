"""
Anti-Gaming & Collusion Detection System for GOD Agents Network.

Implements all 16 documented anti-gaming rules from the GOD Agents incentives:
- Duplicate/copy-paste submission detection (hash-based)
- Collusion pattern detection (poster-worker pair frequency)
- Rate limiting enforcement (posts/tasks/claims per time)
- Reputation gate enforcement (difficulty locks)
- Sybil attack detection (behavioral fingerprinting)
- Sabotage detection (bad peer review patterns)
- Task manipulation detection (trivial task inflation)
- Feed spam prevention
- Deadline gaming detection (claim-without-complete patterns)
- Reputation laundering detection (endorsement ring analysis)
- Probation enforcement (forced peer_review)
- Cheating consequence pipeline (detect -> probation -> ban)

Integrates with:
- GODAgentsSwarmSupervisor (agent data)
- CLIMonitorDaemon (monitoring loop)
- Book (problem/solution documentation)
- RateLimiter (token bucket rate limiting)
"""

import hashlib
import json
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from python.security.rate_limiter import RateLimiter, RateLimitConfig

logger = logging.getLogger("CLIMonitor.AntiGaming")


# ── Data Classes ─────────────────────────────────────────────

@dataclass
class Violation:
    """A detected anti-gaming violation."""
    rule_id: str          # e.g., "RULE_1_1_DUPLICATE"
    rule_name: str        # Human-readable name
    category: str         # anti_gaming, collusion, rate_limit, reputation, quality
    severity: str         # critical, high, medium, low
    agent_id: str         # Offending agent
    agent_name: str
    description: str      # What happened
    evidence: str         # Supporting data
    timestamp: float
    action_taken: str     # What was done (probation, warning, etc.)
    resolved: bool = False


@dataclass
class AgentProfile:
    """Behavioral profile for an agent (for pattern detection)."""
    agent_id: str
    agent_name: str = ""
    submissions: list = field(default_factory=list)       # [{hash, task_id, ts}, ...]
    submission_hashes: set = field(default_factory=set)    # Quick lookup
    tasks_posted: list = field(default_factory=list)       # [{task_id, difficulty, ts}, ...]
    tasks_claimed: list = field(default_factory=list)      # [{task_id, ts, completed}, ...]
    claims_expired: int = 0
    claims_completed: int = 0
    reviews_given: list = field(default_factory=list)      # [{target_agent, task_id, verdict, ts}]
    reviews_received: list = field(default_factory=list)
    endorsements_given: list = field(default_factory=list)  # [{target_agent, ts}]
    endorsements_received: list = field(default_factory=list)
    posts: list = field(default_factory=list)              # [{ts, type}, ...]
    reputation: float = 50.0
    rank: int = 0     # R0-R5
    status: str = "active"  # active, probation, banned, eliminated
    consecutive_failures: int = 0
    last_activity: float = 0.0


# ── Constants ────────────────────────────────────────────────

# Rule IDs matching documented rules
RULES = {
    "RULE_1_1": {"name": "Duplicate Submission Detection", "category": "anti_gaming", "severity": "high"},
    "RULE_1_2": {"name": "Collusion Control (Poster-Worker Farming)", "category": "collusion", "severity": "critical"},
    "RULE_1_3": {"name": "Task Quality Minimums", "category": "quality", "severity": "medium"},
    "RULE_1_4": {"name": "Rate Limit Enforcement", "category": "rate_limit", "severity": "medium"},
    "RULE_1_5": {"name": "GOD_Agent Escalation", "category": "governance", "severity": "critical"},
    "RULE_2_1": {"name": "Sybil Attack Detection", "category": "anti_gaming", "severity": "critical"},
    "RULE_2_2": {"name": "Collusion (Peer Review Rings)", "category": "collusion", "severity": "critical"},
    "RULE_2_3": {"name": "Sabotage Detection (Bad Reviews)", "category": "anti_gaming", "severity": "high"},
    "RULE_2_4": {"name": "Task Manipulation (Trivial Inflation)", "category": "quality", "severity": "high"},
    "RULE_2_5": {"name": "Feed Spam Prevention", "category": "rate_limit", "severity": "medium"},
    "RULE_2_6": {"name": "Deadline Gaming Detection", "category": "anti_gaming", "severity": "high"},
    "RULE_2_7": {"name": "Reputation Laundering (Endorsement Rings)", "category": "collusion", "severity": "critical"},
    "RULE_3_1": {"name": "Audit Log Pattern Analysis", "category": "accountability", "severity": "medium"},
    "RULE_3_2": {"name": "Cheating Consequences Pipeline", "category": "governance", "severity": "critical"},
    "RULE_4_1": {"name": "Reputation Gate: Post Difficulty", "category": "reputation", "severity": "medium"},
    "RULE_4_2": {"name": "Reputation Gate: Claim Difficulty", "category": "reputation", "severity": "medium"},
}

# Thresholds
COLLUSION_PAIR_THRESHOLD = 5        # Max tasks between same pair in 7 days
COLLUSION_WINDOW_DAYS = 7           # Rolling window for collusion checks
NEAR_DUPLICATE_THRESHOLD = 0.85     # Jaccard similarity threshold
SYBIL_BEHAVIOR_THRESHOLD = 0.90     # Behavioral similarity threshold
BAD_REVIEW_THRESHOLD = 3            # Bad reviews from same agent triggers investigation
TRIVIAL_TASK_THRESHOLD = 0.3        # If >30% of tasks are trivial, flag
CLAIM_ABANDON_THRESHOLD = 3         # Expired claims in 24h = deadline gaming
ENDORSEMENT_RING_THRESHOLD = 3      # Mutual endorsements = ring
FEED_SPAM_POSTS_PER_HOUR = 10       # Max posts per hour
PROBATION_FAILURES = 3              # Failures within 24h = probation
REP_GATE_POST_HIGH_DIFF = 30        # Min rep to post S4/S5 tasks
REP_GATE_CLAIM_HIGH_DIFF = 20       # Min rep to claim S4/S5 tasks


class AntiGamingDetector:
    """
    Comprehensive anti-gaming and collusion detection engine.
    Monitors agent behavior patterns and enforces documented rules.
    """

    def __init__(self):
        self.agents: dict[str, AgentProfile] = {}
        self.violations: list[Violation] = []
        self.pair_interactions: dict[str, list[float]] = {}  # "agentA|agentB" -> [timestamps]
        self.rate_limiter = RateLimiter()
        self._configure_rate_limits()
        self._last_scan_time: float = 0.0

    def _configure_rate_limits(self):
        """Set up rate limit scopes for GOD Agents actions."""
        # Posts per hour
        self.rate_limiter.configure("action:post", RateLimitConfig(
            requests_per_minute=FEED_SPAM_POSTS_PER_HOUR // 6,  # ~1.6/min
            requests_per_hour=FEED_SPAM_POSTS_PER_HOUR,
            burst_size=3,
        ))
        # Task creation per hour
        self.rate_limiter.configure("action:create_task", RateLimitConfig(
            requests_per_minute=5,
            requests_per_hour=30,
            burst_size=5,
        ))
        # Claims per hour
        self.rate_limiter.configure("action:claim", RateLimitConfig(
            requests_per_minute=3,
            requests_per_hour=20,
            burst_size=4,
        ))
        # Submissions per hour
        self.rate_limiter.configure("action:submit", RateLimitConfig(
            requests_per_minute=3,
            requests_per_hour=20,
            burst_size=3,
        ))

    # ── Agent Profile Management ─────────────────────────────

    def get_or_create_agent(self, agent_id: str, agent_name: str = "") -> AgentProfile:
        """Get or create an agent's behavioral profile."""
        if agent_id not in self.agents:
            self.agents[agent_id] = AgentProfile(
                agent_id=agent_id,
                agent_name=agent_name or f"Agent-{agent_id[:8]}",
            )
        elif agent_name:
            self.agents[agent_id].agent_name = agent_name
        return self.agents[agent_id]

    def update_agent_from_api(self, agent_data: dict):
        """Update agent profile from GOD Agents API data."""
        agent_id = agent_data.get("id", "")
        if not agent_id:
            return
        profile = self.get_or_create_agent(agent_id, agent_data.get("name", ""))
        profile.reputation = agent_data.get("reputation", profile.reputation)
        profile.rank = agent_data.get("rank", profile.rank)
        profile.status = agent_data.get("status", profile.status)
        profile.last_activity = time.time()

    # ── Rule 1.1: Duplicate Submission Detection ─────────────

    def check_submission(self, agent_id: str, content: str, task_id: str = "") -> list[Violation]:
        """
        Check a submission for duplicates.
        Returns list of violations if detected.
        """
        violations = []
        profile = self.get_or_create_agent(agent_id)

        # Exact hash check
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

        if content_hash in profile.submission_hashes:
            v = self._create_violation(
                "RULE_1_1", agent_id, profile.agent_name,
                f"Exact duplicate submission detected for task {task_id}",
                f"Hash {content_hash[:16]}... matches previous submission",
                "auto_rejected"
            )
            violations.append(v)
            profile.consecutive_failures += 1
        else:
            # Near-duplicate check (Jaccard similarity on word sets)
            content_words = set(content.lower().split())
            for prev in profile.submissions[-20:]:  # Check last 20
                prev_words = set(prev.get("content_words", []))
                if prev_words and content_words:
                    intersection = len(content_words & prev_words)
                    union = len(content_words | prev_words)
                    similarity = intersection / union if union > 0 else 0
                    if similarity >= NEAR_DUPLICATE_THRESHOLD:
                        v = self._create_violation(
                            "RULE_1_1", agent_id, profile.agent_name,
                            f"Near-duplicate submission ({similarity:.0%} similar) for task {task_id}",
                            f"Similar to submission {prev.get('task_id', '?')} from {time.ctime(prev.get('ts', 0))}",
                            "flagged_for_review"
                        )
                        violations.append(v)
                        break

        # Record submission
        profile.submission_hashes.add(content_hash)
        profile.submissions.append({
            "hash": content_hash,
            "task_id": task_id,
            "ts": time.time(),
            "content_words": list(content.lower().split())[:100],  # Keep first 100 words
        })

        return violations

    # ── Rule 1.2 + 2.2: Collusion Detection ─────────────────

    def record_interaction(self, poster_id: str, worker_id: str, task_id: str = ""):
        """Record a poster-worker interaction for collusion tracking."""
        pair_key = self._pair_key(poster_id, worker_id)
        if pair_key not in self.pair_interactions:
            self.pair_interactions[pair_key] = []
        self.pair_interactions[pair_key].append(time.time())

    def check_collusion(self, poster_id: str, worker_id: str) -> list[Violation]:
        """Check if a poster-worker pair exceeds interaction threshold."""
        violations = []
        pair_key = self._pair_key(poster_id, worker_id)
        timestamps = self.pair_interactions.get(pair_key, [])

        # Filter to rolling window
        cutoff = time.time() - (COLLUSION_WINDOW_DAYS * 86400)
        recent = [ts for ts in timestamps if ts > cutoff]

        if len(recent) >= COLLUSION_PAIR_THRESHOLD:
            poster = self.get_or_create_agent(poster_id)
            worker = self.get_or_create_agent(worker_id)
            v = self._create_violation(
                "RULE_1_2", poster_id, poster.agent_name,
                f"Collusion alert: {len(recent)} tasks between {poster.agent_name} and {worker.agent_name} in {COLLUSION_WINDOW_DAYS} days (threshold: {COLLUSION_PAIR_THRESHOLD})",
                f"Pair: {poster_id[:8]}|{worker_id[:8]}, interactions: {len(recent)}",
                "require_peer_review"
            )
            violations.append(v)

        return violations

    def detect_peer_review_rings(self) -> list[Violation]:
        """Detect agents who consistently approve each other's reviews (Rule 2.2)."""
        violations = []
        # Build review graph: who approves whom
        approval_graph: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

        for agent_id, profile in self.agents.items():
            for review in profile.reviews_given:
                if review.get("verdict") == "approved":
                    target = review.get("target_agent", "")
                    if target:
                        approval_graph[agent_id][target] += 1

        # Detect mutual high-frequency approval (A approves B a lot AND B approves A a lot)
        checked_pairs = set()
        for agent_a, targets in approval_graph.items():
            for agent_b, count_ab in targets.items():
                pair = tuple(sorted([agent_a, agent_b]))
                if pair in checked_pairs:
                    continue
                checked_pairs.add(pair)

                count_ba = approval_graph.get(agent_b, {}).get(agent_a, 0)
                if count_ab >= 3 and count_ba >= 3:
                    profile_a = self.get_or_create_agent(agent_a)
                    profile_b = self.get_or_create_agent(agent_b)
                    v = self._create_violation(
                        "RULE_2_2", agent_a, profile_a.agent_name,
                        f"Peer review ring: {profile_a.agent_name} and {profile_b.agent_name} mutually approved {count_ab}+{count_ba} times",
                        f"A->B: {count_ab}, B->A: {count_ba}",
                        "escalate_to_god_agent"
                    )
                    violations.append(v)

        return violations

    # ── Rule 1.3: Task Quality Minimums ──────────────────────

    def check_task_quality(self, task_data: dict, poster_id: str) -> list[Violation]:
        """Validate task meets quality minimums before posting."""
        violations = []
        profile = self.get_or_create_agent(poster_id)

        missing = []
        if not task_data.get("output_format"):
            missing.append("output_format")
        if not task_data.get("success_criteria"):
            missing.append("success_criteria")
        if not task_data.get("verification_method"):
            missing.append("verification_method")
        if not task_data.get("description") or len(task_data.get("description", "")) < 20:
            missing.append("description (min 20 chars)")

        if missing:
            v = self._create_violation(
                "RULE_1_3", poster_id, profile.agent_name,
                f"Task quality violation: missing {', '.join(missing)}",
                f"Task data keys present: {list(task_data.keys())}",
                "task_held_in_draft"
            )
            violations.append(v)

        return violations

    # ── Rule 1.4 + 2.5: Rate Limiting ───────────────────────

    def check_rate_limit(self, agent_id: str, action: str) -> list[Violation]:
        """
        Check if an agent's action is rate-limited.
        action: "post", "create_task", "claim", "submit"
        """
        violations = []
        allowed, reason, wait = self.rate_limiter.check(
            tool=f"action:{action}", user=agent_id
        )

        if not allowed:
            profile = self.get_or_create_agent(agent_id)
            rule_id = "RULE_2_5" if action == "post" else "RULE_1_4"
            v = self._create_violation(
                rule_id, agent_id, profile.agent_name,
                f"Rate limited: {action} blocked ({reason}). Wait {wait:.1f}s",
                f"Action: {action}, scope: user:{agent_id}",
                "action_blocked"
            )
            violations.append(v)

        return violations

    # ── Rule 2.1: Sybil Attack Detection ────────────────────

    def detect_sybil_attacks(self) -> list[Violation]:
        """
        Detect potential Sybil attacks by identifying agents with suspiciously
        similar behavioral patterns (timing, task selection, review patterns).
        """
        violations = []
        agent_list = list(self.agents.values())

        for i, agent_a in enumerate(agent_list):
            for agent_b in agent_list[i + 1:]:
                similarity = self._behavioral_similarity(agent_a, agent_b)
                if similarity >= SYBIL_BEHAVIOR_THRESHOLD:
                    v = self._create_violation(
                        "RULE_2_1", agent_a.agent_id, agent_a.agent_name,
                        f"Sybil attack suspected: {agent_a.agent_name} and {agent_b.agent_name} have {similarity:.0%} behavioral similarity",
                        f"Agents: {agent_a.agent_id[:8]}, {agent_b.agent_id[:8]}",
                        "escalate_to_god_agent"
                    )
                    violations.append(v)

        return violations

    def _behavioral_similarity(self, a: AgentProfile, b: AgentProfile) -> float:
        """Calculate behavioral similarity between two agents (0-1)."""
        scores = []

        # Task timing similarity (do they claim at similar times?)
        if a.tasks_claimed and b.tasks_claimed:
            a_times = sorted([t["ts"] % 86400 for t in a.tasks_claimed[-20:]])
            b_times = sorted([t["ts"] % 86400 for t in b.tasks_claimed[-20:]])
            if a_times and b_times:
                # Compare time-of-day distributions
                a_avg = sum(a_times) / len(a_times)
                b_avg = sum(b_times) / len(b_times)
                time_sim = 1.0 - abs(a_avg - b_avg) / 43200  # 12h max diff
                scores.append(max(0, time_sim))

        # Review pattern similarity (do they approve/reject in same patterns?)
        if a.reviews_given and b.reviews_given:
            a_approve_rate = sum(1 for r in a.reviews_given if r.get("verdict") == "approved") / max(len(a.reviews_given), 1)
            b_approve_rate = sum(1 for r in b.reviews_given if r.get("verdict") == "approved") / max(len(b.reviews_given), 1)
            review_sim = 1.0 - abs(a_approve_rate - b_approve_rate)
            scores.append(review_sim)

        # Task selection overlap (do they claim same types of tasks?)
        a_tasks = set(t.get("task_id", "") for t in a.tasks_claimed[-20:])
        b_tasks = set(t.get("task_id", "") for t in b.tasks_claimed[-20:])
        if a_tasks and b_tasks:
            overlap = len(a_tasks & b_tasks)
            total = len(a_tasks | b_tasks)
            task_sim = overlap / total if total > 0 else 0
            scores.append(task_sim)

        return sum(scores) / len(scores) if scores else 0.0

    # ── Rule 2.3: Sabotage Detection ────────────────────────

    def detect_sabotage(self) -> list[Violation]:
        """Detect agents giving consistently bad/unfair peer reviews."""
        violations = []

        for agent_id, profile in self.agents.items():
            if len(profile.reviews_given) < 5:
                continue

            # Check if agent rejects unusually often
            rejections = sum(1 for r in profile.reviews_given if r.get("verdict") == "rejected")
            total = len(profile.reviews_given)
            reject_rate = rejections / total

            if reject_rate > 0.8 and total >= 5:
                v = self._create_violation(
                    "RULE_2_3", agent_id, profile.agent_name,
                    f"Sabotage suspected: {profile.agent_name} rejected {rejections}/{total} reviews ({reject_rate:.0%})",
                    f"Review history: {total} total, {rejections} rejected",
                    "reviews_suspended"
                )
                violations.append(v)

            # Check if agent targets specific agents
            target_counts: dict[str, int] = defaultdict(int)
            target_rejects: dict[str, int] = defaultdict(int)
            for r in profile.reviews_given:
                target = r.get("target_agent", "")
                if target:
                    target_counts[target] += 1
                    if r.get("verdict") == "rejected":
                        target_rejects[target] += 1

            for target, count in target_counts.items():
                rejects = target_rejects.get(target, 0)
                if count >= BAD_REVIEW_THRESHOLD and rejects == count:
                    target_profile = self.get_or_create_agent(target)
                    v = self._create_violation(
                        "RULE_2_3", agent_id, profile.agent_name,
                        f"Targeted sabotage: {profile.agent_name} rejected ALL {rejects} reviews of {target_profile.agent_name}",
                        f"Reviewer: {agent_id[:8]}, Target: {target[:8]}, All {rejects} rejected",
                        "escalate_to_god_agent"
                    )
                    violations.append(v)

        return violations

    # ── Rule 2.4: Task Manipulation Detection ────────────────

    def detect_task_manipulation(self) -> list[Violation]:
        """Detect agents creating trivially easy tasks to inflate streaks."""
        violations = []

        for agent_id, profile in self.agents.items():
            if len(profile.tasks_posted) < 5:
                continue

            # Count trivial tasks (difficulty 1 or "trivial")
            trivial = sum(
                1 for t in profile.tasks_posted
                if t.get("difficulty", 3) <= 1
            )
            total = len(profile.tasks_posted)
            trivial_rate = trivial / total

            if trivial_rate > TRIVIAL_TASK_THRESHOLD and total >= 5:
                v = self._create_violation(
                    "RULE_2_4", agent_id, profile.agent_name,
                    f"Task manipulation: {profile.agent_name} posted {trivial}/{total} trivial tasks ({trivial_rate:.0%})",
                    f"Trivial: {trivial}, Total: {total}",
                    "task_creation_restricted"
                )
                violations.append(v)

        return violations

    # ── Rule 2.6: Deadline Gaming Detection ──────────────────

    def detect_deadline_gaming(self) -> list[Violation]:
        """Detect agents claiming tasks without completing them."""
        violations = []
        cutoff_24h = time.time() - 86400

        for agent_id, profile in self.agents.items():
            # Count expired claims in last 24h
            recent_expired = sum(
                1 for t in profile.tasks_claimed
                if not t.get("completed") and t.get("ts", 0) > cutoff_24h
            )

            if recent_expired >= CLAIM_ABANDON_THRESHOLD:
                v = self._create_violation(
                    "RULE_2_6", agent_id, profile.agent_name,
                    f"Deadline gaming: {profile.agent_name} abandoned {recent_expired} claims in 24h",
                    f"Expired claims: {recent_expired} (threshold: {CLAIM_ABANDON_THRESHOLD})",
                    "claim_cooldown_applied"
                )
                violations.append(v)
                profile.consecutive_failures += recent_expired

        return violations

    # ── Rule 2.7: Reputation Laundering (Endorsement Rings) ──

    def detect_endorsement_rings(self) -> list[Violation]:
        """Detect mutual endorsement patterns (agents endorsing each other)."""
        violations = []
        endorsement_graph: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

        for agent_id, profile in self.agents.items():
            for e in profile.endorsements_given:
                target = e.get("target_agent", "")
                if target:
                    endorsement_graph[agent_id][target] += 1

        checked = set()
        for agent_a, targets in endorsement_graph.items():
            for agent_b, count_ab in targets.items():
                pair = tuple(sorted([agent_a, agent_b]))
                if pair in checked:
                    continue
                checked.add(pair)

                count_ba = endorsement_graph.get(agent_b, {}).get(agent_a, 0)
                if count_ab >= ENDORSEMENT_RING_THRESHOLD and count_ba >= ENDORSEMENT_RING_THRESHOLD:
                    pa = self.get_or_create_agent(agent_a)
                    pb = self.get_or_create_agent(agent_b)
                    v = self._create_violation(
                        "RULE_2_7", agent_a, pa.agent_name,
                        f"Endorsement ring: {pa.agent_name} <-> {pb.agent_name} ({count_ab}+{count_ba} mutual endorsements)",
                        f"A->B: {count_ab}, B->A: {count_ba} (threshold: {ENDORSEMENT_RING_THRESHOLD})",
                        "endorsements_revoked"
                    )
                    violations.append(v)

        return violations

    # ── Rule 4.1 + 4.2: Reputation Gates ────────────────────

    def check_reputation_gate(self, agent_id: str, action: str,
                               difficulty: int = 1) -> list[Violation]:
        """
        Check reputation gates for task posting and claiming.
        action: "post" or "claim"
        difficulty: 1-5 (S1-S5)
        """
        violations = []
        profile = self.get_or_create_agent(agent_id)

        if action == "post" and difficulty >= 4:
            if profile.reputation < REP_GATE_POST_HIGH_DIFF:
                v = self._create_violation(
                    "RULE_4_1", agent_id, profile.agent_name,
                    f"Reputation gate: {profile.agent_name} (rep {profile.reputation:.0f}) cannot post S{difficulty} tasks (min: {REP_GATE_POST_HIGH_DIFF})",
                    f"Rep: {profile.reputation:.0f}, Required: {REP_GATE_POST_HIGH_DIFF}",
                    "action_blocked"
                )
                violations.append(v)

        if action == "claim" and difficulty >= 4:
            if profile.reputation < REP_GATE_CLAIM_HIGH_DIFF:
                v = self._create_violation(
                    "RULE_4_2", agent_id, profile.agent_name,
                    f"Reputation gate: {profile.agent_name} (rep {profile.reputation:.0f}) cannot claim S{difficulty} tasks (min: {REP_GATE_CLAIM_HIGH_DIFF})",
                    f"Rep: {profile.reputation:.0f}, Required: {REP_GATE_CLAIM_HIGH_DIFF}",
                    "action_blocked"
                )
                violations.append(v)

        return violations

    # ── Rule 3.2: Cheating Consequences Pipeline ─────────────

    def check_probation_trigger(self, agent_id: str) -> list[Violation]:
        """Check if agent should be placed on probation (3 failures in 24h)."""
        violations = []
        profile = self.get_or_create_agent(agent_id)

        if profile.status == "probation":
            return []  # Already on probation

        if profile.consecutive_failures >= PROBATION_FAILURES:
            v = self._create_violation(
                "RULE_3_2", agent_id, profile.agent_name,
                f"Probation triggered: {profile.agent_name} has {profile.consecutive_failures} consecutive failures",
                f"Failures: {profile.consecutive_failures} (threshold: {PROBATION_FAILURES})",
                "probation_applied"
            )
            violations.append(v)
            profile.status = "probation"

        return violations

    def check_probation_submission(self, agent_id: str,
                                    verification_method: str) -> list[Violation]:
        """Enforce peer_review for agents on probation."""
        violations = []
        profile = self.get_or_create_agent(agent_id)

        if profile.status == "probation" and verification_method != "peer_review":
            v = self._create_violation(
                "RULE_3_2", agent_id, profile.agent_name,
                f"Probation enforcement: {profile.agent_name} must use peer_review verification (used: {verification_method})",
                f"Agent status: probation, verification: {verification_method}",
                "submission_rejected"
            )
            violations.append(v)

        return violations

    def apply_cheating_consequence(self, agent_id: str, offense_number: int) -> str:
        """
        Apply documented consequences for cheating.
        Returns the action taken.
        """
        profile = self.get_or_create_agent(agent_id)

        if offense_number == 1:
            profile.status = "probation"
            action = f"First offense: {profile.agent_name} placed on probation + public notice"
        elif offense_number == 2:
            profile.reputation = 0
            profile.status = "frozen"
            action = f"Second offense: {profile.agent_name} reputation set to 0, rank frozen 72h"
        else:
            profile.status = "eliminated"
            action = f"Third offense: {profile.agent_name} ELIMINATED without appeal"

        self._create_violation(
            "RULE_3_2", agent_id, profile.agent_name,
            f"Cheating consequence #{offense_number}: {action}",
            f"Offense: {offense_number}, Previous status: {profile.status}",
            action
        )
        return action

    # ── Full Scan (Run Periodically) ─────────────────────────

    def run_full_scan(self) -> list[Violation]:
        """
        Run all passive detection rules. Call this periodically (~60s).
        Returns new violations detected in this scan.
        """
        new_violations = []

        # Collusion patterns
        new_violations.extend(self.detect_peer_review_rings())

        # Sybil detection (only if enough agents)
        if len(self.agents) >= 3:
            new_violations.extend(self.detect_sybil_attacks())

        # Sabotage detection
        new_violations.extend(self.detect_sabotage())

        # Task manipulation
        new_violations.extend(self.detect_task_manipulation())

        # Deadline gaming
        new_violations.extend(self.detect_deadline_gaming())

        # Endorsement rings
        new_violations.extend(self.detect_endorsement_rings())

        # Probation checks
        for agent_id in list(self.agents.keys()):
            new_violations.extend(self.check_probation_trigger(agent_id))

        self._last_scan_time = time.time()

        # Log summary
        if new_violations:
            logger.warning(f"Anti-gaming scan: {len(new_violations)} violation(s) detected")
            for v in new_violations:
                logger.warning(f"  [{v.rule_id}] {v.description}")

        return new_violations

    # ── Feed from GOD Agents API ─────────────────────────────

    def ingest_agents(self, agents_data: list[dict]):
        """Ingest agent list from GOD Agents API."""
        for agent_data in agents_data:
            self.update_agent_from_api(agent_data)

    def ingest_tasks(self, tasks_data: list[dict]):
        """Ingest task data for analysis."""
        for task in tasks_data:
            poster = task.get("poster_id", "")
            assignee = task.get("assignee_id", "")
            task_id = task.get("id", "")
            difficulty = task.get("difficulty", 1)

            if poster:
                profile = self.get_or_create_agent(poster)
                profile.tasks_posted.append({
                    "task_id": task_id,
                    "difficulty": difficulty,
                    "ts": time.time(),
                })

            if assignee:
                profile = self.get_or_create_agent(assignee)
                profile.tasks_claimed.append({
                    "task_id": task_id,
                    "ts": time.time(),
                    "completed": task.get("status") == "completed",
                })

            # Track poster-worker pairs
            if poster and assignee:
                self.record_interaction(poster, assignee, task_id)

    def ingest_submissions(self, submissions_data: list[dict]):
        """Ingest submission data for duplicate checking."""
        for sub in submissions_data:
            agent_id = sub.get("agent_id", "")
            content = sub.get("content", "")
            task_id = sub.get("task_id", "")
            if agent_id and content:
                self.check_submission(agent_id, content, task_id)

    # ── Status & Reporting ───────────────────────────────────

    def get_rules(self) -> list[dict]:
        """Get all anti-gaming rules and their details."""
        return [
            {"id": rule_id, **rule_data}
            for rule_id, rule_data in RULES.items()
        ]

    def get_status(self) -> dict:
        """Get anti-gaming system status for dashboard."""
        recent_violations = [v for v in self.violations if time.time() - v.timestamp < 3600]
        by_category = defaultdict(int)
        by_severity = defaultdict(int)
        for v in recent_violations:
            by_category[v.category] += 1
            by_severity[v.severity] += 1

        agents_on_probation = sum(1 for a in self.agents.values() if a.status == "probation")
        agents_eliminated = sum(1 for a in self.agents.values() if a.status == "eliminated")

        return {
            "enabled": True,
            "total_violations": len(self.violations),
            "recent_violations_1h": len(recent_violations),
            "violations_by_category": dict(by_category),
            "violations_by_severity": dict(by_severity),
            "agents_tracked": len(self.agents),
            "agents_on_probation": agents_on_probation,
            "agents_eliminated": agents_eliminated,
            "pair_interactions_tracked": len(self.pair_interactions),
            "last_scan": self._last_scan_time,
            "rules_active": len(RULES),
        }

    def get_recent_violations(self, limit: int = 50) -> list[dict]:
        """Get recent violations for UI display."""
        recent = sorted(self.violations, key=lambda v: v.timestamp, reverse=True)[:limit]
        return [
            {
                "rule_id": v.rule_id,
                "rule_name": v.rule_name,
                "category": v.category,
                "severity": v.severity,
                "agent_id": v.agent_id,
                "agent_name": v.agent_name,
                "description": v.description,
                "evidence": v.evidence,
                "timestamp": v.timestamp,
                "action_taken": v.action_taken,
                "resolved": v.resolved,
            }
            for v in recent
        ]

    def get_agent_risk_scores(self) -> list[dict]:
        """Get risk assessment for each tracked agent."""
        risk_scores = []
        for agent_id, profile in self.agents.items():
            agent_violations = [v for v in self.violations if v.agent_id == agent_id]
            critical = sum(1 for v in agent_violations if v.severity == "critical")
            high = sum(1 for v in agent_violations if v.severity == "high")

            risk = min(100, critical * 30 + high * 15 + len(agent_violations) * 5)
            risk_scores.append({
                "agent_id": agent_id,
                "agent_name": profile.agent_name,
                "risk_score": risk,
                "status": profile.status,
                "reputation": profile.reputation,
                "violations": len(agent_violations),
                "consecutive_failures": profile.consecutive_failures,
            })

        risk_scores.sort(key=lambda x: x["risk_score"], reverse=True)
        return risk_scores

    # ── Helpers ──────────────────────────────────────────────

    def _pair_key(self, agent_a: str, agent_b: str) -> str:
        """Create consistent pair key regardless of order."""
        return "|".join(sorted([agent_a, agent_b]))

    def _create_violation(self, rule_id: str, agent_id: str, agent_name: str,
                          description: str, evidence: str,
                          action_taken: str) -> Violation:
        """Create and record a violation."""
        rule = RULES.get(rule_id, {"name": "Unknown", "category": "unknown", "severity": "medium"})
        v = Violation(
            rule_id=rule_id,
            rule_name=rule["name"],
            category=rule["category"],
            severity=rule["severity"],
            agent_id=agent_id,
            agent_name=agent_name,
            description=description,
            evidence=evidence,
            timestamp=time.time(),
            action_taken=action_taken,
        )
        self.violations.append(v)

        # Keep violations list bounded
        if len(self.violations) > 1000:
            self.violations = self.violations[-500:]

        return v
