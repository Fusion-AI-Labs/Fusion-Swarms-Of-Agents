from flask_socketio import SocketIO

_socketio = None

def init_socketio(app, **kwargs):
    global _socketio
    # Ensure websocket transport is preferred for instant responses
    # Polling adds latency (HTTP request/response cycle per message)
    if 'transports' not in kwargs:
        kwargs['transports'] = ['websocket', 'polling']
    _socketio = SocketIO(app, **kwargs)
    return _socketio

def get_socketio():
    return _socketio

def emit_to_all(event, data, **kwargs):
    """Convenience: emit to all connected clients without blocking."""
    sio = get_socketio()
    if sio:
        sio.emit(event, data, **kwargs)
