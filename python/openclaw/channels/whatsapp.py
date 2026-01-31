"""
OpenClaw Channel Adapter -- WhatsApp

Supports the WhatsApp Business Cloud API.  Requires a Meta developer token
and phone-number ID configured in the adapter config.

Config keys:
    access_token   : str  - Meta/WhatsApp Cloud API bearer token
    phone_number_id: str  - WhatsApp Business phone number ID
    verify_token   : str  - webhook verification token
    api_version    : str  - Graph API version (default "v18.0")
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiohttp

from python.openclaw.channels.base import ChannelAdapter

logger = logging.getLogger("OpenClawWhatsApp")

GRAPH_API_BASE = "https://graph.facebook.com"


class WhatsAppAdapter(ChannelAdapter):
    channel_type = "whatsapp"

    def __init__(self):
        super().__init__()
        self._session: Optional[aiohttp.ClientSession] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self, config: Dict[str, Any]) -> bool:
        required = ("access_token", "phone_number_id")
        missing = [k for k in required if not config.get(k)]
        if missing:
            self._set_error(f"Missing required config keys: {', '.join(missing)}")
            return False

        self._session = aiohttp.ClientSession(headers={
            "Authorization": f"Bearer {config['access_token']}",
            "Content-Type": "application/json",
        })
        self._set_connected(config)
        return True

    async def disconnect(self) -> bool:
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None
        self._set_disconnected()
        return True

    # ------------------------------------------------------------------
    # Messaging
    # ------------------------------------------------------------------

    async def send_message(self, peer: str, text: str,
                           attachments: Optional[List[Dict]] = None) -> Dict:
        if not self.connected or self._session is None:
            return {"ok": False, "error": "WhatsApp adapter not connected"}

        phone_id = self.config["phone_number_id"]
        api_ver = self.config.get("api_version", "v18.0")
        url = f"{GRAPH_API_BASE}/{api_ver}/{phone_id}/messages"

        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "to": peer,
            "type": "text",
            "text": {"body": text},
        }

        # Handle image attachments
        if attachments:
            for att in attachments:
                if att.get("type") == "image" and att.get("url"):
                    payload["type"] = "image"
                    payload["image"] = {"link": att["url"]}
                    if text:
                        payload["image"]["caption"] = text
                    payload.pop("text", None)
                    break  # WhatsApp only allows one media per message

        try:
            async with self._session.post(url, json=payload) as resp:
                body = await resp.json()
                if resp.status in (200, 201):
                    msg_id = (body.get("messages") or [{}])[0].get("id")
                    self._increment_message_count()
                    return {"ok": True, "message_id": msg_id, "raw": body}
                else:
                    err = body.get("error", {}).get("message", resp.reason)
                    return {"ok": False, "error": err, "status": resp.status}
        except Exception as exc:
            logger.exception("WhatsApp send_message failed")
            return {"ok": False, "error": str(exc)}

    async def receive_message(self, raw_event: Dict) -> Dict:
        """
        Normalise a WhatsApp Cloud API webhook payload.

        Expected shape (simplified):
            {
                "entry": [{
                    "changes": [{
                        "value": {
                            "messages": [{
                                "from": "15551234567",
                                "type": "text",
                                "text": {"body": "Hello"},
                                "timestamp": "1700000000"
                            }],
                            "contacts": [{"profile": {"name": "Alice"}, "wa_id": "..."}]
                        }
                    }]
                }]
            }
        """
        try:
            entry = (raw_event.get("entry") or [{}])[0]
            change = (entry.get("changes") or [{}])[0]
            value = change.get("value", {})
            messages = value.get("messages", [])
            contacts = value.get("contacts", [])

            if not messages:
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

            msg = messages[0]
            contact = contacts[0] if contacts else {}
            peer = msg.get("from", "")
            peer_name = contact.get("profile", {}).get("name", peer)

            # Extract text
            text = ""
            msg_type_wa = msg.get("type", "text")
            if msg_type_wa == "text":
                text = msg.get("text", {}).get("body", "")
            elif msg_type_wa in ("image", "video", "audio", "document"):
                text = msg.get(msg_type_wa, {}).get("caption", f"[{msg_type_wa}]")

            # Extract attachments
            attachments = []
            if msg_type_wa in ("image", "video", "audio", "document"):
                media = msg.get(msg_type_wa, {})
                attachments.append({
                    "type": msg_type_wa,
                    "mime_type": media.get("mime_type"),
                    "id": media.get("id"),
                })

            ts_raw = msg.get("timestamp", "")
            try:
                ts = datetime.fromtimestamp(int(ts_raw), tz=timezone.utc).isoformat()
            except (ValueError, TypeError):
                ts = datetime.now(timezone.utc).isoformat()

            self._increment_message_count()
            return {
                "channel": self.channel_type,
                "peer": peer,
                "peer_name": peer_name,
                "text": text,
                "type": "dm",
                "attachments": attachments,
                "raw": raw_event,
                "timestamp": ts,
            }
        except Exception as exc:
            logger.exception("WhatsApp receive_message parse error")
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
        base["phone_number_id"] = self.config.get("phone_number_id", "")
        base["api_version"] = self.config.get("api_version", "v18.0")
        return base
