"""
OpenClaw Channel Adapter -- Discord

Supports the Discord Bot API via HTTP interactions and webhooks.

Config keys:
    bot_token   : str  - Discord bot token
    application_id : str  - Discord application ID
    public_key  : str  - (optional) for verifying interaction signatures
    guild_id    : str  - (optional) restrict to a specific guild
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp

from python.openclaw.channels.base import ChannelAdapter

logger = logging.getLogger("OpenClawDiscord")

DISCORD_API_BASE = "https://discord.com/api/v10"


class DiscordAdapter(ChannelAdapter):
    channel_type = "discord"

    def __init__(self):
        super().__init__()
        self._session: Optional[aiohttp.ClientSession] = None
        self._bot_info: Optional[Dict] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self, config: Dict[str, Any]) -> bool:
        bot_token = config.get("bot_token", "")
        if not bot_token:
            self._set_error("Missing required config key: bot_token")
            return False

        self._session = aiohttp.ClientSession(headers={
            "Authorization": f"Bot {bot_token}",
            "Content-Type": "application/json",
        })

        # Validate with /users/@me
        try:
            async with self._session.get(f"{DISCORD_API_BASE}/users/@me") as resp:
                if resp.status != 200:
                    body = await resp.json()
                    self._set_error(f"Discord auth failed: {body.get('message', resp.status)}")
                    await self._session.close()
                    self._session = None
                    return False
                self._bot_info = await resp.json()
        except Exception as exc:
            self._set_error(f"Discord connect failed: {exc}")
            if self._session:
                await self._session.close()
                self._session = None
            return False

        self._set_connected(config)
        logger.info("Discord bot connected: %s#%s",
                     self._bot_info.get("username"),
                     self._bot_info.get("discriminator"))
        return True

    async def disconnect(self) -> bool:
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None
        self._bot_info = None
        self._set_disconnected()
        return True

    # ------------------------------------------------------------------
    # Messaging
    # ------------------------------------------------------------------

    async def send_message(self, peer: str, text: str,
                           attachments: Optional[List[Dict]] = None) -> Dict:
        if not self.connected or self._session is None:
            return {"ok": False, "error": "Discord adapter not connected"}

        url = f"{DISCORD_API_BASE}/channels/{peer}/messages"

        payload: Dict[str, Any] = {"content": text}

        # Embed images as Discord embeds
        if attachments:
            embeds = []
            for att in attachments:
                if att.get("type") == "image" and att.get("url"):
                    embeds.append({
                        "image": {"url": att["url"]},
                    })
            if embeds:
                payload["embeds"] = embeds

        try:
            async with self._session.post(url, json=payload) as resp:
                body = await resp.json()
                if resp.status in (200, 201):
                    self._increment_message_count()
                    return {"ok": True, "message_id": body.get("id")}
                return {
                    "ok": False,
                    "error": body.get("message", str(resp.status)),
                    "status": resp.status,
                }
        except Exception as exc:
            logger.exception("Discord send_message failed")
            return {"ok": False, "error": str(exc)}

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a Discord gateway event or interaction.

        Handles MESSAGE_CREATE events:
            {
                "t": "MESSAGE_CREATE",
                "d": {
                    "id": "123",
                    "channel_id": "456",
                    "guild_id": "789",
                    "author": {"id": "111", "username": "alice", "discriminator": "0001"},
                    "content": "Hello",
                    "timestamp": "2024-01-01T00:00:00.000Z",
                    "attachments": [...]
                }
            }

        Also handles interaction payloads (type=1 is ping):
            {"type": 1}
        """
        try:
            # Discord ping verification
            if raw_event.get("type") == 1 and "d" not in raw_event:
                return {
                    "channel": self.channel_type,
                    "peer": "",
                    "peer_name": "",
                    "text": "",
                    "type": "dm",
                    "attachments": [],
                    "raw": raw_event,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "pong": True,
                    "ignored": True,
                }

            data = raw_event.get("d", raw_event)
            author = data.get("author", {})

            # Skip bot messages
            if author.get("bot"):
                return {
                    "channel": self.channel_type,
                    "peer": "",
                    "peer_name": "",
                    "text": "",
                    "type": "dm",
                    "attachments": [],
                    "raw": raw_event,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "ignored": True,
                }

            channel_id = str(data.get("channel_id", ""))
            guild_id = data.get("guild_id")
            content = data.get("content", "")

            username = author.get("username", "")
            discriminator = author.get("discriminator", "")
            peer_name = f"{username}#{discriminator}" if discriminator and discriminator != "0" else username

            # DM if no guild_id
            msg_type = "dm" if not guild_id else "room"

            # Attachments
            attachments = []
            for att in data.get("attachments", []):
                att_type = "image" if att.get("content_type", "").startswith("image/") else "file"
                attachments.append({
                    "type": att_type,
                    "url": att.get("url"),
                    "filename": att.get("filename"),
                    "size": att.get("size"),
                    "content_type": att.get("content_type"),
                })

            ts = data.get("timestamp", datetime.now(timezone.utc).isoformat())

            self._increment_message_count()
            return {
                "channel": self.channel_type,
                "peer": channel_id,
                "peer_name": peer_name,
                "text": content,
                "type": msg_type,
                "attachments": attachments,
                "raw": raw_event,
                "timestamp": ts,
            }
        except Exception as exc:
            logger.exception("Discord receive_message parse error")
            return {
                "channel": self.channel_type,
                "peer": "",
                "peer_name": "",
                "text": "",
                "type": "dm",
                "attachments": [],
                "raw": raw_event,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": str(exc),
            }

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def get_status(self) -> Dict:
        base = super().get_status()
        if self._bot_info:
            base["bot_username"] = self._bot_info.get("username", "")
            base["bot_id"] = self._bot_info.get("id")
            base["application_id"] = self.config.get("application_id", "")
        base["guild_id"] = self.config.get("guild_id", "")
        return base
