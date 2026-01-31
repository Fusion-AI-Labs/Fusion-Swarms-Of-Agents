"""
Companion Node Manager — Remote device pairing, capability discovery, and command relay.
Supports headless node hosts and companion apps (macOS/iOS/Android).
"""

import hashlib
import logging
import secrets
import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional

from .capabilities import CAPABILITIES, Capability, lookup as capability_lookup

logger = logging.getLogger("FusionNodeManager")


class NodeType(str, Enum):
    """Type of companion node."""
    HEADLESS = "headless"       # Linux / Windows server without display
    COMPANION = "companion"     # macOS / iOS / Android device with UI


class NodeStatus(str, Enum):
    """Health status of a node."""
    ONLINE = "online"
    OFFLINE = "offline"
    PAIRING = "pairing"
    DEGRADED = "degraded"


# ---------------------------------------------------------------------------
# In-memory stores (would be persisted in production)
# ---------------------------------------------------------------------------
_nodes: Dict[str, Dict[str, Any]] = {}
_pairing_codes: Dict[str, Dict[str, Any]] = {}  # code -> {node_id, created_at, expires_at}
_command_log: List[Dict[str, Any]] = []

# How long (seconds) before a node with no heartbeat is considered offline.
HEARTBEAT_TIMEOUT = 60


