import time
from python.helpers import settings


def emit_model_change(changes: dict, reason: str = "auto"):
    """Emit model_change event via Socket.IO to all connected clients."""
    from python.helpers.socket_handler import get_socketio

    socketio = get_socketio()
    if not socketio:
        return

    # Build event payload with current model/provider settings
    current = settings.get_settings()
    model_keys = [
        "chat_model_provider", "chat_model_name",
        "util_model_provider", "util_model_name",
        "browser_model_provider", "browser_model_name",
        "embed_model_provider", "embed_model_name",
    ]

    event_data = {
        "changes": changes,
        "reason": reason,
        "timestamp": time.time(),
        "new_settings": {k: current.get(k, "") for k in model_keys},
    }

    try:
        from agent import AgentContext
        for ctx_id in AgentContext._contexts:
            socketio.emit("model_change", event_data, room=ctx_id)
    except Exception:
        # Fallback: broadcast to all
        socketio.emit("model_change", event_data)
