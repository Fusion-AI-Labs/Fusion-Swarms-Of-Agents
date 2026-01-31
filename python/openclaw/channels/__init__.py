"""
OpenClaw Channel Adapters — Per-platform messaging integrations.

Each adapter implements the ChannelAdapter interface defined in base.py,
normalising platform-specific message formats into a common envelope.
"""

from python.openclaw.channels.base import ChannelAdapter
from python.openclaw.channels.whatsapp import WhatsAppAdapter
from python.openclaw.channels.telegram import TelegramAdapter
from python.openclaw.channels.slack import SlackAdapter
from python.openclaw.channels.discord import DiscordAdapter
from python.openclaw.channels.webchat import WebChatAdapter

ADAPTER_REGISTRY = {
    "whatsapp": WhatsAppAdapter,
    "telegram": TelegramAdapter,
    "slack": SlackAdapter,
    "discord": DiscordAdapter,
    "webchat": WebChatAdapter,
}

__all__ = [
    "ChannelAdapter",
    "WhatsAppAdapter",
    "TelegramAdapter",
    "SlackAdapter",
    "DiscordAdapter",
    "WebChatAdapter",
    "ADAPTER_REGISTRY",
]
