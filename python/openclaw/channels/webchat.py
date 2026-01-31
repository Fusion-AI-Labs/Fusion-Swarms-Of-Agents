"""
OpenClaw Channel Adapter -- WebChat

The simplest adapter, designed for the dashboard's built-in chat widget.
No external service connection required; messages are handled entirely
in-process via the gateway.

Config keys:
    (none required -- this adapter is always available)
    max_history : int  - max messages to retain per peer (default 200)
"""

import logging
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from python.openclaw.channels.base import ChannelAdapter

logger = logging.getLogger("OpenClawWebChat")


class WebChatAdapter(ChannelAdapter):
    channel_type = "webchat"

    def __init__(self):
        super().__init__()
        self._history: Dict[str, List[Dict]] = {}  # peer -> messages

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self, config: Dict[str, Any]) -> bool:
        """WebChat is always available; connect is a no-op."""
        self._set_connected(config)
        return True

    async def disconnect(self) -> bool:
        """Clear history and mark disconnected."""
        self._history.clear()
        self._set_disconnected()
        return True

    # ------------------------------------------------------------------
    # Messaging
    # ------------------------------------------------------------------

    async def send_message(self, peer: str, text: str,
                           attachments: Optional[List[Dict]] = None) -> Dict:
        """
        'Send' a message to a webchat peer.

        Since webchat is in-process, this just records the outbound message
        in the history so the dashboard can poll or subscribe for it.
        """
        msg_id = secrets.token_hex(8)
        now = datetime.now(timezone.utc).isoformat()

        record = {
            "id": msg_id,
            "direction": "outbound",
            "peer": peer,
            "text": text,
            "attachments": attachments or [],
            "timestamp": now,
        }

        self._append_history(peer, record)
        self._increment_message_count()

        return {"ok": True, "message_id": msg_id, "timestamp": now}

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a webchat inbound message.

        Expected shape (from the dashboard widget):
            {
                "peer": "user-session-id",
                "peer_name": "Dashboard User",
                "text": "Hello there",
                "attachments": []
            }
        """
        peer = raw_event.get("peer", raw_event.get("sender_id", "anonymous"))
        peer_name = raw_event.get("peer_name", raw_event.get("sender_name", "User"))
        text = raw_event.get("text", raw_event.get("message", ""))
        attachments = raw_event.get("attachments", [])
        now = datetime.now(timezone.utc).isoformat()

        msg_id = secrets.token_hex(8)

        record = {
            "id": msg_id,
            "direction": "inbound",
            "peer": peer,
            "text": text,
            "attachments": attachments,
            "timestamp": now,
        }
        self._append_history(peer, record)
        self._increment_message_count()

        return {
            "channel": self.channel_type,
            "peer": peer,
            "peer_name": peer_name,
            "text": text,
            "type": "dm",
            "attachments": attachments,
            "raw": raw_event,
            "timestamp": now,
        }

    # ------------------------------------------------------------------
    # WebChat-specific helpers
    # ------------------------------------------------------------------

    def get_history(self, peer: str, limit: int = 50) -> List[Dict]:
        """Return message history for a webchat peer."""
        messages = self._history.get(peer, [])
        return messages[-limit:]

    def list_peers(self) -> List[str]:
        """Return all known webchat peer IDs."""
        return list(self._history.keys())

    def clear_history(self, peer: Optional[str] = None) -> Dict:
        """Clear history for a specific peer, or all peers."""
        if peer:
            self._history.pop(peer, None)
            return {"ok": True, "cleared": peer}
        count = len(self._history)
        self._history.clear()
        return {"ok": True, "cleared_peers": count}

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def get_status(self) -> Dict:
        base = super().get_status()
        base["active_peers"] = len(self._history)
        total_messages = sum(len(msgs) for msgs in self._history.values())
        base["total_history_messages"] = total_messages
        return base

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _append_history(self, peer: str, record: Dict) -> None:
        """Append a message record to peer history, with bounded size."""
        max_history = self.config.get("max_history", 200)
        if peer not in self._history:
            self._history[peer] = []
        self._history[peer].append(record)
        if len(self._history[peer]) > max_history:
            self._history[peer] = self._history[peer][-max_history:]
