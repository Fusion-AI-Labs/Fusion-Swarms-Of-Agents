"""
OpenClaw Gateway -- Core WebSocket Control Plane

Manages multi-channel messaging, node connections, agent routing, and session
isolation.  Acts as the central control-plane broker that the dashboard and
channel adapters both connect to.

Key responsibilities:
  - Channel lifecycle (connect / disconnect / status)
  - Node pairing via short codes
  - Session creation and routing
  - Agent registration and capability tracking
  - Message routing based on configurable rules
  - DM policy enforcement (pairing code, allowlist, open)
  - Aggregate status reporting
"""

import asyncio
import json
import logging
import secrets
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field, asdict

logger = logging.getLogger("OpenClawGateway")


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class Channel:
    name: str
    type: str  # whatsapp, telegram, slack, etc.
    status: str = "disconnected"
    config: Dict = field(default_factory=dict)
    connected_at: Optional[str] = None
    error: Optional[str] = None
    message_count: int = 0


@dataclass
class Node:
    id: str
    name: str
    role: str = "node"  # node, companion
    capabilities: List[str] = field(default_factory=list)
    status: str = "offline"
    paired_at: Optional[str] = None
    last_seen: Optional[str] = None


@dataclass
class Session:
    id: str
    agent_id: str
    channel: str
    peer: str
    messages: List[Dict] = field(default_factory=list)
    created_at: str = ""
    last_activity: str = ""
    metadata: Dict = field(default_factory=dict)


