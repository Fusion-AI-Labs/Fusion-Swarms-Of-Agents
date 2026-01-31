"""
Multi-Channel Messaging Gateway for Fusion Swarms.

Routes messages between external channels (Telegram, Slack, Discord, Email)
and the internal AgentContext system. Each channel adapter translates between
the channel-specific protocol and the unified message format.
"""

import asyncio
import json
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionGateway")


@dataclass
class GatewayMessage:
    """Unified message format for all channels."""
    channel: str  # "webchat", "telegram", "slack", "discord", "email"
    sender_id: str
    sender_name: str
    text: str
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    reply_to: Optional[str] = None
    context_id: Optional[str] = None


@dataclass
class GatewayResponse:
    """Response from the agent system back to a channel."""
    text: str
    channel: str
    recipient_id: str
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ChannelAdapter(ABC):
    """Base class for channel adapters."""

    def __init__(self, gateway: "MessagingGateway", config: Dict[str, Any] = None):
        self.gateway = gateway
        self.config = config or {}
        self.enabled = False
        self.name = self.__class__.__name__

    @abstractmethod
    async def start(self) -> bool:
        """Start listening for messages on this channel."""
        pass

    @abstractmethod
    async def stop(self):
        """Stop the channel adapter."""
        pass

    @abstractmethod
    async def send(self, response: GatewayResponse) -> bool:
        """Send a response back through this channel."""
        pass

    @property
    @abstractmethod
    def channel_name(self) -> str:
        """Return the channel identifier."""
        pass


class WebChatAdapter(ChannelAdapter):
    """WebChat adapter - uses existing SocketIO infrastructure."""

    @property
    def channel_name(self) -> str:
        return "webchat"

    async def start(self) -> bool:
        self.enabled = True
        logger.info("WebChat adapter started (uses existing SocketIO)")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send via SocketIO to the web client."""
        try:
            from python.helpers import socket_handler
            socketio = socket_handler.get_socketio()
            if socketio and response.metadata.get("context_id"):
                socketio.emit("gateway_message", {
                    "text": response.text,
                    "channel": self.channel_name,
                    "message_id": response.message_id,
                    "attachments": response.attachments,
                }, room=response.metadata.get("context_id"))
                return True
        except Exception as e:
            logger.error(f"WebChat send failed: {e}")
        return False


class TelegramAdapter(ChannelAdapter):
    """Telegram Bot API adapter."""

    @property
    def channel_name(self) -> str:
        return "telegram"

    async def start(self) -> bool:
        token = self.config.get("bot_token", "")
        if not token:
            logger.warning("Telegram adapter: no bot_token configured")
            return False
        self.enabled = True
        logger.info("Telegram adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Telegram Bot API."""
        token = self.config.get("bot_token", "")
        if not token:
            return False
        try:
            import aiohttp
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json={
                    "chat_id": response.recipient_id,
                    "text": response.text,
                    "parse_mode": "Markdown",
                }) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Telegram send failed: {e}")
            return False


class SlackAdapter(ChannelAdapter):
    """Slack Web API adapter."""

    @property
    def channel_name(self) -> str:
        return "slack"

    async def start(self) -> bool:
        token = self.config.get("bot_token", "")
        if not token:
            logger.warning("Slack adapter: no bot_token configured")
            return False
        self.enabled = True
        logger.info("Slack adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Slack Web API."""
        token = self.config.get("bot_token", "")
        if not token:
            return False
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://slack.com/api/chat.postMessage",
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "channel": response.recipient_id,
                        "text": response.text,
                    },
                ) as resp:
                    data = await resp.json()
                    return data.get("ok", False)
        except Exception as e:
            logger.error(f"Slack send failed: {e}")
            return False


class DiscordAdapter(ChannelAdapter):
    """Discord Bot adapter."""

    @property
    def channel_name(self) -> str:
        return "discord"

    async def start(self) -> bool:
        token = self.config.get("bot_token", "")
        if not token:
            logger.warning("Discord adapter: no bot_token configured")
            return False
        self.enabled = True
        logger.info("Discord adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Discord API."""
        token = self.config.get("bot_token", "")
        if not token:
            return False
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"https://discord.com/api/v10/channels/{response.recipient_id}/messages",
                    headers={"Authorization": f"Bot {token}"},
                    json={"content": response.text},
                ) as resp:
                    return resp.status in (200, 201)
        except Exception as e:
            logger.error(f"Discord send failed: {e}")
            return False


