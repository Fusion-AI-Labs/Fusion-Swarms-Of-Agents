"""Post-response hook for self-awareness auto-tuning."""
import asyncio, time, threading

_CALL_COUNT = 0
_TUNE_EVERY_N = 50  # Auto-tune after every N responses
_LAST_TUNE = 0
_MIN_TUNE_INTERVAL = 300  # Minimum 5 minutes between auto-tunes
_lock = threading.Lock()

def on_response_complete(model: str = None, latency_ms: float = 0, success: bool = True):
    """Called after each model response completes. Triggers auto-tune periodically."""
    global _CALL_COUNT, _LAST_TUNE

    with _lock:
        _CALL_COUNT += 1
        count = _CALL_COUNT

    now = time.time()
    if count % _TUNE_EVERY_N == 0 and (now - _LAST_TUNE) > _MIN_TUNE_INTERVAL:
        _LAST_TUNE = now
        # Run auto-tune in background thread to not block response
        threading.Thread(target=_run_auto_tune, daemon=True).start()

def _run_auto_tune():
    """Run auto-tune in a background thread."""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            from python.helpers.self_awareness import SelfAwarenessEngine
            engine = SelfAwarenessEngine()
            loop.run_until_complete(engine.auto_tune())

            # Store insights in memory
            report = loop.run_until_complete(engine.generate_self_report())
            if report:
                from python.helpers.self_awareness_memory import store_performance_insight
                loop.run_until_complete(store_performance_insight(
                    f"Auto-tune report: {report}",
                    {"trigger": "periodic", "call_count": _CALL_COUNT}
                ))
        finally:
            loop.close()
    except Exception:
        pass  # Best-effort, don't crash the main process

def get_stats() -> dict:
    """Get hook statistics."""
    return {
        "total_calls": _CALL_COUNT,
        "tune_every_n": _TUNE_EVERY_N,
        "last_tune": _LAST_TUNE,
        "min_tune_interval": _MIN_TUNE_INTERVAL,
    }
