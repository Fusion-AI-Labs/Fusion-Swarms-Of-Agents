"""
Rust Core Bridge - Python client for Fusion Swarms Rust WebSocket Server

This module provides a Python interface to communicate with the Rust core
via WebSocket for low-latency file operations and process management.
"""

import asyncio
import json
import uuid
from datetime import datetime, UTC
from typing import Any, Dict, Optional
import websockets
from websockets.exceptions import ConnectionClosed
import logging

logger = logging.getLogger(__name__)


class RustBridge:
    """
    WebSocket client for communicating with the Fusion Swarms Rust core.

    The Rust core provides low-latency file operations and process management.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 5679):
        self.host = host
        self.port = port
        self.uri = f"ws://{host}:{port}/"
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self._connected = False

    async def connect(self) -> bool:
        """Connect to the Rust WebSocket server."""
        try:
            self.ws = await websockets.connect(self.uri)
            self._connected = True
            # Receive welcome message
            welcome = await self.ws.recv()
            logger.info(f"Connected to Rust core: {welcome[:100]}...")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Rust core: {e}")
            self._connected = False
            return False

    async def disconnect(self):
        """Disconnect from the Rust WebSocket server."""
        if self.ws:
            await self.ws.close()
            self._connected = False
            self.ws = None

    @property
    def is_connected(self) -> bool:
        return self._connected and self.ws is not None

    async def _send_request(self, action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send a request and wait for response."""
        if not self.is_connected:
            if not await self.connect():
                return {"success": False, "error": "Not connected to Rust core"}

        request = {
            "type": "request",
            "id": str(uuid.uuid4()),
            "action": action,
            "payload": payload,
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z")
        }

        try:
            await self.ws.send(json.dumps(request))
            response = await self.ws.recv()
            return json.loads(response)
        except ConnectionClosed:
            self._connected = False
            return {"success": False, "error": "Connection closed"}
        except Exception as e:
            logger.error(f"Request failed: {e}")
            return {"success": False, "error": str(e)}

    # File Operations

    async def file_read(
        self,
        file_path: str,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None
    ) -> Dict[str, Any]:
        """Read a file with optional line range."""
        payload = {"file_path": file_path}
        if start_line is not None:
            payload["start_line"] = start_line
        if end_line is not None:
            payload["end_line"] = end_line
        return await self._send_request("file_read", payload)

    async def file_write(
        self,
        file_path: str,
        content: str,
        create_dirs: bool = True
    ) -> Dict[str, Any]:
        """Write content to a file."""
        return await self._send_request("file_write", {
            "file_path": file_path,
            "content": content,
            "create_dirs": create_dirs
        })

    async def file_edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False
    ) -> Dict[str, Any]:
        """Edit a file with exact string replacement."""
        return await self._send_request("file_edit", {
            "file_path": file_path,
            "old_string": old_string,
            "new_string": new_string,
            "replace_all": replace_all
        })

    async def list_dir(
        self,
        path: str,
        max_depth: int = 3
    ) -> Dict[str, Any]:
        """List directory contents."""
        return await self._send_request("list_dir", {
            "path": path,
            "max_depth": max_depth
        })

    async def glob(
        self,
        pattern: str,
        path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Find files matching a glob pattern."""
        payload = {"pattern": pattern}
        if path:
            payload["path"] = path
        return await self._send_request("glob", payload)

    async def grep_files(
        self,
        pattern: str,
        path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Find files containing a pattern (grep -l equivalent)."""
        payload = {"pattern": pattern}
        if path:
            payload["path"] = path
        return await self._send_request("grep_file", payload)

    async def grep_content(
        self,
        pattern: str,
        path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Search file contents with line numbers."""
        payload = {"pattern": pattern}
        if path:
            payload["path"] = path
        return await self._send_request("grep_content", payload)

    # Process Operations

    async def bash(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout_ms: int = 120000
    ) -> Dict[str, Any]:
        """Execute a bash command."""
        payload = {
            "command": command,
            "timeout_ms": timeout_ms
        }
        if cwd:
            payload["cwd"] = cwd
        return await self._send_request("bash", payload)

    async def spawn_process(
        self,
        command: str,
        args: Optional[list] = None,
        cwd: Optional[str] = None
    ) -> Dict[str, Any]:
        """Spawn a background process."""
        payload = {"command": command}
        if args:
            payload["args"] = args
        if cwd:
            payload["cwd"] = cwd
        return await self._send_request("spawn_process", payload)

    async def kill_process(self, pid: int) -> Dict[str, Any]:
        """Kill a process by PID."""
        return await self._send_request("kill_process", {"pid": pid})

    async def process_status(self, pid: int) -> Dict[str, Any]:
        """Check if a process is running."""
        return await self._send_request("process_status", {"pid": pid})

    # System Operations

    async def ping(self) -> Dict[str, Any]:
        """Ping the Rust core."""
        return await self._send_request("ping", {})

    async def health(self) -> Dict[str, Any]:
        """Get health status of the Rust core."""
        return await self._send_request("health", {})


# Singleton instance
_bridge: Optional[RustBridge] = None


def get_bridge() -> RustBridge:
    """Get or create the singleton RustBridge instance."""
    global _bridge
    if _bridge is None:
        _bridge = RustBridge()
    return _bridge


async def is_rust_core_available() -> bool:
    """Check if the Rust core is running and available."""
    bridge = get_bridge()
    if await bridge.connect():
        result = await bridge.ping()
        return result.get("payload", {}).get("data", {}).get("pong", False)
    return False