class EmailAdapter(ChannelAdapter):
    """Email channel via SMTP."""

    @property
    def channel_name(self) -> str:
        return "email"

    async def start(self) -> bool:
        smtp_host = self.config.get("smtp_host", "")
        if not smtp_host:
            logger.warning("Email adapter: no smtp_host configured")
            return False
        self.enabled = True
        logger.info("Email adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send email via SMTP."""
        try:
            import smtplib
            from email.mime.text import MIMEText
            msg = MIMEText(response.text)
            msg["Subject"] = response.metadata.get("subject", "Fusion Swarms Response")
            msg["From"] = self.config.get("from_address", "fusion@localhost")
            msg["To"] = response.recipient_id

            with smtplib.SMTP(
                self.config.get("smtp_host", "localhost"),
                self.config.get("smtp_port", 587),
            ) as server:
                if self.config.get("smtp_tls", True):
                    server.starttls()
                if self.config.get("smtp_user"):
                    server.login(self.config["smtp_user"], self.config.get("smtp_pass", ""))
                server.send_message(msg)
            return True
        except Exception as e:
            logger.error(f"Email send failed: {e}")
            return False


class WhatsAppAdapter(ChannelAdapter):
    """WhatsApp Business Cloud API adapter."""

    @property
    def channel_name(self) -> str:
        return "whatsapp"

    async def start(self) -> bool:
        token = self.config.get("access_token", "")
        phone_id = self.config.get("phone_number_id", "")
        if not token or not phone_id:
            logger.warning("WhatsApp adapter: missing access_token or phone_number_id")
            return False
        self.enabled = True
        logger.info("WhatsApp adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via WhatsApp Business Cloud API."""
        token = self.config.get("access_token", "")
        phone_id = self.config.get("phone_number_id", "")
        if not token or not phone_id:
            return False
        try:
            import aiohttp
            url = f"https://graph.facebook.com/v18.0/{phone_id}/messages"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }, json={
                    "messaging_product": "whatsapp",
                    "to": response.recipient_id,
                    "type": "text",
                    "text": {"body": response.text},
                }) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"WhatsApp send failed: {e}")
            return False


class GoogleChatAdapter(ChannelAdapter):
    """Google Chat API adapter (service account)."""

    @property
    def channel_name(self) -> str:
        return "google_chat"

    async def start(self) -> bool:
        creds_file = self.config.get("service_account_file", "")
        if not creds_file:
            logger.warning("Google Chat adapter: no service_account_file configured")
            return False
        self.enabled = True
        logger.info("Google Chat adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Google Chat API."""
        try:
            import aiohttp
            token = await self._get_access_token()
            if not token:
                return False
            space_name = response.recipient_id
            url = f"https://chat.googleapis.com/v1/{space_name}/messages"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }, json={"text": response.text}) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Google Chat send failed: {e}")
            return False

    async def _get_access_token(self) -> Optional[str]:
        """Get OAuth2 access token from service account."""
        try:
            from google.oauth2 import service_account
            from google.auth.transport.requests import Request
            creds = service_account.Credentials.from_service_account_file(
                self.config["service_account_file"],
                scopes=["https://www.googleapis.com/auth/chat.bot"],
            )
            creds.refresh(Request())
            return creds.token
        except Exception as e:
            logger.error(f"Google Chat auth failed: {e}")
            return None


