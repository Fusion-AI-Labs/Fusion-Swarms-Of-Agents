"""
Push Notifications - Desktop and webhook-based notifications.

Sends notifications via desktop (notify-send), webhook push,
and other channels.
"""

import asyncio
import json
import logging
import os
import shutil
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionNotifications")


class PushNotificationService:
    """
    Multi-channel push notification service.

    Supports:
    - Desktop notifications (notify-send / osascript)
    - Webhook push (generic POST)
    - Ntfy.sh push
    """

    def __init__(self):
        self._webhook_urls: List[str] = []
        self._ntfy_topic: Optional[str] = None

    def configure_webhook(self, url: str):
        """Add a webhook URL for push notifications."""
        self._webhook_urls.append(url)

    def configure_ntfy(self, topic: str):
        """Configure ntfy.sh topic for push notifications."""
        self._ntfy_topic = topic

    async def notify(
        self,
        title: str,
        message: str,
        urgency: str = "normal",  # "low", "normal", "critical"
        channels: List[str] = None,  # None = all configured
    ) -> Dict[str, bool]:
        """Send a notification through configured channels."""
        channels = channels or ["desktop", "webhook", "ntfy"]
        results = {}

        if "desktop" in channels:
            results["desktop"] = await self._notify_desktop(title, message, urgency)

        if "webhook" in channels and self._webhook_urls:
            results["webhook"] = await self._notify_webhook(title, message, urgency)

        if "ntfy" in channels and self._ntfy_topic:
            results["ntfy"] = await self._notify_ntfy(title, message, urgency)

        return results

    async def send_alert(self, user_id: str, payload: dict, priority: str = "critical"):
        """
        Send a high-priority security alert.
        Matches user request signature: send_alert(user_id, payload, priority)
        """
        title = "SECURITY BREACH DETECTED"
        message = payload.get("message", "Unauthorized access attempt detected and blocked.")
        
        # Log the specific target
        logger.critical(f"ALERT TARGET: {user_id} | PRIORITY: {priority} | PAYLOAD: {json.dumps(payload)}")

        # Send via standard channels
        await self.notify(
            title=title,
            message=message,
            urgency=priority
        )

    async def _notify_desktop(self, title: str, message: str, urgency: str) -> bool:
        """Send desktop notification via notify-send or osascript."""
        import platform
        system = platform.system()

        try:
            if system == "Linux" and shutil.which("notify-send"):
                proc = await asyncio.create_subprocess_exec(
                    "notify-send",
                    "--urgency", urgency,
                    "--app-name", "Fusion Swarms",
                    title, message,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await proc.wait()
                return proc.returncode == 0
            elif system == "Darwin":
                escaped_msg = message.replace('"', '\\"')
                escaped_title = title.replace('"', '\\"')
                script = f'display notification "{escaped_msg}" with title "{escaped_title}"'
                proc = await asyncio.create_subprocess_exec(
                    "osascript", "-e", script,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await proc.wait()
                return proc.returncode == 0
        except Exception as e:
            logger.error(f"Desktop notification error: {e}")
        return False

    async def _notify_webhook(self, title: str, message: str, urgency: str) -> bool:
        """Send notification via webhook POST."""
        try:
            import aiohttp
            payload = {
                "title": title,
                "message": message,
                "urgency": urgency,
                "source": "fusion-swarms",
            }
            success = True
            async with aiohttp.ClientSession() as session:
                for url in self._webhook_urls:
                    try:
                        async with session.post(
                            url, json=payload,
                            timeout=aiohttp.ClientTimeout(total=10),
                        ) as resp:
                            if resp.status not in (200, 201, 204):
                                success = False
                    except Exception:
                        success = False
            return success
        except Exception as e:
            logger.error(f"Webhook notification error: {e}")
            return False

    async def _notify_ntfy(self, title: str, message: str, urgency: str) -> bool:
        """Send notification via ntfy.sh."""
        if not self._ntfy_topic:
            return False
        try:
            import aiohttp
            priority_map = {"low": "2", "normal": "3", "critical": "5"}
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"https://ntfy.sh/{self._ntfy_topic}",
                    data=message.encode(),
                    headers={
                        "Title": title,
                        "Priority": priority_map.get(urgency, "3"),
                        "Tags": "robot",
                    },
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    return resp.status == 200
        except Exception as e:
            logger.error(f"Ntfy notification error: {e}")
            return False


# Singleton
_notifier: Optional[PushNotificationService] = None


def get_notification_service() -> PushNotificationService:
    global _notifier
    if _notifier is None:
        _notifier = PushNotificationService()
    return _notifier
