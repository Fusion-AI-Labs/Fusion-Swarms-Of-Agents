from flask_socketio import SocketIO

_socketio = None

def init_socketio(app, **kwargs):
    global _socketio
    _socketio = SocketIO(app, **kwargs)
    return _socketio

def get_socketio():
    return _socketio
