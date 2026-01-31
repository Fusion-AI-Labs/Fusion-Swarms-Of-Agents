"""Self-awareness context injection for agent prompts."""
import json, os, time

_CONTEXT_CACHE = {"text": "", "ts": 0}
_CACHE_TTL = 300  # 5 minutes

def get_performance_context() -> str:
    """Return a brief performance summary for injection into agent prompts.
    Cached for 5 minutes to avoid overhead."""
    now = time.time()
    if now - _CONTEXT_CACHE["ts"] < _CACHE_TTL and _CONTEXT_CACHE["text"]:
        return _CONTEXT_CACHE["text"]

    try:
        from python.helpers.self_awareness import SelfAwarenessEngine
        engine = SelfAwarenessEngine()
        insights = engine.get_insights()

        parts = []
        if insights.get("summary"):
            parts.append(insights["summary"])

        trends = insights.get("trends", {})
        if trends.get("latency_trend"):
            parts.append(f"Latency trend: {trends['latency_trend']}")
        if trends.get("error_trend"):
            parts.append(f"Error trend: {trends['error_trend']}")

        alerts = insights.get("alerts", [])
        if alerts:
            parts.append(f"Active alerts: {', '.join(a.get('message', str(a)) for a in alerts[:3])}")

        recommendations = insights.get("recommendations", [])
        if recommendations:
            parts.append(f"Top recommendation: {recommendations[0]}")

        text = " | ".join(parts) if parts else "No performance data yet."
        _CONTEXT_CACHE["text"] = text
        _CONTEXT_CACHE["ts"] = now
        return text
    except Exception:
        return ""

def format_for_system_prompt(context: str) -> str:
    """Format performance context for inclusion in system prompt."""
    if not context:
        return ""
    return f"\n[Self-Awareness] {context}\n"
