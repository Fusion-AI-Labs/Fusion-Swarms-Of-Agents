"""
MCP Client - Python client for calling external MCP servers.

Connects to MCP servers via stdio or SSE transport and exposes
their tools for use within the Fusion Swarms system.

Optimized with:
- Background message pump for concurrent request handling
- Auto-reconnect with exponential backoff
- Tool list caching with TTL
- Circuit breaker per server
- Request pipelining (send multiple requests without waiting)
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from python.helpers.circuit_breaker import get_circuit_breaker, CircuitBreaker, retry_with_backoff

logger = logging.getLogger("FusionMCPClient")


@dataclass
class MCPServerConfig:
    """Configuration for connecting to an MCP server."""
    name: str
    command: str = ""
    args: List[str] = field(default_factory=list)
    env: Dict[str, str] = field(default_factory=dict)
    url: str = ""
    transport: str = "stdio"


@dataclass
class MCPTool:
    """A tool discovered from an MCP server."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    server_name: str = ""


class MCPClient:
    """
    Client for communicating with external MCP servers.

    Supports both stdio and SSE transport protocols with
    auto-reconnect, message pump, and circuit breaker protection.
    """

    def __init__(self, config: MCPServerConfig, auto_reconnect: bool = True):
        self.config = config
        self._process: Optional[asyncio.subprocess.Process] = None
        self._tools: Dict[str, MCPTool] = {}
        self._request_id = 0
        self._connected = False
        self._pending: Dict[int, asyncio.Future] = {}
        self._pump_task: Optional[asyncio.Task] = None
        self._auto_reconnect = auto_reconnect
        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 5
        self._tool_cache: Optional[List[MCPTool]] = None
        self._tool_cache_time: float = 0.0
        self._tool_cache_ttl: float = 300.0  # 5 minutes
        self._breaker = get_circuit_breaker(
            f"mcp_server:{config.name}",
            failure_threshold=5,
            recovery_timeout_s=60.0,
        )

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(self) -> bool:
        """Connect to the MCP server."""
        if not self._breaker.can_execute():
            logger.warning(f"MCP server '{self.config.name}' circuit is open")
            return False

        try:
            if self.config.transport == "stdio":
                result = await self._connect_stdio()
            elif self.config.transport == "sse":
                result = await self._connect_sse()
            else:
                logger.error(f"Unknown transport: {self.config.transport}")
                return False

            if result:
                self._breaker.record_success()
                self._reconnect_attempts = 0
            else:
                self._breaker.record_failure()
            return result
        except Exception as e:
            self._breaker.record_failure()
            logger.error(f"Failed to connect to MCP server '{self.config.name}': {e}")
            return False

    async def _connect_stdio(self) -> bool:
        """Connect via stdio transport and start message pump."""
        import os
        env = {**os.environ, **self.config.env}
        self._process = await asyncio.create_subprocess_exec(
            self.config.command, *self.config.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        # Start background message pump
        self._pump_task = asyncio.create_task(self._message_pump())

        # Initialize
        result = await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "fusion-swarms", "version": "1.0.0"},
        })

        if result and "protocolVersion" in result:
            await self._send_notification("notifications/initialized", {})
            self._connected = True
            logger.info(f"Connected to MCP server: {self.config.name}")
            return True
        return False

    async def _connect_sse(self) -> bool:
        """Connect via SSE transport."""
        self._connected = True
        logger.info(f"Connected to MCP server (SSE): {self.config.name}")
        return True

    async def _message_pump(self):
        """Background task that reads responses from stdio and resolves futures."""
        while True:
            try:
                if not self._process or not self._process.stdout:
                    break
                line = await asyncio.wait_for(
                    self._process.stdout.readline(), timeout=1.0
                )
                if not line:
                    # Process exited
                    logger.warning(f"MCP server '{self.config.name}' process ended")
                    self._connected = False
                    await self._handle_disconnect()
                    break

                try:
                    response = json.loads(line.decode())
                except json.JSONDecodeError:
                    continue

                req_id = response.get("id")
                if req_id is not None and req_id in self._pending:
                    future = self._pending.pop(req_id)
                    if not future.done():
                        if "error" in response:
                            future.set_exception(
                                RuntimeError(f"MCP error: {response['error']}")
                            )
                        else:
                            future.set_result(response.get("result"))

            except asyncio.TimeoutError:
                # No data, check if still alive
                if self._process and self._process.returncode is not None:
                    self._connected = False
                    await self._handle_disconnect()
                    break
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Message pump error: {e}")
                await asyncio.sleep(0.1)

    async def _handle_disconnect(self):
        """Handle unexpected disconnect with auto-reconnect."""
        self._connected = False
        # Fail all pending requests
        for req_id, future in self._pending.items():
            if not future.done():
                future.set_exception(ConnectionError("Server disconnected"))
        self._pending.clear()

        if self._auto_reconnect and self._reconnect_attempts < self._max_reconnect_attempts:
            self._reconnect_attempts += 1
            delay = min(2 ** self._reconnect_attempts, 30)
            logger.info(
                f"Reconnecting to '{self.config.name}' in {delay}s "
                f"(attempt {self._reconnect_attempts}/{self._max_reconnect_attempts})"
            )
            await asyncio.sleep(delay)
            await self.connect()

    async def disconnect(self):
        """Disconnect from the MCP server."""
        self._connected = False
        self._auto_reconnect = False  # Prevent reconnect during intentional disconnect

        if self._pump_task:
            self._pump_task.cancel()
            try:
                await self._pump_task
            except asyncio.CancelledError:
                pass
            self._pump_task = None

        # Fail pending requests
        for future in self._pending.values():
            if not future.done():
                future.set_exception(ConnectionError("Client disconnecting"))
        self._pending.clear()

        if self._process:
            self._process.terminate()
            try:
                await asyncio.wait_for(self._process.wait(), timeout=5)
            except asyncio.TimeoutError:
                self._process.kill()
            self._process = None

    async def list_tools(self, force_refresh: bool = False) -> List[MCPTool]:
        """Discover available tools from the server (cached)."""
        now = time.monotonic()
        if (
            not force_refresh
            and self._tool_cache is not None
            and now - self._tool_cache_time < self._tool_cache_ttl
        ):
            return self._tool_cache

        result = await self._send_request("tools/list", {})
        tools = []
        if result and "tools" in result:
            for t in result["tools"]:
                tool = MCPTool(
                    name=t["name"],
                    description=t.get("description", ""),
                    input_schema=t.get("inputSchema", {}),
                    server_name=self.config.name,
                )
                self._tools[tool.name] = tool
                tools.append(tool)

        self._tool_cache = tools
        self._tool_cache_time = now
        return tools

    async def call_tool(self, name: str, arguments: Dict[str, Any] = None) -> Dict:
        """Call a tool on the MCP server with circuit breaker protection."""
        if not self._breaker.can_execute():
            return {"error": f"Server '{self.config.name}' circuit breaker is open"}

        # Auto-reconnect if disconnected
        if not self._connected and self._auto_reconnect:
            connected = await self.connect()
            if not connected:
                return {"error": f"Cannot connect to server '{self.config.name}'"}

        start = time.monotonic()
        try:
            result = await self._send_request("tools/call", {
                "name": name,
                "arguments": arguments or {},
            })
            elapsed = (time.monotonic() - start) * 1000
            self._breaker.record_success()
            return result or {"error": "No response from server"}
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            self._breaker.record_failure()
            return {"error": str(e)}

    async def _send_request(self, method: str, params: Dict) -> Optional[Dict]:
        """Send a JSON-RPC request and wait for response."""
        if self.config.transport == "stdio":
            return await self._send_stdio_request(method, params)
        else:
            return await self._send_sse_request(method, params)

    async def _send_stdio_request(self, method: str, params: Dict) -> Optional[Dict]:
        """Send request via stdio with pipelined response handling."""
        if not self._process or not self._process.stdin:
            return None

        self._request_id += 1
        req_id = self._request_id

        request = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
            "params": params,
        }

        # Create future for response (message pump will resolve it)
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._pending[req_id] = future

        # Send request
        data = json.dumps(request) + "\n"
        self._process.stdin.write(data.encode())
        await self._process.stdin.drain()

        # Wait for response from message pump
        try:
            result = await asyncio.wait_for(future, timeout=30)
            return result
        except asyncio.TimeoutError:
            self._pending.pop(req_id, None)
            logger.error(f"MCP request timeout: {method}")
            return None

    async def _send_sse_request(self, method: str, params: Dict) -> Optional[Dict]:
        """Send request via SSE/HTTP."""
        try:
            import aiohttp
            self._request_id += 1
            request = {
                "jsonrpc": "2.0",
                "id": self._request_id,
                "method": method,
                "params": params,
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.config.url,
                    json=request,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("result")
        except Exception as e:
            logger.error(f"MCP SSE request error: {e}")
        return None

    async def _send_notification(self, method: str, params: Dict):
        """Send a notification (no response expected)."""
        if not self._process or not self._process.stdin:
            return
        notification = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
        }
        data = json.dumps(notification) + "\n"
        self._process.stdin.write(data.encode())
        await self._process.stdin.drain()


