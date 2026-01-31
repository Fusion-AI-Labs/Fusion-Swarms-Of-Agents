"""
OpenClaw Channel Adapter -- Telegram

Supports the Telegram Bot API.  Requires a bot token from @BotFather.

Config keys:
    bot_token  : str  - Telegram Bot API token
    webhook_url: str  - (optional) URL for Telegram to POST updates to
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp

from python.openclaw.channels.base import ChannelAdapter

logger = logging.getLogger("OpenClawTelegram")

TELEGRAM_API_BASE = "https://api.telegram.org"


class TelegramAdapter(ChannelAdapter):
    channel_type = "telegram"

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

        self._session = aiohttp.ClientSession()

        # Validate the token with getMe
        try:
            url = f"{TELEGRAM_API_BASE}/bot{bot_token}/getMe"
            async with self._session.get(url) as resp:
                body = await resp.json()
                if not body.get("ok"):
                    self._set_error(f"Telegram getMe failed: {body.get('description')}")
                    await self._session.close()
                    self._session = None
                    return False
                self._bot_info = body.get("result", {})
        except Exception as exc:
            self._set_error(f"Telegram connect failed: {exc}")
            if self._session:
                await self._session.close()
                self._session = None
            return False

        # Optionally set webhook
        webhook_url = config.get("webhook_url")
        if webhook_url:
            try:
                set_url = f"{TELEGRAM_API_BASE}/bot{bot_token}/setWebhook"
                async with self._session.post(set_url, json={"url": webhook_url}) as resp:
                    wh_body = await resp.json()
                    if not wh_body.get("ok"):
                        logger.warning("Telegram setWebhook failed: %s",
                                       wh_body.get("description"))
            except Exception as exc:
                logger.warning("Telegram setWebhook error: %s", exc)

        self._set_connected(config)
        logger.info("Telegram bot connected: @%s", self._bot_info.get("username"))
        return True

    async def disconnect(self) -> bool:
        if self._session and not self._session.closed:
            # Remove webhook on disconnect
            bot_token = self.config.get("bot_token", "")
            if bot_token:
                try:
                    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/deleteWebhook"
                    async with self._session.post(url) as _:
                        pass
                except Exception:
                    pass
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
            return {"ok": False, "error": "Telegram adapter not connected"}

        bot_token = self.config["bot_token"]

        # Send photo if image attachment present
        if attachments:
            for att in attachments:
                if att.get("type") == "image" and att.get("url"):
                    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendPhoto"
                    payload = {
                        "chat_id": peer,
                        "photo": att["url"],
                        "caption": text or "",
                    }
                    try:
                        async with self._session.post(url, json=payload) as resp:
                            body = await resp.json()
                            if body.get("ok"):
                                msg_id = body["result"]["message_id"]
                                self._increment_message_count()
                                return {"ok": True, "message_id": str(msg_id)}
                            return {"ok": False, "error": body.get("description")}
                    except Exception as exc:
                        return {"ok": False, "error": str(exc)}

        # Default: send text
        url = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": peer,
            "text": text,
            "parse_mode": "Markdown",
        }
        try:
            async with self._session.post(url, json=payload) as resp:
                body = await resp.json()
                if body.get("ok"):
                    msg_id = body["result"]["message_id"]
                    self._increment_message_count()
                    return {"ok": True, "message_id": str(msg_id)}
                return {"ok": False, "error": body.get("description")}
        except Exception as exc:
            logger.exception("Telegram send_message failed")
            return {"ok": False, "error": str(exc)}

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a Telegram Bot API update.

        Expected shape:
            {
                "update_id": 123,
                "message": {
                    "message_id": 456,
                    "from": {"id": 789, "first_name": "Alice", "username": "alice"},
                    "chat": {"id": -100123, "type": "group", "title": "My Group"},
                    "text": "Hello",
                    "date": 1700000000
                }
            }
        """
        try:
            message = raw_event.get("message") or raw_event.get("edited_message", {})
            if not message:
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

            chat = message.get("chat", {})
            from_user = message.get("from", {})
            chat_id = str(chat.get("id", ""))
            chat_type = chat.get("type", "private")

            # Map Telegram chat types to our types
            if chat_type in ("group", "supergroup"):
                msg_type = "group"
            elif chat_type == "channel":
                msg_type = "room"
            else:
                msg_type = "dm"

            peer_name = from_user.get("first_name", "")
            username = from_user.get("username", "")
            if username:
                peer_name = f"{peer_name} (@{username})" if peer_name else f"@{username}"

            text = message.get("text", "")
            caption = message.get("caption", "")

            # Attachments
            attachments = []
            if message.get("photo"):
                largest = message["photo"][-1]  # highest resolution
                attachments.append({
                    "type": "image",
                    "file_id": largest.get("file_id"),
                })
                if not text:
                    text = caption or "[photo]"

            if message.get("document"):
                doc = message["document"]
                attachments.append({
                    "type": "document",
                    "file_id": doc.get("file_id"),
                    "file_name": doc.get("file_name"),
                    "mime_type": doc.get("mime_type"),
                })
                if not text:
                    text = caption or f"[document: {doc.get('file_name', '?')}]"

            if message.get("voice"):
                attachments.append({
                    "type": "voice",
                    "file_id": message["voice"].get("file_id"),
                    "duration": message["voice"].get("duration"),
                })
                if not text:
                    text = "[voice message]"

            ts_raw = message.get("date", 0)
            try:
                ts = datetime.fromtimestamp(int(ts_raw), tz=timezone.utc).isoformat()
            except (ValueError, TypeError):
                ts = datetime.now(timezone.utc).isoformat()

            self._increment_message_count()
            return {
                "channel": self.channel_type,
                "peer": chat_id,
                "peer_name": peer_name,
                "text": text,
                "type": msg_type,
                "attachments": attachments,
                "raw": raw_event,
                "timestamp": ts,
            }
        except Exception as exc:
            logger.exception("Telegram receive_message parse error")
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
        return base
