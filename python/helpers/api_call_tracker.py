"""
External API Call Tracker — Records and aggregates all outbound HTTP calls.

Provides SigNoz-style domain overview, endpoint stats, status code breakdown,
rate/latency timeseries, top errors, and dependent service tracking.

Data source: performance_journal.jsonl (already logs every LLM call)
enriched with domain/endpoint mapping from the provider registry.
"""

import json
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from python.helpers.performance_log import get_performance_log, PerformanceLog
from python.helpers.cost_tracker import estimate_cost

logger = logging.getLogger("FusionAPICallTracker")

# Separate log for HTTP-level call details (richer than perf journal)
API_LOG_PATH = Path("logs/api_calls.jsonl")
API_LOG_MAX_MB = 30

# Map provider IDs to their known API domains and base endpoints
PROVIDER_DOMAINS = {
    "anthropic":   {"domain": "api.anthropic.com",      "endpoints": ["/v1/messages", "/v1/complete"], "color": "#D4A574"},
    "openai":      {"domain": "api.openai.com",         "endpoints": ["/v1/chat/completions", "/v1/embeddings", "/v1/audio/speech", "/v1/audio/transcriptions"], "color": "#10A37F"},
    "deepseek":    {"domain": "api.deepseek.com",       "endpoints": ["/chat/completions", "/user/balance"], "color": "#4A90D9"},
    "google":      {"domain": "generativelanguage.googleapis.com", "endpoints": ["/v1beta/models/{model}:generateContent"], "color": "#4285F4"},
    "xai":         {"domain": "api.x.ai",               "endpoints": ["/v1/chat/completions"], "color": "#1DA1F2"},
    "venice":      {"domain": "api.venice.ai",          "endpoints": ["/api/v1/chat/completions", "/api/v1/models"], "color": "#FF6B6B"},
    "openrouter":  {"domain": "openrouter.ai",          "endpoints": ["/api/v1/chat/completions", "/api/v1/auth/key"], "color": "#FF9500"},
    "moonshot":    {"domain": "api.moonshot.cn",         "endpoints": ["/v1/chat/completions"], "color": "#6C5CE7"},
    "ollama":      {"domain": "localhost:11434",         "endpoints": ["/api/generate", "/api/chat", "/api/tags", "/api/embeddings"], "color": "#FFFFFF"},
    "perplexity":  {"domain": "api.perplexity.ai",      "endpoints": ["/chat/completions"], "color": "#20B2AA"},
    "mistral":     {"domain": "api.mistral.ai",         "endpoints": ["/v1/chat/completions"], "color": "#FF7000"},
    "groq":        {"domain": "api.groq.com",           "endpoints": ["/openai/v1/chat/completions"], "color": "#F55036"},
    "together":    {"domain": "api.together.xyz",       "endpoints": ["/v1/chat/completions"], "color": "#7C3AED"},
    "fireworks":   {"domain": "api.fireworks.ai",       "endpoints": ["/inference/v1/chat/completions"], "color": "#FF6347"},
    "zhipu":       {"domain": "open.bigmodel.cn",       "endpoints": ["/api/paas/v4/chat/completions"], "color": "#00D4AA"},
    "elevenlabs":  {"domain": "api.elevenlabs.io",      "endpoints": ["/v1/text-to-speech/{voice_id}"], "color": "#4A90FF"},
    "deepgram":    {"domain": "api.deepgram.com",       "endpoints": ["/v1/listen", "/v1/speak"], "color": "#13EF93"},
    "assemblyai":  {"domain": "api.assemblyai.com",     "endpoints": ["/v2/transcript", "/v2/realtime"], "color": "#FF6F61"},
    "god_agents":  {"domain": "localhost:8080",          "endpoints": ["/api/agents", "/api/tasks", "/api/metrics"], "color": "#FFD700"},
}

CACHE_TTL = 120  # 2 minutes

# Per-provider latency thresholds (ms) — tuned for LLM APIs.
# LLM calls take 15-120s normally; local Ollama can take 1-5 min for large models.
_PROVIDER_LATENCY_WARNING = {
    "ollama": 300000,     # 5 min (local model loading + inference)
    "openai": 120000,     # 2 min
    "anthropic": 120000,
    "deepseek": 180000,   # 3 min
    "xai": 120000,
    "openrouter": 180000,
    "venice": 120000,
}
_PROVIDER_LATENCY_CRITICAL = {
    "ollama": 600000,     # 10 min
    "openai": 300000,     # 5 min
    "anthropic": 300000,
    "deepseek": 300000,
    "xai": 300000,
    "openrouter": 300000,
    "venice": 300000,
}


