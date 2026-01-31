"""
MCP Ecosystem Hub — Central registry for all MCP servers and tool discovery.
Bridges Stitch MCP, n8n MCP, Chrome DevTools MCP, and custom MCP servers.
"""

import logging
import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger("FusionMCPHub")


class ServerStatus(str, Enum):
    """Health status of a registered MCP server."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# In-memory stores (would be persisted in production)
# ---------------------------------------------------------------------------
_servers: Dict[str, Dict[str, Any]] = {}
_health_cache: Dict[str, Dict[str, Any]] = {}  # server_name -> {status, checked_at}

HEALTH_CHECK_TIMEOUT = 5  # seconds


class MCPHubRegistry:
    """Central registry for MCP servers and their tools."""

    # ------------------------------------------------------------------
    # Server registration
    # ------------------------------------------------------------------

    @staticmethod
    def register_server(
        name: str,
        namespace: str,
        endpoint: str,
        tools: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Register (or update) an MCP server in the hub.

        Args:
            name: Unique server name (e.g. 'stitch-mcp', 'n8n-mcp').
            namespace: Tool namespace prefix (e.g. 'stitch', 'n8n').
            endpoint: Base URL for the MCP server.
            tools: List of tool definitions the server exposes.
            metadata: Arbitrary metadata (version, description, auth info, ...).

        Returns:
            The registered server dict.
        """
        now = time.time()
        is_new = name not in _servers

        server: Dict[str, Any] = {
            "name": name,
            "namespace": namespace,
            "endpoint": endpoint.rstrip("/"),
            "tools": _normalise_tools(tools or [], namespace),
            "metadata": metadata or {},
            "registered_at": now if is_new else _servers[name].get("registered_at", now),
            "updated_at": now,
            "status": ServerStatus.UNKNOWN.value,
        }

        _servers[name] = server
        action = "registered" if is_new else "updated"
        logger.info("MCP server '%s' %s (%d tools, endpoint=%s)", name, action, len(server["tools"]), endpoint)
        return server

    @staticmethod
    def remove_server(name: str) -> bool:
        """Remove an MCP server from the registry. Returns True if it existed."""
        removed = _servers.pop(name, None)
        _health_cache.pop(name, None)
        if removed:
            logger.info("MCP server '%s' removed", name)
        return removed is not None

    @staticmethod
    def list_servers() -> List[Dict[str, Any]]:
        """Return all registered MCP servers."""
        return list(_servers.values())

    @staticmethod
    def get_server(name: str) -> Optional[Dict[str, Any]]:
        """Return a single server by name, or None."""
        return _servers.get(name)

    # ------------------------------------------------------------------
    # Tool discovery
    # ------------------------------------------------------------------

    @staticmethod
    def list_all_tools(namespace: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return tools across all registered servers.

        If *namespace* is given, only tools from that namespace are returned.
        """
        tools: List[Dict[str, Any]] = []
        for server in _servers.values():
            if namespace and server["namespace"] != namespace:
                continue
            for tool in server.get("tools", []):
                tools.append({
                    **tool,
                    "server_name": server["name"],
                    "server_endpoint": server["endpoint"],
                })
        return tools

    @staticmethod
    def find_tool(full_name: str) -> Optional[Dict[str, Any]]:
        """Find a tool by its full namespaced name (e.g. 'stitch.run_workflow').

        Returns the tool dict augmented with server info, or None.
        """
        for server in _servers.values():
            for tool in server.get("tools", []):
                if tool.get("full_name") == full_name:
                    return {
                        **tool,
                        "server_name": server["name"],
                        "server_endpoint": server["endpoint"],
                    }
        return None

    # ------------------------------------------------------------------
    # Tool invocation proxy
    # ------------------------------------------------------------------

    @staticmethod
    def invoke_tool(
        tool_name: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """Invoke a tool by its full namespaced name.

        Routes the call to the correct MCP server. In production this would
        use the MCP protocol (JSON-RPC over stdio / SSE). Here we simulate
        with an HTTP POST to the server endpoint.
        """
        tool_info = MCPHubRegistry.find_tool(tool_name)
        if tool_info is None:
            return {"error": f"Tool '{tool_name}' not found in any registered server"}

        server_name = tool_info["server_name"]
        server = _servers.get(server_name)
        if server is None:
            return {"error": f"Server '{server_name}' no longer registered"}

        endpoint = server["endpoint"]
        invoke_url = f"{endpoint}/tools/invoke"

        payload = {
            "tool": tool_info.get("name"),
            "namespace": tool_info.get("namespace", server["namespace"]),
            "params": params or {},
        }

        try:
            resp = requests.post(invoke_url, json=payload, timeout=timeout)
            resp.raise_for_status()
            return {
                "status": "ok",
                "server": server_name,
                "tool": tool_name,
                "result": resp.json(),
            }
        except requests.ConnectionError:
            _health_cache[server_name] = {"status": ServerStatus.UNREACHABLE.value, "checked_at": time.time()}
            server["status"] = ServerStatus.UNREACHABLE.value
            return {"error": f"Cannot reach server '{server_name}' at {endpoint}"}
        except requests.Timeout:
            return {"error": f"Timeout invoking tool '{tool_name}' on server '{server_name}'"}
        except requests.HTTPError as exc:
            return {"error": f"HTTP error from '{server_name}': {exc}"}
        except Exception as exc:
            return {"error": f"Unexpected error invoking '{tool_name}': {exc}"}

    # ------------------------------------------------------------------
    # Health checking
    # ------------------------------------------------------------------

    @staticmethod
    def check_health(server_name: Optional[str] = None) -> Dict[str, Any]:
        """Check health of one or all registered MCP servers.

        Each server is probed with a GET to ``{endpoint}/health``.
        Returns a dict mapping server names to their health status.
        """
        targets = {}
        if server_name:
            srv = _servers.get(server_name)
            if srv is None:
                return {"error": f"Server '{server_name}' not found"}
            targets[server_name] = srv
        else:
            targets = dict(_servers)

        results: Dict[str, Any] = {}
        for name, srv in targets.items():
            status = _probe_server(srv)
            srv["status"] = status
            _health_cache[name] = {"status": status, "checked_at": time.time()}
            results[name] = {"status": status, "endpoint": srv["endpoint"]}

        return results


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _normalise_tools(
    tools: List[Dict[str, Any]],
    namespace: str,
) -> List[Dict[str, Any]]:
    """Ensure every tool has a full_name with the namespace prefix."""
    normalised = []
    for tool in tools:
        t = dict(tool)
        raw_name = t.get("name", "unknown")
        t["namespace"] = namespace
        if not raw_name.startswith(f"{namespace}."):
            t["full_name"] = f"{namespace}.{raw_name}"
        else:
            t["full_name"] = raw_name
        normalised.append(t)
    return normalised


def _probe_server(server: Dict[str, Any]) -> str:
    """Probe a server's health endpoint and return a status string."""
    endpoint = server.get("endpoint", "")
    health_url = f"{endpoint}/health"
    try:
        resp = requests.get(health_url, timeout=HEALTH_CHECK_TIMEOUT)
        if resp.status_code == 200:
            return ServerStatus.HEALTHY.value
        return ServerStatus.DEGRADED.value
    except requests.ConnectionError:
        return ServerStatus.UNREACHABLE.value
    except requests.Timeout:
        return ServerStatus.UNREACHABLE.value
    except Exception:
        return ServerStatus.UNKNOWN.value
