from flask import request
from flask_socketio import SocketIO, join_room, leave_room, emit
from python.helpers import socket_handler
from python.helpers.print_style import PrintStyle

socketio: SocketIO = socket_handler.get_socketio()

@socketio.on("connect")
def handle_connect():
    """Handle client connection."""
    PrintStyle().debug("Client connected")
    # Client should send context ID after connecting.
    # For now, we don't join any room automatically.

@socketio.on("disconnect")
def handle_disconnect():
    """Handle client disconnection."""
    PrintStyle().debug("Client disconnected")
    # Remove client from any room they might have joined
    # (This is tricky as we don't track client IDs explicitly here,
    #  but SocketIO handles leaving rooms automatically on disconnect by default
    #  if we manage rooms properly when joining).

@socketio.on("join_context")
def handle_join_context(data):
    """Handle client joining a specific context room."""
    context_id = data.get("context_id")
    if not context_id:
        PrintStyle().error("join_context event received without context_id")
        return

    PrintStyle().debug(f"Client joining context room: {context_id}")
    try:
        join_room(context_id)
        # Emit a confirmation or initial state if needed
        emit("joined_context", {"context_id": context_id, "status": "success"})
    except Exception as e:
        PrintStyle().error(f"Error joining context room {context_id}: {e}")
        emit("joined_context", {"context_id": context_id, "status": "error", "message": str(e)})

@socketio.on("leave_context")
def handle_leave_context(data):
    """Handle client leaving a specific context room."""
    context_id = data.get("context_id")
    if not context_id:
        PrintStyle().error("leave_context event received without context_id")
        return

    PrintStyle().debug(f"Client leaving context room: {context_id}")
    try:
        leave_room(context_id)
        emit("left_context", {"context_id": context_id, "status": "success"})
    except Exception as e:
        PrintStyle().error(f"Error leaving context room {context_id}: {e}")
        emit("left_context", {"context_id": context_id, "status": "error", "message": str(e)})

# Note: 'log_update' events are now emitted directly from Log._update_item.
# Clients will need to subscribe to these events.
# The poll endpoint is still used for initial sync and other states.

@socketio.on("join_swarm")
def handle_join_swarm():
    """Join the swarm updates room for real-time execution progress."""
    join_room("swarm_updates")
    emit("joined_swarm", {"status": "success"})

@socketio.on("leave_swarm")
def handle_leave_swarm():
    """Leave the swarm updates room."""
    leave_room("swarm_updates")