def _provider_to_domain(provider: str) -> str:
    """Get domain for a known provider."""
    info = PROVIDER_DOMAINS.get(provider, {})
    return info.get("domain", f"{provider}.api.unknown")


def _provider_color(provider: str) -> str:
    info = PROVIDER_DOMAINS.get(provider, {})
    return info.get("color", "#8b5cf6")


def _infer_endpoint(provider: str, task_type: str) -> str:
    """Infer the most likely endpoint from provider + task type."""
    info = PROVIDER_DOMAINS.get(provider, {})
    eps = info.get("endpoints", [])
    if not eps:
        return f"/v1/{task_type or 'unknown'}"
    # Basic heuristic: chat/tool_call -> completions, embedding -> embeddings
    task = (task_type or "").lower()
    for ep in eps:
        if "embed" in task and "embed" in ep:
            return ep
        if "audio" in task and "audio" in ep:
            return ep
        if "speech" in task and "speech" in ep:
            return ep
    return eps[0]  # default to first endpoint


def _status_from_entry(entry: Dict) -> int:
    """Derive HTTP-like status code from a perf entry."""
    if entry.get("success", True):
        return 200
    error_type = (entry.get("error_type", "") or "").lower()
    if "timeout" in error_type:
        return 504
    if "rate" in error_type or "429" in error_type or "throttl" in error_type:
        return 429
    if "auth" in error_type or "key" in error_type or "401" in error_type:
        return 401
    if "not_found" in error_type or "404" in error_type:
        return 404
    if "overload" in error_type or "503" in error_type:
        return 503
    if "server" in error_type or "500" in error_type:
        return 500
    return 502  # generic error


def _status_class(code: int) -> str:
    if 200 <= code < 300:
        return "2xx"
    if 300 <= code < 400:
        return "3xx"
    if 400 <= code < 500:
        return "4xx"
    return "5xx"


