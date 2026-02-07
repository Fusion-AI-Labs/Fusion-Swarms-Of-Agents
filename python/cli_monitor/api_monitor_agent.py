"""
API Monitor Agents — Specialized agents that monitor external API health,
detect degradations, trigger fixes, and collect learning data.

Integrates with the CLI Monitor daemon to run periodically and emit
notifications when API health issues are detected.
"""

import json
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionAPIMonitorAgent")


@dataclass
class APIHealthIssue:
    """A detected issue with an external API."""
    domain: str
    provider: str
    issue_type: str  # "high_error_rate", "latency_spike", "degraded", "outage", "rate_limited"
    severity: str    # "info", "warning", "critical"
    description: str
    current_value: float = 0.0
    threshold: float = 0.0
    recommended_action: str = ""
    detected_at: float = field(default_factory=time.time)


@dataclass
class APILearningEntry:
    """Data collected for learning from API behavior patterns."""
    domain: str
    provider: str
    event_type: str   # "error_pattern", "latency_trend", "recovery", "degradation"
    data: Dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class APIMonitorAgent:
    """Monitors external API health and triggers automated responses."""

    # Thresholds — tuned for LLM APIs where 15-120s responses are NORMAL.
    # LLM calls involve complex reasoning, large token generation, and
    # model loading (especially local Ollama) so latency is naturally high.
    ERROR_RATE_WARNING = 15.0    # % errors triggers warning (LLM retries are common)
    ERROR_RATE_CRITICAL = 35.0   # % errors triggers critical (>1/3 failing = real problem)
    LATENCY_WARNING_MS = 180000  # 3 min avg latency triggers warning
    LATENCY_CRITICAL_MS = 300000 # 5 min avg latency triggers critical
    RATE_LIMIT_THRESHOLD = 5     # consecutive 429s before escalating

    # Per-provider overrides (some providers are naturally faster/slower)
    _PROVIDER_LATENCY_OVERRIDES = {
        "ollama": {"warning_ms": 300000, "critical_ms": 600000},  # local models: 5min/10min
        "openai": {"warning_ms": 120000, "critical_ms": 300000},  # cloud: 2min/5min
        "anthropic": {"warning_ms": 120000, "critical_ms": 300000},
        "deepseek": {"warning_ms": 180000, "critical_ms": 300000},
        "xai": {"warning_ms": 120000, "critical_ms": 300000},
        "openrouter": {"warning_ms": 180000, "critical_ms": 300000},
        "venice": {"warning_ms": 120000, "critical_ms": 300000},
    }

    def __init__(self):
        self._issues: List[APIHealthIssue] = []
        self._learning_buffer: List[APILearningEntry] = []
        self._domain_baselines: Dict[str, Dict] = {}  # domain -> {avg_latency, error_rate}
        self._consecutive_errors: Dict[str, int] = defaultdict(int)
        self._last_check: float = 0
        self._last_issues: Dict[str, float] = {}  # issue_key -> last_reported_ts
        self._issue_cooldown = 300  # 5 min between re-reports
        self._fix_history: List[Dict] = []
        # Active fix states (queried by daemon & providers)
        self._circuit_state: Dict[str, Dict] = {}   # provider -> circuit breaker state
        self._throttle_state: Dict[str, Dict] = {}   # provider -> throttle state
        self._timeout_overrides: Dict[str, Dict] = {} # provider -> timeout override
        self._token_overrides: Dict[str, Dict] = {}   # provider -> max_tokens override

    def check_all_domains(self, range_hours: int = 1) -> List[APIHealthIssue]:
        """Run health checks on all monitored domains. Called by daemon."""
        from python.helpers.api_call_tracker import get_api_call_tracker
        tracker = get_api_call_tracker()
        domains = tracker.get_domains(range_hours=range_hours)

        issues = []
        now = time.time()
        self._last_check = now

        for d in domains:
            domain = d["domain"]
            provider = d["provider"]
            error_pct = d["error_pct"]
            avg_lat = d["avg_latency_ms"]
            total_calls = d["total_calls"]

            if total_calls < 3:
                continue  # Not enough data

            # Update baseline
            self._update_baseline(domain, avg_lat, error_pct)

            # Check error rate
            if error_pct >= self.ERROR_RATE_CRITICAL:
                issue = self._create_issue(
                    domain, provider, "high_error_rate", "critical",
                    f"{domain}: {error_pct:.1f}% error rate ({total_calls} calls in last {range_hours}h)",
                    error_pct, self.ERROR_RATE_CRITICAL,
                    f"Consider switching to fallback provider, check API status page",
                )
                if issue:
                    issues.append(issue)
            elif error_pct >= self.ERROR_RATE_WARNING:
                issue = self._create_issue(
                    domain, provider, "high_error_rate", "warning",
                    f"{domain}: {error_pct:.1f}% error rate (above {self.ERROR_RATE_WARNING}% threshold)",
                    error_pct, self.ERROR_RATE_WARNING,
                    f"Monitor closely, check provider dashboard",
                )
                if issue:
                    issues.append(issue)

            # Check latency (use per-provider thresholds if available)
            overrides = self._PROVIDER_LATENCY_OVERRIDES.get(provider, {})
            lat_warn = overrides.get("warning_ms", self.LATENCY_WARNING_MS)
            lat_crit = overrides.get("critical_ms", self.LATENCY_CRITICAL_MS)

            if avg_lat >= lat_crit:
                issue = self._create_issue(
                    domain, provider, "latency_spike", "critical",
                    f"{domain}: avg latency {avg_lat:.0f}ms (threshold: {lat_crit}ms)",
                    avg_lat, lat_crit,
                    f"API severely degraded — consider fallback or reducing request volume",
                )
                if issue:
                    issues.append(issue)
            elif avg_lat >= lat_warn:
                issue = self._create_issue(
                    domain, provider, "latency_spike", "warning",
                    f"{domain}: avg latency {avg_lat:.0f}ms (threshold: {lat_warn}ms)",
                    avg_lat, lat_warn,
                    f"API may be experiencing load — monitor for further degradation",
                )
                if issue:
                    issues.append(issue)

            # Check for rate limiting patterns (look at top errors)
            top_errors = tracker.get_top_errors(domain, range_hours=range_hours, limit=5)
            rate_limit_errors = sum(
                e["count"] for e in top_errors
                if "429" in str(e.get("status_code", "")) or "rate" in e.get("error_type", "").lower()
            )
            if rate_limit_errors >= self.RATE_LIMIT_THRESHOLD:
                issue = self._create_issue(
                    domain, provider, "rate_limited", "warning",
                    f"{domain}: {rate_limit_errors} rate limit errors in last {range_hours}h",
                    rate_limit_errors, self.RATE_LIMIT_THRESHOLD,
                    f"Reduce request frequency or upgrade API tier",
                )
                if issue:
                    issues.append(issue)

            # Detect degradation vs baseline
            baseline = self._domain_baselines.get(domain, {})
            baseline_lat = baseline.get("avg_latency", 0)
            if baseline_lat > 0 and avg_lat > baseline_lat * 5 and avg_lat > lat_warn:
                issue = self._create_issue(
                    domain, provider, "degraded", "warning",
                    f"{domain}: latency 3x above baseline ({avg_lat:.0f}ms vs {baseline_lat:.0f}ms baseline)",
                    avg_lat, baseline_lat * 3,
                    f"API performance degraded from established baseline",
                )
                if issue:
                    issues.append(issue)

        self._issues = issues
        return issues

    def _create_issue(self, domain: str, provider: str, issue_type: str,
                      severity: str, description: str, current_value: float,
                      threshold: float, action: str) -> Optional[APIHealthIssue]:
        """Create an issue if it hasn't been reported recently (cooldown)."""
        key = f"{domain}:{issue_type}"
        now = time.time()
        last_reported = self._last_issues.get(key, 0)
        if now - last_reported < self._issue_cooldown:
            return None

        self._last_issues[key] = now

        issue = APIHealthIssue(
            domain=domain,
            provider=provider,
            issue_type=issue_type,
            severity=severity,
            description=description,
            current_value=current_value,
            threshold=threshold,
            recommended_action=action,
        )

        # Record for learning
        self._learning_buffer.append(APILearningEntry(
            domain=domain,
            provider=provider,
            event_type=issue_type,
            data={
                "severity": severity,
                "current_value": current_value,
                "threshold": threshold,
                "description": description[:200],
            },
        ))

        return issue

    def _update_baseline(self, domain: str, avg_latency: float, error_rate: float):
        """Update rolling baseline for a domain (exponential moving average)."""
        if domain not in self._domain_baselines:
            self._domain_baselines[domain] = {
                "avg_latency": avg_latency,
                "error_rate": error_rate,
                "samples": 1,
            }
        else:
            b = self._domain_baselines[domain]
            alpha = 0.3  # Smoothing factor
            b["avg_latency"] = b["avg_latency"] * (1 - alpha) + avg_latency * alpha
            b["error_rate"] = b["error_rate"] * (1 - alpha) + error_rate * alpha
            b["samples"] = min(b["samples"] + 1, 100)

    # ---- Automated Fix Actions ----

    def get_fix_recommendations(self, issue: APIHealthIssue) -> List[Dict]:
        """Generate fix recommendations for an issue — ordered by safest first."""
        fixes = []
        is_ollama = issue.provider == "ollama"

        if issue.issue_type == "high_error_rate":
            # Ollama-specific: restart if high error rate
            if is_ollama:
                fixes.append({
                    "action": "restart_ollama",
                    "description": "Restart Ollama service (local)",
                    "auto_applicable": True,
                    "risk": "low",
                })
            fixes.append({
                "action": "enable_circuit_breaker",
                "description": f"Trip circuit breaker for {issue.domain} (5 min)",
                "auto_applicable": True,
                "risk": "low",
            })
            fixes.append({
                "action": "switch_fallback",
                "description": f"Switch {issue.provider} to next-best provider",
                "auto_applicable": True,
                "risk": "low",
            })

        elif issue.issue_type == "latency_spike":
            if is_ollama:
                fixes.append({
                    "action": "restart_ollama",
                    "description": "Restart Ollama service (may be overloaded)",
                    "auto_applicable": True,
                    "risk": "low",
                })
            fixes.append({
                "action": "increase_timeout",
                "description": "Increase timeout for slow responses",
                "auto_applicable": True,
                "risk": "low",
            })
            fixes.append({
                "action": "reduce_tokens",
                "description": "Reduce max_tokens to speed up responses",
                "auto_applicable": True,
                "risk": "medium",
            })
            fixes.append({
                "action": "switch_fallback",
                "description": f"Switch to faster provider",
                "auto_applicable": True,
                "risk": "low",
            })

        elif issue.issue_type == "rate_limited":
            fixes.append({
                "action": "throttle_requests",
                "description": f"Engage rate throttle for {issue.domain} (10 min)",
                "auto_applicable": True,
                "risk": "low",
            })
            fixes.append({
                "action": "switch_fallback",
                "description": "Distribute load to fallback provider",
                "auto_applicable": True,
                "risk": "low",
            })

        elif issue.issue_type == "degraded":
            fixes.append({
                "action": "monitor_recovery",
                "description": "Continue monitoring for recovery",
                "auto_applicable": True,
                "risk": "low",
            })
            if is_ollama:
                fixes.append({
                    "action": "restart_ollama",
                    "description": "Restart Ollama to clear state",
                    "auto_applicable": True,
                    "risk": "low",
                })

        return fixes

    def apply_fix(self, issue: APIHealthIssue, fix_action: str) -> Dict:
        """Apply an automated fix — takes REAL action, not just advisory."""
        result = {
            "issue": issue.description[:200],
            "action": fix_action,
            "provider": issue.provider,
            "domain": issue.domain,
            "success": False,
            "message": "",
            "applied_at": time.time(),
        }

        try:
            if fix_action == "switch_fallback":
                result = self._fix_switch_fallback(issue, result)

            elif fix_action == "enable_circuit_breaker":
                result = self._fix_circuit_breaker(issue, result)

            elif fix_action == "throttle_requests":
                result = self._fix_throttle(issue, result)

            elif fix_action == "increase_timeout":
                result = self._fix_increase_timeout(issue, result)

            elif fix_action == "reduce_tokens":
                result = self._fix_reduce_tokens(issue, result)

            elif fix_action == "restart_ollama":
                result = self._fix_restart_ollama(result)

            elif fix_action == "monitor_recovery":
                result["success"] = True
                result["message"] = f"Monitoring {issue.domain} for recovery."

            else:
                result["message"] = f"Unknown fix action: {fix_action}"

        except Exception as e:
            result["message"] = f"Fix failed: {str(e)[:200]}"
            logger.error(f"Apply fix '{fix_action}' failed: {e}")

        self._fix_history.append(result)
        if len(self._fix_history) > 100:
            self._fix_history = self._fix_history[-100:]

        # Emit notification about fix attempt
        self._notify_fix(result)
        return result

    def _fix_switch_fallback(self, issue: APIHealthIssue, result: Dict) -> Dict:
        """Demote the failing provider and promote the next-best one."""
        try:
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
            chain = ranker.get_fallback_chain("chat")

            # Find current and next provider
            current_idx = None
            for i, p in enumerate(chain):
                if p.get("provider") == issue.provider:
                    current_idx = i
                    break

            if current_idx is not None and current_idx + 1 < len(chain):
                fallback = chain[current_idx + 1]
                # Store the demotion so the daemon's dispatch prefers the fallback
                self._circuit_state[issue.provider] = {
                    "tripped": True,
                    "tripped_at": time.time(),
                    "fallback_provider": fallback.get("provider"),
                    "fallback_model": fallback.get("model"),
                    "reason": issue.description[:200],
                    "cooldown_until": time.time() + 600,  # 10 min circuit break
                }
                result["success"] = True
                result["message"] = (
                    f"Switched from {issue.provider} to fallback: "
                    f"{fallback.get('provider')} ({fallback.get('model')}). "
                    f"Circuit breaker set for 10 min."
                )
            else:
                result["success"] = False
                result["message"] = f"No fallback available for {issue.provider}."
        except Exception as e:
            result["message"] = f"Fallback switch failed: {e}"
        return result

    def _fix_circuit_breaker(self, issue: APIHealthIssue, result: Dict) -> Dict:
        """Trip circuit breaker — block calls to failing provider for N minutes."""
        self._circuit_state[issue.provider] = {
            "tripped": True,
            "tripped_at": time.time(),
            "reason": issue.description[:200],
            "cooldown_until": time.time() + 300,  # 5 min circuit break
        }
        result["success"] = True
        result["message"] = (
            f"Circuit breaker TRIPPED for {issue.provider} ({issue.domain}). "
            f"Calls will be redirected to fallback for 5 min."
        )
        return result

    def _fix_throttle(self, issue: APIHealthIssue, result: Dict) -> Dict:
        """Set throttle state — the daemon will check this before dispatching."""
        self._throttle_state[issue.provider] = {
            "active": True,
            "set_at": time.time(),
            "min_interval_s": 10,  # At least 10s between calls
            "expires": time.time() + 600,  # 10 min throttle
            "reason": issue.description[:200],
        }
        result["success"] = True
        result["message"] = (
            f"Throttle engaged for {issue.provider}: min 10s between calls for 10 min."
        )
        return result

    def _fix_increase_timeout(self, issue: APIHealthIssue, result: Dict) -> Dict:
        """Bump timeout advice in settings (advisory stored for provider adapter)."""
        self._timeout_overrides[issue.provider] = {
            "timeout_ms": max(int(issue.current_value * 1.5), 120000),
            "set_at": time.time(),
            "expires": time.time() + 1800,  # 30 min override
        }
        result["success"] = True
        result["message"] = (
            f"Timeout override for {issue.provider}: "
            f"{self._timeout_overrides[issue.provider]['timeout_ms']}ms (30 min)."
        )
        return result

    def _fix_reduce_tokens(self, issue: APIHealthIssue, result: Dict) -> Dict:
        """Reduce max_tokens for the slow provider."""
        self._token_overrides[issue.provider] = {
            "max_tokens": 2048,  # Reduce to 2k
            "set_at": time.time(),
            "expires": time.time() + 1800,
        }
        result["success"] = True
        result["message"] = (
            f"Token limit reduced for {issue.provider}: max 2048 tokens for 30 min."
        )
        return result

    def _fix_restart_ollama(self, result: Dict) -> Dict:
        """Restart Ollama service if it's unhealthy."""
        import subprocess
        try:
            # Check if Ollama is responding
            import urllib.request
            try:
                req = urllib.request.Request("http://localhost:11434/api/tags", method="GET")
                urllib.request.urlopen(req, timeout=5)
                result["success"] = True
                result["message"] = "Ollama is already responding — no restart needed."
                return result
            except Exception:
                pass  # Ollama not responding, restart it

            # Try systemctl first, fall back to direct restart
            restart_result = subprocess.run(
                ["systemctl", "restart", "ollama"],
                capture_output=True, text=True, timeout=30,
            )
            if restart_result.returncode == 0:
                result["success"] = True
                result["message"] = "Ollama restarted via systemctl."
                logger.info("Ollama restarted successfully via systemctl")
            else:
                # Try direct restart
                subprocess.run(["pkill", "-f", "ollama"], timeout=5, capture_output=True)
                time.sleep(2)
                subprocess.Popen(
                    ["ollama", "serve"],
                    start_new_session=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                time.sleep(5)
                # Verify
                try:
                    req = urllib.request.Request("http://localhost:11434/api/tags")
                    urllib.request.urlopen(req, timeout=10)
                    result["success"] = True
                    result["message"] = "Ollama restarted directly (ollama serve)."
                except Exception:
                    result["message"] = "Ollama restart attempted but still not responding."

        except Exception as e:
            result["message"] = f"Ollama restart failed: {e}"
        return result

    def _notify_fix(self, result: Dict):
        """Emit notification about a fix attempt."""
        try:
            from python.helpers.notification import NotificationManager
            ntype = "success" if result.get("success") else "warning"
            NotificationManager.send_notification(
                type=ntype,
                priority=10,
                title=f"Auto-Fix: {result.get('action', '?')} ({result.get('provider', '?')})",
                message=result.get("message", "")[:300],
                group="api_auto_fix",
            )
        except Exception:
            pass

    # ---- State queries (used by daemon and providers) ----

    def is_circuit_open(self, provider: str) -> bool:
        """Check if circuit breaker is tripped for a provider."""
        state = self._circuit_state.get(provider)
        if not state or not state.get("tripped"):
            return False
        if time.time() > state.get("cooldown_until", 0):
            # Expired — reset
            state["tripped"] = False
            return False
        return True

    def get_fallback_for(self, provider: str) -> Optional[Dict]:
        """If circuit is open, return the fallback provider info."""
        state = self._circuit_state.get(provider)
        if state and state.get("tripped") and time.time() <= state.get("cooldown_until", 0):
            return {
                "provider": state.get("fallback_provider"),
                "model": state.get("fallback_model"),
            }
        return None

    def is_throttled(self, provider: str) -> Optional[Dict]:
        """Check if a provider is being throttled. Returns throttle info or None."""
        state = self._throttle_state.get(provider)
        if not state or not state.get("active"):
            return None
        if time.time() > state.get("expires", 0):
            state["active"] = False
            return None
        return state

    def get_timeout_override(self, provider: str) -> Optional[int]:
        """Get timeout override in ms for a provider, or None."""
        state = self._timeout_overrides.get(provider)
        if not state:
            return None
        if time.time() > state.get("expires", 0):
            del self._timeout_overrides[provider]
            return None
        return state.get("timeout_ms")

    def get_token_override(self, provider: str) -> Optional[int]:
        """Get max_tokens override for a provider, or None."""
        state = self._token_overrides.get(provider)
        if not state:
            return None
        if time.time() > state.get("expires", 0):
            del self._token_overrides[provider]
            return None
        return state.get("max_tokens")

    # ---- Learning Data ----

    def get_learning_data(self, limit: int = 100) -> List[Dict]:
        """Get recent learning entries for analysis."""
        entries = self._learning_buffer[-limit:]
        return [
            {
                "domain": e.domain,
                "provider": e.provider,
                "event_type": e.event_type,
                "data": e.data,
                "timestamp": e.timestamp,
            }
            for e in entries
        ]

    def get_domain_baselines(self) -> Dict[str, Dict]:
        """Get learned baselines for all domains."""
        return dict(self._domain_baselines)

    # ---- Status ----

    def get_status(self) -> Dict:
        """Agent status for the dashboard."""
        return {
            "active": True,
            "last_check": self._last_check,
            "current_issues": len(self._issues),
            "issues": [
                {
                    "domain": i.domain,
                    "provider": i.provider,
                    "type": i.issue_type,
                    "severity": i.severity,
                    "description": i.description[:200],
                    "action": i.recommended_action[:200],
                    "detected_at": i.detected_at,
                }
                for i in self._issues
            ],
            "domains_monitored": len(self._domain_baselines),
            "baselines": {
                k: {
                    "avg_latency": round(v["avg_latency"], 1),
                    "error_rate": round(v["error_rate"], 1),
                    "samples": v["samples"],
                }
                for k, v in self._domain_baselines.items()
            },
            "learning_entries": len(self._learning_buffer),
            "fix_history_count": len(self._fix_history),
            "circuit_breakers": {
                k: {
                    "tripped": v.get("tripped", False),
                    "fallback": v.get("fallback_provider"),
                    "expires_in": max(0, int(v.get("cooldown_until", 0) - time.time())),
                }
                for k, v in self._circuit_state.items()
                if v.get("tripped") and time.time() <= v.get("cooldown_until", 0)
            },
            "throttles": {
                k: {
                    "min_interval_s": v.get("min_interval_s"),
                    "expires_in": max(0, int(v.get("expires", 0) - time.time())),
                }
                for k, v in self._throttle_state.items()
                if v.get("active") and time.time() <= v.get("expires", 0)
            },
            "timeout_overrides": {
                k: v.get("timeout_ms")
                for k, v in self._timeout_overrides.items()
                if time.time() <= v.get("expires", 0)
            },
        }

    def get_fix_history(self, limit: int = 20) -> List[Dict]:
        return self._fix_history[-limit:]


# Singleton
_agent: Optional[APIMonitorAgent] = None


def get_api_monitor_agent() -> APIMonitorAgent:
    global _agent
    if _agent is None:
        _agent = APIMonitorAgent()
    return _agent
