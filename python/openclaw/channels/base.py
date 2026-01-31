"""
OpenClaw Channel Adapter — Base class.

All per-platform adapters inherit from ChannelAdapter and implement its
async interface.  The gateway calls these methods to interact with external
messaging services in a unified way.
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("OpenClawChannelBase")


class ChannelAdapter:
    """
    Abstract base class for channel adapters.

    Subclasses must implement:
      - connect(config)
      - disconnect()
      - send_message(peer, text, attachments)
      - receive_message(raw_event)
      - get_status()
    """

    channel_type: str = "base"

    def __init__(self):
        self.connected: bool = False
        self.config: Dict[str, Any] = {}
        self.error: Optional[str] = None
        self._message_count: int = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self, config: Dict[str, Any]) -> bool:
        """
        Connect to the external messaging service.

        Args:
            config: Platform-specific configuration (tokens, webhooks, etc.)

        Returns:
            True on success, False on failure (details in self.error).
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement connect()"
        )

    async def disconnect(self) -> bool:
        """
        Disconnect from the external messaging service.

        Returns:
            True on success.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement disconnect()"
        )

    # ------------------------------------------------------------------
    # Messaging
    # ------------------------------------------------------------------

    async def send_message(self, peer: str, text: str,
                           attachments: Optional[List[Dict]] = None) -> Dict:
        """
        Send a message to a peer on this channel.

        Args:
            peer: Platform-specific peer identifier (phone number, chat ID, etc.)
            text: Message body.
            attachments: Optional list of attachment dicts
                         ({"type": "image", "url": "..."}).

        Returns:
            A dict with at least {"ok": bool, "message_id": str | None}.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement send_message()"
        )

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a platform-specific inbound event into the common envelope.

        Args:
            raw_event: The raw webhook/event payload from the platform.

        Returns:
            A normalised message dict:
            {
                "channel": "<channel_type>",
                "peer": "<sender_id>",
                "peer_name": "<display_name>",
                "text": "<message_body>",
                "type": "dm" | "group" | "room",
                "attachments": [...],
                "raw": <original_payload>,
                "timestamp": "<iso8601>",
            }
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement receive_message()"
        )

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def get_status(self) -> Dict:
        """
        Return a status dict for this adapter.

        Default implementation -- subclasses may extend.
        """
        return {
            "channel": self.channel_type,
            "connected": self.connected,
            "error": self.error,
            "message_count": self._message_count,
            "config_keys": list(self.config.keys()),
        }

    # ------------------------------------------------------------------
    # Helpers available to subclasses
    # ------------------------------------------------------------------

    def _set_connected(self, config: Dict[str, Any]) -> None:
        """Mark the adapter as connected and store config."""
        self.config = config
        self.connected = True
        self.error = None
        logger.info("Channel %s connected", self.channel_type)

    def _set_disconnected(self) -> None:
        """Mark the adapter as disconnected."""
        self.connected = False
        logger.info("Channel %s disconnected", self.channel_type)

    def _set_error(self, message: str) -> None:
        """Record an error and mark as disconnected."""
        self.error = message
        self.connected = False
        logger.error("Channel %s error: %s", self.channel_type, message)

    def _increment_message_count(self) -> None:
        """Bump the internal message counter."""
        self._message_count += 1
