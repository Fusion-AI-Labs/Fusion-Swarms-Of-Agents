"""
Gateway V1 API - Multi-channel messaging gateway endpoints.

Provides webhook receivers for Telegram, Slack, Discord, and direct message
submission. Also exposes session management and routing configuration.

Endpoint: POST /gateway_v1
"""

import flask
from flask import request, jsonify
from python.helpers.api import ApiHandler
from python.helpers.messaging_gateway import (
    get_gateway, GatewayMessage, MessagingGateway
)
from python.helpers.audit import audit_log
import logging
import uuid

logger = logging.getLogger("FusionGatewayV1")


class GatewayV1API(ApiHandler):
    def __init__(self, app: flask.Flask, lock):
        super().__init__(app, lock)

    @staticmethod
    def get_methods():
        return ["POST", "GET"]

    @staticmethod
    def requires_csrf():
        return False  # Webhooks can't send CSRF tokens

    @staticmethod
    def requires_auth():
        return False  # Webhooks authenticate via tokens

    async def process(self, input, request):
        action = input.get("action", "")

        if request.method == "GET":
            return self._get_status()

        if action == "send":
            return await self._send_message(input, request)
        elif action == "webhook_telegram":
            return await self._telegram_webhook(input, request)
        elif action == "webhook_slack":
            return await self._slack_webhook(input, request)
        elif action == "webhook_discord":
            return await self._discord_webhook(input, request)
        elif action == "sessions":
            return self._get_sessions(input)
        elif action == "presence":
            return self._get_presence()
        elif action == "add_rule":
            return self._add_rule(input)
        elif action == "configure":
            return self._configure_adapter(input)
        else:
            return {"ok": False, "error": f"Unknown action: {action}"}, 400

    async def _send_message(self, input, request):
        """Direct message submission from any channel."""
        gateway = get_gateway()
        msg = GatewayMessage(
            channel=input.get("channel", "webchat"),
            sender_id=input.get("sender_id", request.remote_addr),
            sender_name=input.get("sender_name", "Anonymous"),
            text=input.get("text", ""),
            context_id=input.get("context_id"),
            attachments=input.get("attachments", []),
            metadata=input.get("metadata", {}),
        )

        if not msg.text:
            return {"ok": False, "error": "Message text required"}, 400

        response = await gateway.receive(msg)
        audit_log(
            action="gateway.send",
            params={"channel": msg.channel, "sender": msg.sender_id},
            result={"response_id": response.message_id if response else None},
            remote_addr=request.remote_addr,
            is_write=True,
        )

        return {
            "ok": True,
            "message_id": msg.message_id,
            "response": response.text if response else None,
            "context_id": response.metadata.get("context_id") if response else None,
        }

    async def _telegram_webhook(self, input, request):
        """Handle Telegram Bot API webhook."""
        gateway = get_gateway()
        update = input.get("update", input)

        # Parse Telegram update format
        tg_message = update.get("message", {})
        if not tg_message:
            return {"ok": True}  # Acknowledge non-message updates

        chat = tg_message.get("chat", {})
        from_user = tg_message.get("from", {})

        msg = GatewayMessage(
            channel="telegram",
            sender_id=str(chat.get("id", "")),
            sender_name=from_user.get("first_name", "Unknown"),
            text=tg_message.get("text", ""),
            metadata={"telegram_update": update},
        )

        response = await gateway.receive(msg)
        return {"ok": True, "response": response.text if response else None}

    async def _slack_webhook(self, input, request):
        """Handle Slack Events API webhook."""
        gateway = get_gateway()

        # Slack URL verification challenge
        if input.get("type") == "url_verification":
            return {"challenge": input.get("challenge")}

        event = input.get("event", {})
        if event.get("type") != "message" or event.get("bot_id"):
            return {"ok": True}  # Ignore bot messages

        msg = GatewayMessage(
            channel="slack",
            sender_id=event.get("channel", ""),
            sender_name=event.get("user", "Unknown"),
            text=event.get("text", ""),
            metadata={"slack_event": event},
        )

        response = await gateway.receive(msg)
        return {"ok": True}

    async def _discord_webhook(self, input, request):
        """Handle Discord webhook."""
        gateway = get_gateway()

        # Discord ping verification
        if input.get("type") == 1:
            return {"type": 1}

        data = input.get("data", input)
        msg = GatewayMessage(
            channel="discord",
            sender_id=str(data.get("channel_id", "")),
            sender_name=data.get("author", {}).get("username", "Unknown"),
            text=data.get("content", ""),
            metadata={"discord_data": data},
        )

        response = await gateway.receive(msg)
        return {"ok": True}

    def _get_sessions(self, input):
        """List active sessions."""
        gateway = get_gateway()
        channel = input.get("channel")
        sessions = gateway.get_sessions(channel)
        return {"ok": True, "sessions": sessions, "count": len(sessions)}

    def _get_presence(self):
        """Get presence info per channel."""
        gateway = get_gateway()
        return {"ok": True, "presence": gateway.get_presence()}

    def _get_status(self):
        """Get gateway status."""
        gateway = get_gateway()
        adapters = {}
        for name, adapter in gateway.adapters.items():
            adapters[name] = {"enabled": adapter.enabled}
        return {
            "ok": True,
            "adapters": adapters,
            "sessions": len(gateway.sessions),
            "routing_rules": len(gateway.routing_rules),
        }

    def _add_rule(self, input):
        """Add a routing rule."""
        gateway = get_gateway()
        rule = input.get("rule", {})
        if not rule:
            return {"ok": False, "error": "No rule provided"}, 400
        gateway.add_routing_rule(rule)
        return {"ok": True, "rules": len(gateway.routing_rules)}

    def _configure_adapter(self, input):
        """Configure a channel adapter."""
        gateway = get_gateway()
        channel = input.get("channel", "")
        config = input.get("config", {})

        adapter = gateway.adapters.get(channel)
        if not adapter:
            return {"ok": False, "error": f"Unknown channel: {channel}"}, 400

        adapter.config.update(config)
        return {"ok": True, "channel": channel, "configured": True}
