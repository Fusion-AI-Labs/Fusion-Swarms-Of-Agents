"""
Agent Bus - Pub/sub message bus for inter-agent communication.

Allows agents to publish messages to topics and subscribe to
receive messages from other agents asynchronously.

Optimized with:
- collections.deque for O(1) history eviction
- asyncio.gather for parallel handler dispatch
- Pre-compiled wildcard patterns
- Handler circuit breakers to isolate failing subscribers
"""

import asyncio
import logging
import re
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Deque, List, Optional, Awaitable

from python.helpers.circuit_breaker import get_circuit_breaker, CircuitBreaker

logger = logging.getLogger("FusionAgentBus")


@dataclass
class BusMessage:
    """A message on the agent bus."""
    topic: str
    payload: Any
    sender: str = ""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Subscription:
    """A topic subscription."""
    topic: str
    handler: Callable[[BusMessage], Awaitable[None]]
    subscriber_id: str = ""
    filter_fn: Optional[Callable[[BusMessage], bool]] = None
    # Pre-compiled wildcard pattern (None = exact match)
    _pattern: Optional[re.Pattern] = field(default=None, repr=False)

    def matches_topic(self, topic: str) -> bool:
        """Check if this subscription matches the given topic."""
        if self._pattern:
            return bool(self._pattern.match(topic))
        return self.topic == topic


