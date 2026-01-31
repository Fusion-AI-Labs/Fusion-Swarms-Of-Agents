"""
Capability definitions for companion nodes.

Each capability describes a specific action a node can perform.
Capabilities are grouped into categories and discovered during pairing.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class CapabilityCategory(str, Enum):
    """Top-level capability categories."""
    SYSTEM = "system"
    CAMERA = "camera"
    SCREEN = "screen"
    CANVAS = "canvas"
    LOCATION = "location"
    NOTIFICATIONS = "notifications"


@dataclass
class Capability:
    """A single capability that a node can advertise and execute."""
    name: str
    category: CapabilityCategory
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    returns: str = "dict"
    requires_approval: bool = False

    @property
    def full_name(self) -> str:
        return f"{self.category.value}.{self.name}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.full_name,
            "category": self.category.value,
            "description": self.description,
            "parameters": self.parameters,
            "returns": self.returns,
            "requires_approval": self.requires_approval,
        }


# ---------------------------------------------------------------------------
# Built-in capability definitions
# ---------------------------------------------------------------------------

CAPABILITIES: Dict[str, Capability] = {}


def _register(cap: Capability) -> Capability:
    CAPABILITIES[cap.full_name] = cap
    return cap


# -- system --
_register(Capability(
    name="execute",
    category=CapabilityCategory.SYSTEM,
    description="Run an approved shell command on the node.",
    parameters={"command": "str", "timeout": "int (seconds, default 30)"},
    returns="dict with stdout, stderr, exit_code",
    requires_approval=True,
))

_register(Capability(
    name="info",
    category=CapabilityCategory.SYSTEM,
    description="Get system information (OS, CPU, memory, disk, uptime).",
    parameters={},
    returns="dict with os, cpu, memory, disk, uptime fields",
))

# -- camera --
_register(Capability(
    name="snap",
    category=CapabilityCategory.CAMERA,
    description="Capture a photo from the device camera.",
    parameters={"camera": "str (front|back, default back)", "resolution": "str (low|medium|high, default medium)"},
    returns="dict with image_base64, width, height, format",
    requires_approval=True,
))

_register(Capability(
    name="clip",
    category=CapabilityCategory.CAMERA,
    description="Record a short video clip from the device camera.",
    parameters={"camera": "str (front|back, default back)", "duration": "int (seconds, max 30)", "resolution": "str (low|medium|high, default medium)"},
    returns="dict with video_base64, duration, format",
    requires_approval=True,
))

# -- screen --
_register(Capability(
    name="screenshot",
    category=CapabilityCategory.SCREEN,
    description="Capture a screenshot of the node display.",
    parameters={"display": "int (display index, default 0)"},
    returns="dict with image_base64, width, height, format",
    requires_approval=True,
))

_register(Capability(
    name="record",
    category=CapabilityCategory.SCREEN,
    description="Record the node screen for a duration.",
    parameters={"display": "int (display index, default 0)", "duration": "int (seconds, max 60)"},
    returns="dict with video_base64, duration, format",
    requires_approval=True,
))

# -- canvas (browser/webview) --
_register(Capability(
    name="navigate",
    category=CapabilityCategory.CANVAS,
    description="Navigate the node browser/webview to a URL.",
    parameters={"url": "str", "wait_for": "str (selector to wait for, optional)"},
    returns="dict with title, url, status_code",
))

_register(Capability(
    name="eval",
    category=CapabilityCategory.CANVAS,
    description="Execute JavaScript in the node browser/webview context.",
    parameters={"script": "str (JavaScript source)", "timeout": "int (ms, default 5000)"},
    returns="dict with result (serialised return value)",
    requires_approval=True,
))

# -- location --
_register(Capability(
    name="get",
    category=CapabilityCategory.LOCATION,
    description="Get the current GPS location of the node device.",
    parameters={"high_accuracy": "bool (default false)"},
    returns="dict with latitude, longitude, altitude, accuracy",
    requires_approval=True,
))

# -- notifications --
_register(Capability(
    name="send",
    category=CapabilityCategory.NOTIFICATIONS,
    description="Send a push notification on the node device.",
    parameters={"title": "str", "body": "str", "priority": "str (low|normal|high, default normal)"},
    returns="dict with delivered (bool), notification_id",
))


def capabilities_for_category(category: CapabilityCategory) -> List[Capability]:
    """Return all capabilities in a given category."""
    return [c for c in CAPABILITIES.values() if c.category == category]


def lookup(full_name: str) -> Optional[Capability]:
    """Lookup a capability by its full dotted name (e.g. 'system.execute')."""
    return CAPABILITIES.get(full_name)
