"""
OpenClaw Gateway — Multi-channel messaging control plane.

Provides a WebSocket-based gateway for managing channels, nodes, sessions,
agent routing, and DM policy enforcement across WhatsApp, Telegram, Slack,
Discord, and other messaging platforms.
"""

from python.openclaw.gateway import OpenClawGateway, Channel, Node, Session, RoutingRule

_gateway_instance = None


def get_openclaw_gateway() -> OpenClawGateway:
    """Return the singleton OpenClaw gateway instance."""
    global _gateway_instance
    if _gateway_instance is None:
        _gateway_instance = OpenClawGateway()
    return _gateway_instance


__all__ = [
    "OpenClawGateway",
    "Channel",
    "Node",
    "Session",
    "RoutingRule",
    "get_openclaw_gateway",
]
