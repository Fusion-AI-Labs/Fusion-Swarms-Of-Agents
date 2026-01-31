"""
OpenClaw Channel Adapter -- Slack

Supports the Slack Web API and Events API.

Config keys:
    bot_token       : str  - Slack Bot User OAuth Token (xoxb-...)
    signing_secret  : str  - Slack app signing secret (for webhook verification)
    default_channel : str  - (optional) default channel to post to
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp

from python.openclaw.channels.base import ChannelAdapter

logger = logging.getLogger("OpenClawSlack")

SLACK_API_BASE = "https://slack.com/api"


class SlackAdapter(ChannelAdapter):
    channel_type = "slack"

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
            "Authorization": f"Bearer {bot_token}",
            "Content-Type": "application/json; charset=utf-8",
        })

        # Validate with auth.test
        try:
            async with self._session.post(f"{SLACK_API_BASE}/auth.test") as resp:
                body = await resp.json()
                if not body.get("ok"):
                    self._set_error(f"Slack auth.test failed: {body.get('error')}")
                    await self._session.close()
                    self._session = None
                    return False
                self._bot_info = body
        except Exception as exc:
            self._set_error(f"Slack connect failed: {exc}")
            if self._session:
                await self._session.close()
                self._session = None
            return False

        self._set_connected(config)
        logger.info("Slack bot connected: %s (team: %s)",
                     self._bot_info.get("user"), self._bot_info.get("team"))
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
            return {"ok": False, "error": "Slack adapter not connected"}

        channel = peer or self.config.get("default_channel", "")
        if not channel:
            return {"ok": False, "error": "No channel/peer specified"}

        payload: Dict[str, Any] = {
            "channel": channel,
            "text": text,
        }

        # Convert attachments to Slack blocks
        if attachments:
            blocks = []
            for att in attachments:
                if att.get("type") == "image" and att.get("url"):
                    blocks.append({
                        "type": "image",
                        "image_url": att["url"],
                        "alt_text": att.get("alt", "image"),
                    })
            if blocks:
                # Prepend text as a section block
                blocks.insert(0, {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": text},
                })
                payload["blocks"] = blocks

        try:
            url = f"{SLACK_API_BASE}/chat.postMessage"
            async with self._session.post(url, json=payload) as resp:
                body = await resp.json()
                if body.get("ok"):
                    self._increment_message_count()
                    return {
                        "ok": True,
                        "message_id": body.get("ts"),
                        "channel": body.get("channel"),
                    }
                return {"ok": False, "error": body.get("error")}
        except Exception as exc:
            logger.exception("Slack send_message failed")
            return {"ok": False, "error": str(exc)}

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a Slack Events API payload.

        Expected shape (event_callback):
            {
                "type": "event_callback",
                "event": {
                    "type": "message",
                    "channel": "C123ABC",
                    "channel_type": "channel" | "im" | "mpim" | "group",
                    "user": "U456DEF",
                    "text": "Hello",
                    "ts": "1700000000.000100"
                }
            }
        """
        try:
            # Handle URL verification challenge
            if raw_event.get("type") == "url_verification":
                return {
                    "channel": self.channel_type,
                    "peer": "",
                    "peer_name": "",
                    "text": "",
                    "type": "dm",
                    "attachments": [],
                    "raw": raw_event,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "challenge": raw_event.get("challenge"),
                    "ignored": True,
                }

            event = raw_event.get("event", {})
            event_type = event.get("type", "")

            # Ignore non-message events and bot messages
            if event_type != "message" or event.get("bot_id"):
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

            channel_id = event.get("channel", "")
            channel_type_slack = event.get("channel_type", "channel")
            user_id = event.get("user", "")
            text = event.get("text", "")
            ts_raw = event.get("ts", "")

            # Map Slack channel types to our types
            if channel_type_slack == "im":
                msg_type = "dm"
            elif channel_type_slack in ("group", "mpim"):
                msg_type = "group"
            else:
                msg_type = "room"

            # Extract file attachments
            attachments = []
            for f in event.get("files", []):
                attachments.append({
                    "type": f.get("filetype", "file"),
                    "name": f.get("name"),
                    "url": f.get("url_private"),
                    "mime_type": f.get("mimetype"),
                })

            try:
                ts = datetime.fromtimestamp(float(ts_raw), tz=timezone.utc).isoformat()
            except (ValueError, TypeError):
                ts = datetime.now(timezone.utc).isoformat()

            self._increment_message_count()
            return {
                "channel": self.channel_type,
                "peer": channel_id,
                "peer_name": user_id,  # Would need users.info call for display name
                "text": text,
                "type": msg_type,
                "attachments": attachments,
                "raw": raw_event,
                "timestamp": ts,
            }
        except Exception as exc:
            logger.exception("Slack receive_message parse error")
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
            base["bot_user"] = self._bot_info.get("user", "")
            base["team"] = self._bot_info.get("team", "")
            base["team_id"] = self._bot_info.get("team_id", "")
        return base