@dataclass
class RoutingRule:
    channel: str
    type: str  # dm, group, room
    agent_id: str
    priority: int = 0
    filter_pattern: Optional[str] = None
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = secrets.token_hex(8)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _generate_pairing_code() -> str:
    """Generate a short, human-readable pairing code (6 uppercase alphanums)."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no ambiguous chars
    return "".join(secrets.choice(alphabet) for _ in range(6))


# ---------------------------------------------------------------------------
# Default channel list
# ---------------------------------------------------------------------------

DEFAULT_CHANNEL_TYPES = [
    "whatsapp", "telegram", "slack", "discord", "google_chat",
    "signal", "imessage", "bluebubbles", "teams", "matrix",
    "zalo", "webchat",
]


# ---------------------------------------------------------------------------
# Gateway
# ---------------------------------------------------------------------------

class OpenClawGateway:
    """
    Central control-plane broker for the OpenClaw messaging system.

    All state is held in-memory.  Persistence (if needed) should be handled
    by a higher-level layer writing snapshots to disk or a database.
    """

    def __init__(self):
        self.channels: Dict[str, Channel] = {}
        self.nodes: Dict[str, Node] = {}
        self.sessions: Dict[str, Session] = {}
        self.agents: Dict[str, Dict[str, Any]] = {}
        self.routing_rules: List[RoutingRule] = []
        self.pairing_codes: Dict[str, str] = {}  # code -> node_id
        self.dm_policy: str = "pairing"  # pairing | allowlist | open
        self.dm_allowlist: Set[str] = set()  # peer IDs allowed under allowlist policy
        self._ws_clients: List[Any] = []  # connected WebSocket clients
        self._event_log: List[Dict] = []
        self._init_default_channels()
        logger.info("OpenClaw Gateway initialised (%d default channels)", len(self.channels))

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def _init_default_channels(self):
        """Pre-populate channels with default types (all disconnected)."""
        for ch_type in DEFAULT_CHANNEL_TYPES:
            self.channels[ch_type] = Channel(name=ch_type, type=ch_type)

    # ------------------------------------------------------------------
    # Channel management
    # ------------------------------------------------------------------

    def connect_channel(self, channel_name: str, config: Optional[Dict] = None) -> Dict:
        """
        Mark a channel as connected and apply optional config.

        Returns a status dict.
        """
        channel_name = channel_name.lower()
        channel = self.channels.get(channel_name)
        if channel is None:
            # Dynamic channel -- create on-the-fly
            channel = Channel(name=channel_name, type=channel_name)
            self.channels[channel_name] = channel

        if config:
            channel.config.update(config)

        channel.status = "connected"
        channel.connected_at = _now_iso()
        channel.error = None

        self._emit_event("channel.connected", {"channel": channel_name})
        logger.info("Channel connected: %s", channel_name)
        return asdict(channel)

    def disconnect_channel(self, channel_name: str) -> Dict:
        """Mark a channel as disconnected."""
        channel_name = channel_name.lower()
        channel = self.channels.get(channel_name)
        if channel is None:
            return {"ok": False, "error": f"Unknown channel: {channel_name}"}

        channel.status = "disconnected"
        channel.connected_at = None

        self._emit_event("channel.disconnected", {"channel": channel_name})
        logger.info("Channel disconnected: %s", channel_name)
        return asdict(channel)

    def get_channel_status(self, channel_name: str) -> Optional[Dict]:
        """Return status dict for a single channel, or None."""
        channel = self.channels.get(channel_name.lower())
        return asdict(channel) if channel else None

    def list_channels(self) -> List[Dict]:
        """Return status dicts for all channels."""
        return [asdict(ch) for ch in self.channels.values()]

    # ------------------------------------------------------------------
    # Node management and pairing
    # ------------------------------------------------------------------

    def register_node(self, node_id: str, name: str, role: str = "node",
                      capabilities: Optional[List[str]] = None) -> Dict:
        """Register a new node (offline until paired)."""
        node = Node(
            id=node_id,
            name=name,
            role=role,
            capabilities=capabilities or [],
            status="registered",
        )
        self.nodes[node_id] = node
        self._emit_event("node.registered", {"node_id": node_id, "name": name})
        logger.info("Node registered: %s (%s)", node_id, name)
        return asdict(node)

    def generate_pairing_code(self, node_id: str) -> Dict:
        """
        Generate a short pairing code for a node.

        The code is valid until consumed by `pair_node()`.
        """
        if node_id not in self.nodes:
            return {"ok": False, "error": f"Unknown node: {node_id}"}

        code = _generate_pairing_code()
        self.pairing_codes[code] = node_id
        logger.info("Pairing code generated for node %s: %s", node_id, code)
        return {"ok": True, "code": code, "node_id": node_id}

    def pair_node(self, code: str) -> Dict:
        """
        Pair a node using its pairing code.

        Marks the node as online and removes the consumed code.
        """
        code = code.upper().strip()
        node_id = self.pairing_codes.pop(code, None)
        if node_id is None:
            return {"ok": False, "error": "Invalid or expired pairing code"}

        node = self.nodes.get(node_id)
        if node is None:
            return {"ok": False, "error": f"Node {node_id} no longer exists"}

        node.status = "online"
        node.paired_at = _now_iso()
        node.last_seen = _now_iso()

        self._emit_event("node.paired", {"node_id": node_id, "code": code})
        logger.info("Node paired: %s (code=%s)", node_id, code)
        return {"ok": True, "node": asdict(node)}

    def update_node_status(self, node_id: str, status: str) -> Dict:
        """Update a node's online/offline status."""
        node = self.nodes.get(node_id)
        if node is None:
            return {"ok": False, "error": f"Unknown node: {node_id}"}
        node.status = status
        node.last_seen = _now_iso()
        return {"ok": True, "node": asdict(node)}

    def remove_node(self, node_id: str) -> Dict:
        """Remove a node from the gateway."""
        node = self.nodes.pop(node_id, None)
        if node is None:
            return {"ok": False, "error": f"Unknown node: {node_id}"}

        # Clean up any pairing codes for this node
        self.pairing_codes = {
            c: nid for c, nid in self.pairing_codes.items() if nid != node_id
        }

        self._emit_event("node.removed", {"node_id": node_id})
        logger.info("Node removed: %s", node_id)
        return {"ok": True, "removed": node_id}

    def list_nodes(self) -> List[Dict]:
        """Return all registered nodes."""
        return [asdict(n) for n in self.nodes.values()]

    # ------------------------------------------------------------------
    # Agent registration
    # ------------------------------------------------------------------

    def register_agent(self, agent_id: str, name: str,
                       channels: Optional[List[str]] = None,
                       identity: str = "",
                       capabilities: Optional[List[str]] = None) -> Dict:
        """Register an agent with the gateway."""
        agent = {
            "id": agent_id,
            "name": name,
            "channels": [c.lower() for c in (channels or [])],
            "identity": identity,
            "capabilities": capabilities or [],
            "status": "active",
            "registered_at": _now_iso(),
            "message_count": 0,
        }
        self.agents[agent_id] = agent
        self._emit_event("agent.registered", {"agent_id": agent_id, "name": name})
        logger.info("Agent registered: %s (%s)", agent_id, name)
        return agent

    def unregister_agent(self, agent_id: str) -> Dict:
        """Remove an agent from the gateway."""
        agent = self.agents.pop(agent_id, None)
        if agent is None:
            return {"ok": False, "error": f"Unknown agent: {agent_id}"}

        # Remove routing rules that reference this agent
        self.routing_rules = [
            r for r in self.routing_rules if r.agent_id != agent_id
        ]

        self._emit_event("agent.unregistered", {"agent_id": agent_id})
        logger.info("Agent unregistered: %s", agent_id)
        return {"ok": True, "removed": agent_id}

    def list_agents(self) -> List[Dict]:
        """Return all registered agents."""
        return list(self.agents.values())

    def get_agent(self, agent_id: str) -> Optional[Dict]:
        """Return a single agent or None."""
        return self.agents.get(agent_id)

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    def create_session(self, agent_id: str, channel: str, peer: str,
                       metadata: Optional[Dict] = None) -> Dict:
        """Create a new isolated conversation session."""
        if agent_id not in self.agents:
            return {"ok": False, "error": f"Unknown agent: {agent_id}"}

        session_id = secrets.token_hex(16)
        now = _now_iso()
        session = Session(
            id=session_id,
            agent_id=agent_id,
            channel=channel.lower(),
            peer=peer,
            created_at=now,
            last_activity=now,
            metadata=metadata or {},
        )
        self.sessions[session_id] = session

        self._emit_event("session.created", {
            "session_id": session_id,
            "agent_id": agent_id,
            "channel": channel,
            "peer": peer,
        })
        logger.info("Session created: %s (agent=%s, channel=%s, peer=%s)",
                     session_id, agent_id, channel, peer)
        return {"ok": True, "session": asdict(session)}

    def get_session(self, session_id: str) -> Optional[Dict]:
        """Return a single session or None."""
        session = self.sessions.get(session_id)
        return asdict(session) if session else None

    def list_sessions(self, channel: Optional[str] = None,
                      agent_id: Optional[str] = None) -> List[Dict]:
        """List sessions, optionally filtered by channel or agent."""
        results = []
        for s in self.sessions.values():
            if channel and s.channel != channel.lower():
                continue
            if agent_id and s.agent_id != agent_id:
                continue
            results.append(asdict(s))
        return results

    def close_session(self, session_id: str) -> Dict:
        """Close and remove a session."""
        session = self.sessions.pop(session_id, None)
        if session is None:
            return {"ok": False, "error": f"Unknown session: {session_id}"}

        self._emit_event("session.closed", {"session_id": session_id})
        logger.info("Session closed: %s", session_id)
        return {"ok": True, "closed": session_id}

    # ------------------------------------------------------------------
    # Message routing
    # ------------------------------------------------------------------

    def add_routing_rule(self, channel: str, msg_type: str, agent_id: str,
                         priority: int = 0,
                         filter_pattern: Optional[str] = None) -> Dict:
        """Add a routing rule."""
        rule = RoutingRule(
            channel=channel.lower(),
            type=msg_type,
            agent_id=agent_id,
            priority=priority,
            filter_pattern=filter_pattern,
        )
        self.routing_rules.append(rule)
        self.routing_rules.sort(key=lambda r: r.priority)

        self._emit_event("routing.rule_added", asdict(rule))
        logger.info("Routing rule added: %s/%s -> %s (pri=%d)",
                     channel, msg_type, agent_id, priority)
        return {"ok": True, "rule": asdict(rule)}

    def remove_routing_rule(self, rule_id: str) -> Dict:
        """Remove a routing rule by ID."""
        before = len(self.routing_rules)
        self.routing_rules = [r for r in self.routing_rules if r.id != rule_id]
        removed = before - len(self.routing_rules)
        if removed == 0:
            return {"ok": False, "error": f"Rule {rule_id} not found"}
        return {"ok": True, "removed": rule_id}

    def list_routing_rules(self) -> List[Dict]:
        """Return all routing rules sorted by priority."""
        return [asdict(r) for r in sorted(self.routing_rules, key=lambda r: r.priority)]

    def set_routing_rules(self, rules: List[Dict]) -> Dict:
        """Replace the entire routing table."""
        self.routing_rules = []
        for r in rules:
            self.routing_rules.append(RoutingRule(
                channel=r.get("channel", "").lower(),
                type=r.get("type", "dm"),
                agent_id=r.get("agent_id", ""),
                priority=r.get("priority", 0),
                filter_pattern=r.get("filter_pattern"),
                id=r.get("id", ""),
            ))
        self.routing_rules.sort(key=lambda r: r.priority)
        return {"ok": True, "count": len(self.routing_rules)}

    def resolve_route(self, channel: str, msg_type: str,
                      text: str = "") -> Optional[str]:
        """
        Find the best agent_id for a given channel + message type.

        Applies filter patterns (if any) and returns the highest-priority match.
        """
        import re
        channel = channel.lower()
        for rule in sorted(self.routing_rules, key=lambda r: r.priority):
            if rule.channel != channel:
                continue
            if rule.type != msg_type:
                continue
            if rule.filter_pattern:
                try:
                    if not re.search(rule.filter_pattern, text, re.IGNORECASE):
                        continue
                except re.error:
                    pass  # bad pattern -- skip filter
            return rule.agent_id
        return None

    async def route_message(self, channel: str, peer: str, text: str,
                            msg_type: str = "dm",
                            attachments: Optional[List] = None,
                            metadata: Optional[Dict] = None) -> Dict:
        """
        Route an inbound message through the gateway.

        1. Enforce DM policy
        2. Resolve the target agent via routing rules
        3. Find or create a session
        4. Append the message to the session
        5. Return routing result
        """
        channel = channel.lower()

        # ---- DM policy enforcement ----
        if msg_type == "dm":
            policy_result = self._enforce_dm_policy(peer)
            if not policy_result["allowed"]:
                return {
                    "ok": False,
                    "error": policy_result["reason"],
                    "policy": self.dm_policy,
                }

        # ---- Resolve agent ----
        agent_id = self.resolve_route(channel, msg_type, text)
        if agent_id is None:
            return {
                "ok": False,
                "error": f"No routing rule matches {channel}/{msg_type}",
            }

        agent = self.agents.get(agent_id)
        if agent is None:
            return {"ok": False, "error": f"Routed agent {agent_id} not registered"}

        # ---- Find or create session ----
        session = self._find_session(agent_id, channel, peer)
        if session is None:
            result = self.create_session(agent_id, channel, peer, metadata)
            if not result.get("ok"):
                return result
            session = self.sessions[result["session"]["id"]]

        # ---- Append message ----
        now = _now_iso()
        message_record = {
            "id": secrets.token_hex(8),
            "direction": "inbound",
            "peer": peer,
            "text": text,
            "attachments": attachments or [],
            "metadata": metadata or {},
            "timestamp": now,
        }
        session.messages.append(message_record)
        session.last_activity = now

        # Update channel message counter
        ch = self.channels.get(channel)
        if ch:
            ch.message_count += 1

        # Update agent message counter
        agent["message_count"] = agent.get("message_count", 0) + 1

        self._emit_event("message.routed", {
            "channel": channel,
            "peer": peer,
            "agent_id": agent_id,
            "session_id": session.id,
            "message_id": message_record["id"],
        })

        return {
            "ok": True,
            "agent_id": agent_id,
            "session_id": session.id,
            "message_id": message_record["id"],
        }

    # ------------------------------------------------------------------
    # DM policy
    # ------------------------------------------------------------------

    def set_dm_policy(self, policy: str) -> Dict:
        """
        Set the DM policy.

        Valid policies:
          - "pairing"   : DMs require a valid pairing code
          - "allowlist"  : DMs allowed only from peers in the allowlist
          - "open"       : DMs allowed from anyone
        """
        valid = ("pairing", "allowlist", "open")
        if policy not in valid:
            return {"ok": False, "error": f"Invalid policy; must be one of {valid}"}
        self.dm_policy = policy
        self._emit_event("dm_policy.changed", {"policy": policy})
        logger.info("DM policy set to: %s", policy)
        return {"ok": True, "policy": policy}

    def add_to_allowlist(self, peer_id: str) -> Dict:
        """Add a peer ID to the DM allowlist."""
        self.dm_allowlist.add(peer_id)
        return {"ok": True, "allowlist_size": len(self.dm_allowlist)}

    def remove_from_allowlist(self, peer_id: str) -> Dict:
        """Remove a peer ID from the DM allowlist."""
        self.dm_allowlist.discard(peer_id)
        return {"ok": True, "allowlist_size": len(self.dm_allowlist)}

    def get_allowlist(self) -> List[str]:
        """Return the current DM allowlist."""
        return sorted(self.dm_allowlist)

    def _enforce_dm_policy(self, peer: str) -> Dict:
        """Check whether a DM from *peer* is allowed under the current policy."""
        if self.dm_policy == "open":
            return {"allowed": True, "reason": "open policy"}

        if self.dm_policy == "allowlist":
            if peer in self.dm_allowlist:
                return {"allowed": True, "reason": "peer is allowlisted"}
            return {
                "allowed": False,
                "reason": f"Peer {peer} is not on the DM allowlist",
            }

        if self.dm_policy == "pairing":
            # Under pairing policy, peer must have been paired as a node
            paired_node_ids = {
                nid for nid, node in self.nodes.items()
                if node.status == "online"
            }
            # Allow if the peer string matches any online node id
            if peer in paired_node_ids:
                return {"allowed": True, "reason": "peer is a paired node"}
            # Also check if any node name matches
            paired_names = {
                node.name for node in self.nodes.values()
                if node.status == "online"
            }
            if peer in paired_names:
                return {"allowed": True, "reason": "peer matches a paired node name"}
            return {
                "allowed": False,
                "reason": "DM policy is 'pairing'; peer has no paired node",
            }

        return {"allowed": False, "reason": "Unknown policy"}

    # ------------------------------------------------------------------
    # Status and reporting
    # ------------------------------------------------------------------

    def get_status(self) -> Dict:
        """Return a comprehensive status report."""
        connected = [ch for ch in self.channels.values() if ch.status == "connected"]
        online_nodes = [n for n in self.nodes.values() if n.status == "online"]
        return {
            "ok": True,
            "channels": {
                "total": len(self.channels),
                "connected": len(connected),
                "list": [asdict(ch) for ch in self.channels.values()],
            },
            "nodes": {
                "total": len(self.nodes),
                "online": len(online_nodes),
                "list": [asdict(n) for n in self.nodes.values()],
            },
            "agents": {
                "total": len(self.agents),
                "list": list(self.agents.values()),
            },
            "sessions": {
                "total": len(self.sessions),
                "active": len(self.sessions),
            },
            "routing_rules": len(self.routing_rules),
            "dm_policy": self.dm_policy,
            "pending_pairing_codes": len(self.pairing_codes),
            "timestamp": _now_iso(),
        }

    # ------------------------------------------------------------------
    # WebSocket client tracking
    # ------------------------------------------------------------------

    def register_ws_client(self, ws) -> None:
        """Track a connected WebSocket client."""
        self._ws_clients.append(ws)
        logger.info("WebSocket client connected (%d total)", len(self._ws_clients))

    def unregister_ws_client(self, ws) -> None:
        """Remove a disconnected WebSocket client."""
        try:
            self._ws_clients.remove(ws)
        except ValueError:
            pass
        logger.info("WebSocket client disconnected (%d total)", len(self._ws_clients))

    async def broadcast(self, event: str, data: Dict) -> None:
        """Broadcast an event to all connected WebSocket clients."""
        payload = json.dumps({"event": event, "data": data, "ts": _now_iso()})
        dead = []
        for ws in self._ws_clients:
            try:
                await ws.send(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.unregister_ws_client(ws)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _find_session(self, agent_id: str, channel: str,
                      peer: str) -> Optional[Session]:
        """Find an existing session for the given agent/channel/peer combo."""
        for s in self.sessions.values():
            if s.agent_id == agent_id and s.channel == channel and s.peer == peer:
                return s
        return None

    def _emit_event(self, event: str, data: Dict) -> None:
        """Log an event internally and schedule broadcast to WS clients."""
        record = {"event": event, "data": data, "ts": _now_iso()}
        self._event_log.append(record)
        # Keep event log bounded
        if len(self._event_log) > 1000:
            self._event_log = self._event_log[-500:]

        # Fire-and-forget broadcast (safe in running event loop)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(event, data))
        except RuntimeError:
            pass  # No running event loop -- skip broadcast

    def get_event_log(self, limit: int = 50) -> List[Dict]:
        """Return the most recent gateway events."""
        return list(reversed(self._event_log[-limit:]))