class NodeManager:
    """Manages the full lifecycle of companion nodes."""

    # ------------------------------------------------------------------
    # Pairing
    # ------------------------------------------------------------------

    @staticmethod
    def generate_pairing_code(node_type: str = "headless", label: str = "") -> Dict[str, Any]:
        """Create a new pairing code for a node to use when connecting.

        Returns a dict with the pairing code, the provisional node_id, and expiry.
        """
        node_id = str(uuid.uuid4())
        code = secrets.token_hex(4).upper()  # 8-char hex code
        now = time.time()
        expires_at = now + 300  # 5 minutes

        _pairing_codes[code] = {
            "node_id": node_id,
            "node_type": node_type,
            "label": label,
            "created_at": now,
            "expires_at": expires_at,
        }

        logger.info("Pairing code %s generated for provisional node %s", code, node_id)
        return {
            "pairing_code": code,
            "node_id": node_id,
            "expires_at": expires_at,
        }

    @staticmethod
    def confirm_pairing(
        code: str,
        capabilities: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Confirm a pairing code and register the node.

        Args:
            code: The pairing code previously generated.
            capabilities: List of capability full-names the node supports.
            metadata: Arbitrary metadata (os, arch, app_version, ...).

        Returns:
            The newly registered node dict, or an error dict.
        """
        pairing = _pairing_codes.pop(code, None)
        if pairing is None:
            return {"error": "Invalid or expired pairing code"}
        if time.time() > pairing["expires_at"]:
            return {"error": "Pairing code has expired"}

        node_id = pairing["node_id"]
        now = time.time()

        # Validate capabilities against the known set
        validated_caps: List[str] = []
        if capabilities:
            for cap_name in capabilities:
                if cap_name in CAPABILITIES:
                    validated_caps.append(cap_name)
                else:
                    logger.warning("Node %s advertised unknown capability: %s", node_id, cap_name)

        node: Dict[str, Any] = {
            "id": node_id,
            "type": pairing["node_type"],
            "label": pairing.get("label", ""),
            "status": NodeStatus.ONLINE.value,
            "capabilities": validated_caps,
            "metadata": metadata or {},
            "paired_at": now,
            "last_heartbeat": now,
            "auth_token": _generate_node_token(node_id),
        }

        _nodes[node_id] = node
        logger.info("Node %s (%s) paired successfully with %d capabilities", node_id, node["type"], len(validated_caps))
        return node

    # ------------------------------------------------------------------
    # Registry
    # ------------------------------------------------------------------

    @staticmethod
    def list_nodes(include_offline: bool = True) -> List[Dict[str, Any]]:
        """Return all registered nodes."""
        _refresh_statuses()
        nodes = list(_nodes.values())
        if not include_offline:
            nodes = [n for n in nodes if n["status"] != NodeStatus.OFFLINE.value]
        # Strip auth tokens from listing
        return [_public_view(n) for n in nodes]

    @staticmethod
    def get_node(node_id: str) -> Optional[Dict[str, Any]]:
        """Return a single node by ID, or None."""
        _refresh_statuses()
        node = _nodes.get(node_id)
        if node is None:
            return None
        return _public_view(node)

    @staticmethod
    def remove_node(node_id: str) -> bool:
        """Remove a node from the registry. Returns True if it existed."""
        removed = _nodes.pop(node_id, None)
        if removed:
            logger.info("Node %s removed", node_id)
        return removed is not None

    # ------------------------------------------------------------------
    # Capabilities
    # ------------------------------------------------------------------

    @staticmethod
    def get_capabilities(node_id: str) -> Optional[List[Dict[str, Any]]]:
        """Return the capabilities for a node, with full definitions."""
        node = _nodes.get(node_id)
        if node is None:
            return None
        result: List[Dict[str, Any]] = []
        for cap_name in node.get("capabilities", []):
            cap = capability_lookup(cap_name)
            if cap:
                result.append(cap.to_dict())
            else:
                result.append({"name": cap_name, "description": "Unknown capability"})
        return result

    # ------------------------------------------------------------------
    # Command relay
    # ------------------------------------------------------------------

    @staticmethod
    def send_command(
        node_id: str,
        capability: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a command to a connected node.

        In production this would push via WebSocket / MQTT / push notification.
        Here we validate and log the command, returning a pending receipt.
        """
        node = _nodes.get(node_id)
        if node is None:
            return {"error": f"Node '{node_id}' not found"}

        if node["status"] == NodeStatus.OFFLINE.value:
            return {"error": f"Node '{node_id}' is offline"}

        # Check the node supports the requested capability
        if capability not in node.get("capabilities", []):
            return {"error": f"Node '{node_id}' does not support capability '{capability}'"}

        cap_def = capability_lookup(capability)
        command_id = str(uuid.uuid4())[:12]
        now = time.time()

        entry: Dict[str, Any] = {
            "command_id": command_id,
            "node_id": node_id,
            "capability": capability,
            "params": params or {},
            "requires_approval": cap_def.requires_approval if cap_def else False,
            "status": "pending",
            "created_at": now,
            "completed_at": None,
            "result": None,
        }
        _command_log.append(entry)
        logger.info("Command %s sent to node %s: %s", command_id, node_id, capability)

        # Simulate immediate acknowledgement
        entry["status"] = "acknowledged"

        return {
            "command_id": command_id,
            "status": entry["status"],
            "requires_approval": entry["requires_approval"],
        }

    # ------------------------------------------------------------------
    # Health / heartbeat
    # ------------------------------------------------------------------

    @staticmethod
    def heartbeat(node_id: str) -> Dict[str, Any]:
        """Record a heartbeat from a node."""
        node = _nodes.get(node_id)
        if node is None:
            return {"error": f"Node '{node_id}' not found"}
        node["last_heartbeat"] = time.time()
        if node["status"] in (NodeStatus.OFFLINE.value, NodeStatus.DEGRADED.value):
            node["status"] = NodeStatus.ONLINE.value
        return {"status": node["status"], "last_heartbeat": node["last_heartbeat"]}

    @staticmethod
    def get_status(node_id: str) -> Optional[Dict[str, Any]]:
        """Return health status for a single node."""
        _refresh_statuses()
        node = _nodes.get(node_id)
        if node is None:
            return None
        return {
            "node_id": node_id,
            "status": node["status"],
            "last_heartbeat": node["last_heartbeat"],
            "uptime_seconds": time.time() - node["paired_at"],
            "capabilities_count": len(node.get("capabilities", [])),
        }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _generate_node_token(node_id: str) -> str:
    """Generate a bearer token for node authentication."""
    raw = f"{node_id}:{secrets.token_hex(16)}:{time.time()}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _refresh_statuses() -> None:
    """Mark nodes as offline if their heartbeat has expired."""
    now = time.time()
    for node in _nodes.values():
        if node["status"] == NodeStatus.PAIRING.value:
            continue
        if now - node.get("last_heartbeat", 0) > HEARTBEAT_TIMEOUT:
            if node["status"] != NodeStatus.OFFLINE.value:
                logger.info("Node %s marked offline (heartbeat timeout)", node["id"])
                node["status"] = NodeStatus.OFFLINE.value


def _public_view(node: Dict[str, Any]) -> Dict[str, Any]:
    """Return a node dict without sensitive fields."""
    return {k: v for k, v in node.items() if k != "auth_token"}