class APICallTracker:
    """Aggregates external API call data from the performance journal."""

    def __init__(self, perf_log: Optional[PerformanceLog] = None):
        self._perf_log = perf_log or get_performance_log()
        self._lock = Lock()
        self._cache: Dict[str, Any] = {}
        self._cache_ts: Dict[str, float] = {}

    def _get_entries(self, range_hours: int) -> List[Dict]:
        """Get perf log entries for the given range, with cache."""
        cache_key = f"api_entries_{range_hours}"
        now = time.time()
        if cache_key in self._cache and now - self._cache_ts.get(cache_key, 0) < CACHE_TTL:
            return self._cache[cache_key]

        cutoff = datetime.now(timezone.utc) - timedelta(hours=range_hours)
        cutoff_iso = cutoff.isoformat()
        entries = self._perf_log.query(last_n=50000, since=cutoff_iso)

        self._cache[cache_key] = entries
        self._cache_ts[cache_key] = now
        return entries

    def _enrich_entry(self, entry: Dict) -> Dict:
        """Add domain, endpoint, status_code to a perf entry."""
        provider = entry.get("provider", "unknown")
        task_type = entry.get("task_type", "")
        return {
            **entry,
            "domain": _provider_to_domain(provider),
            "endpoint": _infer_endpoint(provider, task_type),
            "status_code": _status_from_entry(entry),
            "domain_color": _provider_color(provider),
        }

    # ---- Domain Overview ----

    def get_domains(self, range_hours: int = 24, search: str = "",
                    show_local: bool = True) -> List[Dict]:
        """SigNoz-style domain overview table.
        Returns: [{domain, provider, endpoints_in_use, last_used, rate_ops_s,
                   error_pct, avg_latency_ms, total_calls, color, status}]
        """
        entries = self._get_entries(range_hours)
        if not entries:
            return []

        # Group by provider (proxy for domain)
        domains: Dict[str, Dict] = {}
        now_ts = time.time()

        for e in entries:
            provider = e.get("provider", "unknown")
            domain = _provider_to_domain(provider)

            if search and search.lower() not in domain.lower() and search.lower() not in provider.lower():
                continue
            if not show_local and ("localhost" in domain or "127.0.0.1" in domain):
                continue

            if domain not in domains:
                domains[domain] = {
                    "domain": domain,
                    "provider": provider,
                    "color": _provider_color(provider),
                    "endpoints": set(),
                    "total_calls": 0,
                    "errors": 0,
                    "total_latency": 0.0,
                    "last_used_ts": "",
                }

            d = domains[domain]
            d["endpoints"].add(_infer_endpoint(provider, e.get("task_type", "")))
            d["total_calls"] += 1
            if not e.get("success", True):
                d["errors"] += 1
            d["total_latency"] += e.get("latency_ms", 0)
            ts = e.get("timestamp", "")
            if ts > d["last_used_ts"]:
                d["last_used_ts"] = ts

        # Compute derived fields
        range_seconds = range_hours * 3600
        result = []
        for d in domains.values():
            calls = d["total_calls"]
            err_pct = round((d["errors"] / calls) * 100, 1) if calls else 0
            avg_lat = round(d["total_latency"] / calls, 1) if calls else 0

            # Determine health status — thresholds tuned for LLM APIs where
            # 15-120s responses and occasional retries are NORMAL.
            # Matches api_monitor_agent thresholds.
            provider = d["provider"]
            lat_crit = _PROVIDER_LATENCY_CRITICAL.get(provider, 300000)  # 5 min default
            lat_warn = _PROVIDER_LATENCY_WARNING.get(provider, 180000)   # 3 min default

            if err_pct > 35 or avg_lat > lat_crit:
                status = "error"
            elif err_pct > 15 or avg_lat > lat_warn:
                status = "warn"
            elif calls > 0:
                status = "ok"
            else:
                status = "unknown"

            # Last used relative
            last_used = ""
            if d["last_used_ts"]:
                try:
                    lu_dt = datetime.fromisoformat(d["last_used_ts"].replace("Z", "+00:00"))
                    delta = datetime.now(timezone.utc) - lu_dt
                    if delta.total_seconds() < 3600:
                        last_used = f"{int(delta.total_seconds() / 60)}m ago"
                    elif delta.total_seconds() < 86400:
                        last_used = f"{int(delta.total_seconds() / 3600)}h ago"
                    else:
                        last_used = f"{int(delta.days)}d ago"
                except (ValueError, TypeError):
                    last_used = d["last_used_ts"][:16]

            result.append({
                "domain": d["domain"],
                "provider": d["provider"],
                "color": d["color"],
                "endpoints_in_use": len(d["endpoints"]),
                "last_used": last_used,
                "rate_ops_s": round(calls / range_seconds, 2) if range_seconds else 0,
                "error_pct": err_pct,
                "avg_latency_ms": round(d["total_latency"] / calls, 1) if calls else 0,
                "total_calls": calls,
                "status": status,
            })

        result.sort(key=lambda x: x["total_calls"], reverse=True)
        return result

    # ---- Endpoint Details (for a specific domain) ----

    def get_endpoints(self, domain: str, range_hours: int = 24) -> List[Dict]:
        """All endpoints for a specific domain.
        Returns: [{endpoint, num_calls, latency_ms, last_used, error_pct}]
        """
        entries = self._get_entries(range_hours)
        eps: Dict[str, Dict] = {}

        for e in entries:
            provider = e.get("provider", "unknown")
            d = _provider_to_domain(provider)
            if d != domain:
                continue

            ep = _infer_endpoint(provider, e.get("task_type", ""))
            if ep not in eps:
                eps[ep] = {"endpoint": ep, "calls": 0, "errors": 0,
                           "total_latency": 0.0, "last_used_ts": ""}

            eps[ep]["calls"] += 1
            if not e.get("success", True):
                eps[ep]["errors"] += 1
            eps[ep]["total_latency"] += e.get("latency_ms", 0)
            ts = e.get("timestamp", "")
            if ts > eps[ep]["last_used_ts"]:
                eps[ep]["last_used_ts"] = ts

        result = []
        for ep_data in eps.values():
            calls = ep_data["calls"]
            result.append({
                "endpoint": ep_data["endpoint"],
                "num_calls": calls,
                "latency_ms": round(ep_data["total_latency"] / calls, 1) if calls else 0,
                "last_used": ep_data["last_used_ts"][:16] if ep_data["last_used_ts"] else "",
                "error_pct": round((ep_data["errors"] / calls) * 100, 1) if calls else 0,
            })
        result.sort(key=lambda x: x["num_calls"], reverse=True)
        return result

    # ---- Endpoint Stats ----

    def get_endpoint_stats(self, domain: str, endpoint: Optional[str] = None,
                           range_hours: int = 24) -> Dict:
        """Aggregated stats for a domain or specific endpoint.
        Returns: {rate_ops_s, avg_latency_ms, error_pct, last_used,
                  dependent_services: [{service, calls, avg_latency, error_pct, rate}],
                  status_codes: [{code, count, rate, p99_latency}]}
        """
        entries = self._get_entries(range_hours)
        range_seconds = range_hours * 3600

        # Filter to domain (and optionally endpoint)
        filtered = []
        for e in entries:
            provider = e.get("provider", "unknown")
            if _provider_to_domain(provider) != domain:
                continue
            if endpoint:
                ep = _infer_endpoint(provider, e.get("task_type", ""))
                if ep != endpoint:
                    continue
            filtered.append(self._enrich_entry(e))

        if not filtered:
            return {"rate_ops_s": 0, "avg_latency_ms": 0, "error_pct": 0,
                    "last_used": "", "total_calls": 0,
                    "dependent_services": [], "status_codes": []}

        total = len(filtered)
        errors = sum(1 for e in filtered if not e.get("success", True))
        total_latency = sum(e.get("latency_ms", 0) for e in filtered)
        last_ts = max(e.get("timestamp", "") for e in filtered)

        # Status code breakdown
        sc_agg: Dict[int, Dict] = defaultdict(lambda: {"count": 0, "latencies": []})
        for e in filtered:
            code = e["status_code"]
            sc_agg[code]["count"] += 1
            sc_agg[code]["latencies"].append(e.get("latency_ms", 0))

        status_codes = []
        for code, data in sorted(sc_agg.items()):
            lats = sorted(data["latencies"])
            p99_idx = min(int(len(lats) * 0.99), len(lats) - 1)
            status_codes.append({
                "code": code,
                "class": _status_class(code),
                "count": data["count"],
                "rate_ops_s": round(data["count"] / range_seconds, 3) if range_seconds else 0,
                "p99_latency_ms": round(lats[p99_idx], 1) if lats else 0,
            })

        # Dependent services (which task_types / context_ids are calling)
        svc_agg: Dict[str, Dict] = defaultdict(lambda: {
            "calls": 0, "errors": 0, "total_latency": 0.0
        })
        for e in filtered:
            # Use task_type as "service" proxy
            svc = e.get("task_type", "unknown") or "unknown"
            svc_agg[svc]["calls"] += 1
            if not e.get("success", True):
                svc_agg[svc]["errors"] += 1
            svc_agg[svc]["total_latency"] += e.get("latency_ms", 0)

        dep_services = []
        for svc_name, svc_data in svc_agg.items():
            c = svc_data["calls"]
            dep_services.append({
                "service": svc_name,
                "calls": c,
                "avg_latency_ms": round(svc_data["total_latency"] / c, 1) if c else 0,
                "error_pct": round((svc_data["errors"] / c) * 100, 1) if c else 0,
                "rate_ops_s": round(c / range_seconds, 3) if range_seconds else 0,
            })
        dep_services.sort(key=lambda x: x["calls"], reverse=True)

        return {
            "total_calls": total,
            "rate_ops_s": round(total / range_seconds, 2) if range_seconds else 0,
            "avg_latency_ms": round(total_latency / total, 1) if total else 0,
            "error_pct": round((errors / total) * 100, 1) if total else 0,
            "last_used": last_ts[:16] if last_ts else "",
            "dependent_services": dep_services,
            "status_codes": status_codes,
        }

    # ---- Timeseries (Rate or Latency over time) ----

    def get_timeseries(self, domain: str, endpoint: Optional[str] = None,
                       range_hours: int = 24, metric: str = "rate",
                       granularity: str = "hourly") -> List[Dict]:
        """Time-bucketed data for rate or latency charts.
        metric: 'rate' | 'latency' | 'errors' | 'status_codes'
        """
        entries = self._get_entries(range_hours)

        # Filter
        filtered = []
        for e in entries:
            provider = e.get("provider", "unknown")
            if _provider_to_domain(provider) != domain:
                continue
            if endpoint:
                ep = _infer_endpoint(provider, e.get("task_type", ""))
                if ep != endpoint:
                    continue
            filtered.append(self._enrich_entry(e))

        if not filtered:
            return []

        # Bucket
        from python.helpers.meter_aggregator import _bucket_key
        buckets: Dict[str, Dict] = defaultdict(lambda: {
            "calls": 0, "errors": 0, "total_latency": 0.0, "latencies": [],
            "status_2xx": 0, "status_4xx": 0, "status_5xx": 0,
        })

        for e in filtered:
            bk = _bucket_key(e.get("timestamp", ""), granularity)
            b = buckets[bk]
            b["calls"] += 1
            b["total_latency"] += e.get("latency_ms", 0)
            b["latencies"].append(e.get("latency_ms", 0))
            sc = e["status_code"]
            if not e.get("success", True):
                b["errors"] += 1
            if 200 <= sc < 300:
                b["status_2xx"] += 1
            elif 400 <= sc < 500:
                b["status_4xx"] += 1
            elif sc >= 500:
                b["status_5xx"] += 1

        # Compute bucket duration for rate calculation
        bucket_seconds = 3600 if granularity == "hourly" else 86400

        result = []
        for bk in sorted(buckets.keys()):
            b = buckets[bk]
            calls = b["calls"]
            lats = sorted(b["latencies"]) if b["latencies"] else [0]
            p99_idx = min(int(len(lats) * 0.99), len(lats) - 1)
            result.append({
                "bucket": bk,
                "calls": calls,
                "rate_ops_s": round(calls / bucket_seconds, 3),
                "avg_latency_ms": round(b["total_latency"] / calls, 1) if calls else 0,
                "p99_latency_ms": round(lats[p99_idx], 1),
                "errors": b["errors"],
                "error_pct": round((b["errors"] / calls) * 100, 1) if calls else 0,
                "status_2xx": b["status_2xx"],
                "status_4xx": b["status_4xx"],
                "status_5xx": b["status_5xx"],
            })

        return result

    # ---- Top Errors ----

    def get_top_errors(self, domain: str, range_hours: int = 24,
                       limit: int = 10) -> List[Dict]:
        """Top N errors for a domain, grouped by endpoint + error_type.
        Returns: [{endpoint, status_code, error_type, count, last_seen}]
        """
        entries = self._get_entries(range_hours)

        error_agg: Dict[str, Dict] = {}
        for e in entries:
            if e.get("success", True):
                continue
            provider = e.get("provider", "unknown")
            if _provider_to_domain(provider) != domain:
                continue

            ep = _infer_endpoint(provider, e.get("task_type", ""))
            err_type = e.get("error_type", "unknown") or "unknown"
            key = f"{ep}|{err_type}"

            if key not in error_agg:
                error_agg[key] = {
                    "endpoint": ep,
                    "status_code": _status_from_entry(e),
                    "error_type": err_type,
                    "count": 0,
                    "last_seen": "",
                }
            error_agg[key]["count"] += 1
            ts = e.get("timestamp", "")
            if ts > error_agg[key]["last_seen"]:
                error_agg[key]["last_seen"] = ts

        result = sorted(error_agg.values(), key=lambda x: x["count"], reverse=True)
        return result[:limit]

    # ---- Call Response Status (status code distribution over time) ----

    def get_status_timeseries(self, domain: str, endpoint: Optional[str] = None,
                              range_hours: int = 24, granularity: str = "hourly") -> List[Dict]:
        """Status code distribution over time for the call response status chart."""
        return self.get_timeseries(domain, endpoint, range_hours, "status_codes", granularity)

    def invalidate_cache(self):
        self._cache.clear()
        self._cache_ts.clear()