class SignalAdapter(ChannelAdapter):
    """Signal adapter via signal-cli REST API."""

    @property
    def channel_name(self) -> str:
        return "signal"

    async def start(self) -> bool:
        api_url = self.config.get("api_url", "http://localhost:8080")
        sender = self.config.get("sender_number", "")
        if not sender:
            logger.warning("Signal adapter: no sender_number configured")
            return False
        self.enabled = True
        logger.info(f"Signal adapter started (API: {api_url})")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via signal-cli REST API."""
        api_url = self.config.get("api_url", "http://localhost:8080")
        sender = self.config.get("sender_number", "")
        if not sender:
            return False
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{api_url}/v2/send",
                    json={
                        "message": response.text,
                        "number": sender,
                        "recipients": [response.recipient_id],
                    },
                ) as resp:
                    return resp.status in (200, 201)
        except Exception as e:
            logger.error(f"Signal send failed: {e}")
            return False


class IMessageAdapter(ChannelAdapter):
    """iMessage adapter via AppleScript bridge (macOS only)."""

    @property
    def channel_name(self) -> str:
        return "imessage"

    async def start(self) -> bool:
        import platform
        if platform.system() != "Darwin":
            logger.warning("iMessage adapter: macOS only")
            return False
        self.enabled = True
        logger.info("iMessage adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via AppleScript."""
        try:
            import subprocess
            escaped_text = response.text.replace('"', '\\"')
            script = (
                f'tell application "Messages"\n'
                f'    set targetService to 1st account whose service type = iMessage\n'
                f'    set targetBuddy to participant "{response.recipient_id}" of targetService\n'
                f'    send "{escaped_text}" to targetBuddy\n'
                f'end tell'
            )
            proc = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True, timeout=10,
            )
            return proc.returncode == 0
        except Exception as e:
            logger.error(f"iMessage send failed: {e}")
            return False


class TeamsAdapter(ChannelAdapter):
    """Microsoft Teams adapter via Microsoft Graph API."""

    @property
    def channel_name(self) -> str:
        return "teams"

    async def start(self) -> bool:
        token = self.config.get("access_token", "")
        if not token:
            logger.warning("Teams adapter: no access_token configured")
            return False
        self.enabled = True
        logger.info("Teams adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Microsoft Graph API."""
        token = self.config.get("access_token", "")
        if not token:
            return False
        try:
            import aiohttp
            chat_id = response.recipient_id
            url = f"https://graph.microsoft.com/v1.0/chats/{chat_id}/messages"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }, json={
                    "body": {"contentType": "text", "content": response.text},
                }) as resp:
                    return resp.status in (200, 201)
        except Exception as e:
            logger.error(f"Teams send failed: {e}")
            return False


