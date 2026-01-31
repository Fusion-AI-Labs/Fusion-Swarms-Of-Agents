"""
Companion Node System — Remote device pairing, capability discovery, and command relay.

Supports headless node hosts (Linux/Windows) and companion apps (macOS/iOS/Android).
Provides pairing, heartbeat monitoring, capability negotiation, and command execution.
"""

from .node_manager import NodeManager
from .capabilities import CAPABILITIES, Capability, CapabilityCategory

__all__ = ["NodeManager", "CAPABILITIES", "Capability", "CapabilityCategory"]