# ---- API Call Logger (optional: log extra HTTP-level details) ----

class APICallLogger:
    """Optional: logs richer HTTP-level call data beyond what perf journal captures."""

    def __init__(self, path: Optional[Path] = None):
        self._path = path or API_LOG_PATH
        self._lock = Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def log_call(self, domain: str, endpoint: str, method: str = "POST",
                 status_code: int = 200, latency_ms: float = 0,
                 request_size: int = 0, response_size: int = 0,
                 error: str = "", provider: str = "", model: str = "",
                 service: str = "", trace_id: str = ""):
        """Log an individual HTTP call."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "domain": domain,
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 1),
            "request_size": request_size,
            "response_size": response_size,
            "error": error[:300] if error else "",
            "provider": provider,
            "model": model,
            "service": service,
            "trace_id": trace_id,
        }
        with self._lock:
            try:
                self._rotate_if_needed()
                with open(self._path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, separators=(",", ":")) + "\n")
            except Exception as e:
                logger.error(f"Failed to log API call: {e}")

    def _rotate_if_needed(self):
        if not self._path.exists():
            return
        try:
            if self._path.stat().st_size > API_LOG_MAX_MB * 1024 * 1024:
                rotated = self._path.with_suffix(
                    f".{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.jsonl"
                )
                self._path.rename(rotated)
        except Exception:
            pass


# Singletons
_tracker: Optional[APICallTracker] = None
_logger: Optional[APICallLogger] = None


def get_api_call_tracker() -> APICallTracker:
    global _tracker
    if _tracker is None:
        _tracker = APICallTracker()
    return _tracker


def get_api_call_logger() -> APICallLogger:
    global _logger
    if _logger is None:
        _logger = APICallLogger()
    return _logger