class MatrixAdapter(ChannelAdapter):
    """Matrix adapter via Client-Server API."""

    @property
    def channel_name(self) -> str:
        return "matrix"

    async def start(self) -> bool:
        homeserver = self.config.get("homeserver", "")
        token = self.config.get("access_token", "")
        if not homeserver or not token:
            logger.warning("Matrix adapter: missing homeserver or access_token")
            return False
        self.enabled = True
        logger.info(f"Matrix adapter started ({homeserver})")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send message via Matrix Client-Server API."""
        homeserver = self.config.get("homeserver", "")
        token = self.config.get("access_token", "")
        if not homeserver or not token:
            return False
        try:
            import aiohttp
            room_id = response.recipient_id
            txn_id = str(uuid.uuid4())
            url = f"{homeserver}/_matrix/client/v3/rooms/{room_id}/send/m.room.message/{txn_id}"
            async with aiohttp.ClientSession() as session:
                async with session.put(url, headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }, json={
                    "msgtype": "m.text",
                    "body": response.text,
                }) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Matrix send failed: {e}")
            return False


class TwilioSMSAdapter(ChannelAdapter):
    """SMS adapter via Twilio REST API."""

    @property
    def channel_name(self) -> str:
        return "sms"

    async def start(self) -> bool:
        account_sid = self.config.get("account_sid") or "§§secret(TWILIO_ACCOUNT_SID)"
        auth_token = self.config.get("auth_token") or "§§secret(TWILIO_AUTH_TOKEN)"
        from_number = self.config.get("from_number") or "§§secret(TWILIO_PHONE_NUMBER)"

        if not all([account_sid, auth_token, from_number]) or "§§" + "secret" in str([account_sid, auth_token, from_number]):
            logger.warning("TwilioSMSAdapter: missing credentials")
            return False

        self.enabled = True
        logger.info("Twilio SMS adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Standard send method for the Gateway."""
        return await self.send_message(response.recipient_id, response.text)

    async def send_message(self, recipient, text, **kwargs) -> bool:
        """Send SMS via Twilio REST API."""
        account_sid = self.config.get("account_sid") or "§§secret(TWILIO_ACCOUNT_SID)"
        auth_token = self.config.get("auth_token") or "§§secret(TWILIO_AUTH_TOKEN)"
        from_number = self.config.get("from_number") or "§§secret(TWILIO_PHONE_NUMBER)"

        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            message = await asyncio.to_thread(
                client.messages.create,
                body=text,
                from_=from_number,
                to=recipient
            )
            return message.sid is not None
        except Exception as e:
            logger.error(f"Twilio send failed: {e}")
            return False

    async def receive_messages(self) -> List[GatewayMessage]:
        """Poll for inbound messages (Basic implementation)."""
        account_sid = self.config.get("account_sid") or "§§secret(TWILIO_ACCOUNT_SID)"
        auth_token = self.config.get("auth_token") or "§§secret(TWILIO_AUTH_TOKEN)"

        messages = []
        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            twilio_messages = await asyncio.to_thread(client.messages.list, limit=10)
            for msg in twilio_messages:
                if msg.direction == 'inbound':
                    messages.append(GatewayMessage(
                        channel=self.channel_name,
                        sender_id=msg.from_,
                        sender_name=msg.from_,
                        text=msg.body,
                        message_id=msg.sid,
                        metadata={"status": msg.status}
                    ))
        except Exception as e:
            logger.error(f"Twilio receive failed: {e}")
        return messages

    def get_status(self) -> Dict[str, Any]:
        """Return channel health/connection status."""
        return {
            "name": self.name,
            "enabled": self.enabled,
            "channel": self.channel_name,
            "provider": "Twilio"
        }
        self.enabled = True
        logger.info("SMS (Twilio) adapter started")
        return True

    async def stop(self):
        self.enabled = False

    async def send(self, response: GatewayResponse) -> bool:
        """Send SMS via Twilio REST API."""
        account_sid = self.config.get("account_sid", "")
        auth_token = self.config.get("auth_token", "")
        from_number = self.config.get("from_number", "")
        if not all([account_sid, auth_token, from_number]):
            return False
        try:
            import aiohttp
            from aiohttp import BasicAuth
            url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
            async with aiohttp.ClientSession() as session:
                async with session.post(url,
                    auth=BasicAuth(account_sid, auth_token),
                    data={
                        "To": response.recipient_id,
                        "From": from_number,
                        "Body": response.text,
                    },
                ) as resp:
                    return resp.status == 201
        except Exception as e:
            logger.error(f"SMS send failed: {e}")
            return False