class AgentBus:
    """
    Pub/sub message bus for inter-agent communication.

    Features:
    - Topic-based publish/subscribe with parallel dispatch
    - Wildcard topic matching (e.g., "agent.*") with pre-compiled patterns
    - O(1) history eviction via deque
    - Circuit breakers on handlers to isolate failures
    - Request/reply pattern support with stale future cleanup
    """

    def __init__(self, max_history: int = 500):
        self._exact_subs: Dict[str, List[Subscription]] = {}
        self._wildcard_subs: List[Subscription] = []
        self._history: Dict[str, Deque[BusMessage]] = {}
        self._max_history = max_history
        self._pending_replies: Dict[str, asyncio.Future] = {}
        self._handler_breakers: Dict[str, CircuitBreaker] = {}

    @staticmethod
    def _compile_wildcard(pattern: str) -> Optional[re.Pattern]:
        """Compile a topic wildcard pattern to regex. Returns None for exact topics."""
        if "*" not in pattern and "#" not in pattern:
            return None
        # Convert MQTT-style wildcards to regex
        regex = "^"
        for part in pattern.split("."):
            if part == "*":
                regex += r"[^.]+"
            elif part == "#":
                regex += r".*"
            else:
                regex += re.escape(part)
            regex += r"\."
        regex = regex.rstrip(r"\.") + "$"
        return re.compile(regex)

    def _get_handler_breaker(self, subscriber_id: str) -> CircuitBreaker:
        """Get circuit breaker for a handler."""
        if subscriber_id not in self._handler_breakers:
            self._handler_breakers[subscriber_id] = get_circuit_breaker(
                f"bus_handler:{subscriber_id}",
                failure_threshold=5,
                recovery_timeout_s=30.0,
            )
        return self._handler_breakers[subscriber_id]

    def subscribe(
        self,
        topic: str,
        handler: Callable[[BusMessage], Awaitable[None]],
        subscriber_id: str = "",
        filter_fn: Optional[Callable[[BusMessage], bool]] = None,
    ) -> str:
        """Subscribe to a topic. Returns subscription ID."""
        sid = subscriber_id or str(uuid.uuid4())[:8]
        compiled = self._compile_wildcard(topic)
        sub = Subscription(
            topic=topic,
            handler=handler,
            subscriber_id=sid,
            filter_fn=filter_fn,
            _pattern=compiled,
        )

        if compiled:
            self._wildcard_subs.append(sub)
        else:
            self._exact_subs.setdefault(topic, []).append(sub)

        logger.debug(f"Subscription added: {sid} -> {topic}")
        return sid

    def unsubscribe(self, topic: str, subscriber_id: str) -> bool:
        """Remove a subscription."""
        removed = False

        # Check exact subs
        if topic in self._exact_subs:
            before = len(self._exact_subs[topic])
            self._exact_subs[topic] = [
                s for s in self._exact_subs[topic] if s.subscriber_id != subscriber_id
            ]
            removed = len(self._exact_subs[topic]) < before

        # Check wildcard subs
        before = len(self._wildcard_subs)
        self._wildcard_subs = [
            s for s in self._wildcard_subs
            if not (s.topic == topic and s.subscriber_id == subscriber_id)
        ]
        removed = removed or len(self._wildcard_subs) < before

        # Cleanup breaker
        self._handler_breakers.pop(subscriber_id, None)
        return removed

    async def publish(self, topic: str, payload: Any, sender: str = "", metadata: Dict = None) -> BusMessage:
        """Publish a message to a topic."""
        msg = BusMessage(
            topic=topic,
            payload=payload,
            sender=sender,
            metadata=metadata or {},
        )

        # Store in history (O(1) eviction via deque)
        if topic not in self._history:
            self._history[topic] = deque(maxlen=self._max_history)
        self._history[topic].append(msg)

        # Dispatch to subscribers in parallel
        await self._dispatch(msg)

        # Check for pending reply futures
        reply_key = msg.metadata.get("reply_to")
        if reply_key and reply_key in self._pending_replies:
            future = self._pending_replies[reply_key]
            if not future.done():
                future.set_result(msg)

        return msg

    async def request(
        self, topic: str, payload: Any, sender: str = "", timeout: float = 30.0
    ) -> Optional[BusMessage]:
        """
        Publish a message and wait for a reply (request/reply pattern).

        The replier should include metadata.reply_to = original message_id.
        """
        msg = BusMessage(topic=topic, payload=payload, sender=sender)
        reply_topic = f"{topic}.reply.{msg.message_id}"

        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._pending_replies[msg.message_id] = future

        msg.metadata["reply_topic"] = reply_topic
        if topic not in self._history:
            self._history[topic] = deque(maxlen=self._max_history)
        self._history[topic].append(msg)
        await self._dispatch(msg)

        try:
            reply = await asyncio.wait_for(future, timeout=timeout)
            return reply
        except asyncio.TimeoutError:
            logger.warning(f"Request timeout on topic '{topic}'")
            return None
        finally:
            self._pending_replies.pop(msg.message_id, None)

    async def _dispatch(self, msg: BusMessage):
        """Dispatch a message to matching subscribers in parallel."""
        matching_subs: List[Subscription] = []

        # Exact match (O(1) lookup)
        matching_subs.extend(self._exact_subs.get(msg.topic, []))

        # Wildcard match (only iterate wildcard subs, not all subs)
        for sub in self._wildcard_subs:
            if sub.matches_topic(msg.topic):
                matching_subs.append(sub)

        if not matching_subs:
            return

        # Build parallel tasks, respecting filters and circuit breakers
        tasks = []
        for sub in matching_subs:
            if sub.filter_fn:
                try:
                    if not sub.filter_fn(msg):
                        continue
                except Exception:
                    continue

            breaker = self._get_handler_breaker(sub.subscriber_id)
            if not breaker.can_execute():
                logger.debug(f"Handler '{sub.subscriber_id}' circuit open, skipping")
                continue

            tasks.append(self._safe_dispatch(sub, msg, breaker))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _safe_dispatch(self, sub: Subscription, msg: BusMessage, breaker: CircuitBreaker):
        """Dispatch to a single handler with circuit breaker protection."""
        try:
            await sub.handler(msg)
            breaker.record_success()
        except Exception as e:
            breaker.record_failure()
            logger.error(f"Bus handler error ({sub.subscriber_id}): {e}")

    async def cleanup_stale_futures(self, max_age_s: float = 60.0):
        """Clean up stale reply futures that have been waiting too long."""
        stale = [
            k for k, f in self._pending_replies.items()
            if f.done()
        ]
        for k in stale:
            self._pending_replies.pop(k, None)

    def get_history(self, topic: str, limit: int = 50) -> List[Dict]:
        """Get message history for a topic."""
        msgs = list(self._history.get(topic, deque()))[-limit:]
        return [
            {
                "id": m.message_id,
                "topic": m.topic,
                "sender": m.sender,
                "payload": m.payload,
                "timestamp": m.timestamp,
            }
            for m in msgs
        ]

    def list_topics(self) -> List[str]:
        """List all topics with subscribers."""
        topics = set(self._exact_subs.keys())
        for sub in self._wildcard_subs:
            topics.add(sub.topic)
        return sorted(topics)

    def list_subscriptions(self, topic: Optional[str] = None) -> List[Dict]:
        """List subscriptions with health info."""
        result = []
        all_subs = []
        for t, subs in self._exact_subs.items():
            if topic and t != topic:
                continue
            all_subs.extend(subs)
        if not topic:
            all_subs.extend(self._wildcard_subs)

        for s in all_subs:
            breaker = self._get_handler_breaker(s.subscriber_id)
            result.append({
                "topic": s.topic,
                "subscriber_id": s.subscriber_id,
                "health": breaker.state.value,
            })
        return result

    def get_stats(self) -> Dict[str, Any]:
        """Get bus statistics."""
        total_msgs = sum(len(h) for h in self._history.values())
        return {
            "topics": len(self._exact_subs) + len(set(s.topic for s in self._wildcard_subs)),
            "exact_subscriptions": sum(len(s) for s in self._exact_subs.values()),
            "wildcard_subscriptions": len(self._wildcard_subs),
            "total_history_messages": total_msgs,
            "pending_replies": len(self._pending_replies),
        }


# Singleton
_bus: Optional[AgentBus] = None


def get_agent_bus() -> AgentBus:
    global _bus
    if _bus is None:
        _bus = AgentBus()
    return _bus