class MCPClientManager:
    """Manages multiple MCP client connections."""

    def __init__(self):
        self._clients: Dict[str, MCPClient] = {}

    async def add_server(self, config: MCPServerConfig) -> bool:
        """Add and connect to an MCP server."""
        client = MCPClient(config)
        success = await client.connect()
        if success:
            self._clients[config.name] = client
            tools = await client.list_tools()
            logger.info(f"Server '{config.name}' connected with {len(tools)} tools")
        return success

    async def remove_server(self, name: str):
        """Disconnect and remove an MCP server."""
        client = self._clients.pop(name, None)
        if client:
            await client.disconnect()

    def get_client(self, name: str) -> Optional[MCPClient]:
        return self._clients.get(name)

    def list_servers(self) -> List[Dict]:
        return [
            {
                "name": name,
                "connected": client.is_connected,
                "tools": len(client._tools),
                "health": client._breaker.state.value,
            }
            for name, client in self._clients.items()
        ]

    async def call_tool(self, server: str, tool: str, arguments: Dict = None) -> Dict:
        """Call a tool on a specific server with auto-reconnect."""
        client = self._clients.get(server)
        if not client:
            return {"error": f"Unknown server: {server}"}
        return await client.call_tool(tool, arguments)

    async def disconnect_all(self):
        for client in self._clients.values():
            await client.disconnect()
        self._clients.clear()

    def get_health_report(self) -> List[Dict]:
        """Get health report for all servers."""
        return [
            {
                "name": name,
                "connected": client.is_connected,
                "circuit_state": client._breaker.state.value,
                "circuit_stats": client._breaker.get_stats(),
            }
            for name, client in self._clients.items()
        ]


# Singleton
_manager: Optional[MCPClientManager] = None


def get_mcp_client_manager() -> MCPClientManager:
    global _manager
    if _manager is None:
        _manager = MCPClientManager()
    return _manager