class MessagingGateway:
    """
    Central gateway that routes messages between channels and the agent system.

    Manages channel adapters, session mapping, and message routing rules.
    """

    def __init__(self):
        self.adapters: Dict[str, ChannelAdapter] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}  # sender_id -> session info
        self.routing_rules: List[Dict[str, Any]] = []
        self.message_history: List[GatewayMessage] = []
        self._max_history = 1000

    def register_adapter(self, adapter: ChannelAdapter):
        """Register a channel adapter."""
        self.adapters[adapter.channel_name] = adapter
        logger.info(f"Registered adapter: {adapter.channel_name}")

    async def start_all(self):
        """Start all registered adapters."""
        for name, adapter in self.adapters.items():
            try:
                success = await adapter.start()
                logger.info(f"Adapter {name}: {'started' if success else 'failed to start'}")
            except Exception as e:
                logger.error(f"Failed to start adapter {name}: {e}")

    async def stop_all(self):
        """Stop all adapters."""
        for adapter in self.adapters.values():
            try:
                await adapter.stop()
            except Exception:
                pass

    async def receive(self, message: GatewayMessage) -> Optional[GatewayResponse]:
        """
        Receive a message from any channel and route it to the agent system.

        Returns the agent's response wrapped as a GatewayResponse.
        """
        # Store in history
        self.message_history.append(message)
        if len(self.message_history) > self._max_history:
            self.message_history = self.message_history[-self._max_history:]

        # Session management
        session_key = f"{message.channel}:{message.sender_id}"
        if session_key not in self.sessions:
            self.sessions[session_key] = {
                "channel": message.channel,
                "sender_id": message.sender_id,
                "sender_name": message.sender_name,
                "context_id": message.context_id,
                "created": datetime.now(timezone.utc).isoformat(),
                "message_count": 0,
            }
        session = self.sessions[session_key]
        session["message_count"] += 1
        session["last_message"] = datetime.now(timezone.utc).isoformat()

        # Apply routing rules
        target_context = self._apply_routing(message, session)

        # Route to agent system
        try:
            response_text = await self._route_to_agent(message, target_context)
        except Exception as e:
            logger.error(f"Agent routing failed: {e}")
            response_text = f"Error processing message: {e}"

        response = GatewayResponse(
            text=response_text,
            channel=message.channel,
            recipient_id=message.sender_id,
            metadata={"context_id": target_context},
        )

        # Send response back through the channel
        adapter = self.adapters.get(message.channel)
        if adapter and adapter.enabled:
            await adapter.send(response)

        return response

    def _apply_routing(self, message: GatewayMessage, session: Dict) -> Optional[str]:
        """Apply routing rules to determine target context."""
        # Check if session already has a context
        if session.get("context_id"):
            return session["context_id"]

        # Check routing rules
        for rule in self.routing_rules:
            if self._matches_rule(message, rule):
                return rule.get("context_id")

        # Default: let agent system create a new context
        return message.context_id

    def _matches_rule(self, message: GatewayMessage, rule: Dict) -> bool:
        """Check if a message matches a routing rule."""
        if rule.get("channel") and rule["channel"] != message.channel:
            return False
        if rule.get("sender_pattern"):
            import re
            if not re.match(rule["sender_pattern"], message.sender_id):
                return False
        if rule.get("text_pattern"):
            import re
            if not re.search(rule["text_pattern"], message.text):
                return False
        return True

    async def _route_to_agent(self, message: GatewayMessage, context_id: Optional[str]) -> str:
        """Route a message to the agent system via internal API."""
        try:
            from agent import AgentContext
            from initialize import initialize_agent

            if context_id:
                context = AgentContext.get(context_id)
                if not context:
                    context = AgentContext.create(context_id)
            else:
                context = AgentContext.create()

            # Update session with assigned context
            session_key = f"{message.channel}:{message.sender_id}"
            if session_key in self.sessions:
                self.sessions[session_key]["context_id"] = context.id

            # Send message to agent
            from agent import UserMessage
            task = context.communicate(UserMessage(message.text, []))
            if task:
                result = await task.result()
                return str(result) if result else "Message received."
            return "Message queued."
        except Exception as e:
            logger.error(f"Agent routing error: {e}")
            return f"Internal error: {e}"

    def add_routing_rule(self, rule: Dict[str, Any]):
        """Add a message routing rule."""
        self.routing_rules.append(rule)

    def get_session(self, channel: str, sender_id: str) -> Optional[Dict]:
        """Get session info for a sender."""
        return self.sessions.get(f"{channel}:{sender_id}")

    def get_sessions(self, channel: Optional[str] = None) -> List[Dict]:
        """List all sessions, optionally filtered by channel."""
        sessions = list(self.sessions.values())
        if channel:
            sessions = [s for s in sessions if s["channel"] == channel]
        return sessions

    def get_presence(self) -> Dict[str, List[str]]:
        """Get presence information per channel."""
        presence = {}
        for session in self.sessions.values():
            ch = session["channel"]
            if ch not in presence:
                presence[ch] = []
            presence[ch].append(session["sender_name"])
        return presence


# Singleton gateway instance
_gateway: Optional[MessagingGateway] = None


def get_gateway() -> MessagingGateway:
    """Get or create the singleton gateway."""
    global _gateway
    if _gateway is None:
        _gateway = MessagingGateway()
        # Register default adapters
        _gateway.register_adapter(WebChatAdapter(_gateway))
        _gateway.register_adapter(TelegramAdapter(_gateway))
        _gateway.register_adapter(SlackAdapter(_gateway))
        _gateway.register_adapter(DiscordAdapter(_gateway))
        _gateway.register_adapter(EmailAdapter(_gateway))
        _gateway.register_adapter(WhatsAppAdapter(_gateway))
        _gateway.register_adapter(GoogleChatAdapter(_gateway))
        _gateway.register_adapter(SignalAdapter(_gateway))
        _gateway.register_adapter(IMessageAdapter(_gateway))
        _gateway.register_adapter(TeamsAdapter(_gateway))
        _gateway.register_adapter(MatrixAdapter(_gateway))
        _gateway.register_adapter(TwilioSMSAdapter(_gateway))
    return _gateway
