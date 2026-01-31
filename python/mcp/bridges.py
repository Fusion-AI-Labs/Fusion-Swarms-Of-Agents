"""
MCP External Bridges - REST/GraphQL to MCP protocol adapters.

Bridges external APIs (REST, GraphQL, webhooks) into the MCP
tool protocol so they can be used by AI clients seamlessly.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionMCPBridges")


@dataclass
class BridgeEndpoint:
    """An external API endpoint bridged to MCP."""
    name: str
    description: str
    url: str
    method: str = "GET"  # GET, POST, PUT, DELETE
    headers: Dict[str, str] = field(default_factory=dict)
    body_template: Optional[Dict[str, Any]] = None
    query_params: Dict[str, str] = field(default_factory=dict)
    response_path: str = ""  # JMESPath-like dotted path to extract result
    input_schema: Dict[str, Any] = field(default_factory=dict)
    auth_type: str = "none"  # "none", "bearer", "basic", "api_key"
    auth_value: str = ""


@dataclass
class GraphQLBridge:
    """A GraphQL endpoint bridged to MCP."""
    name: str
    description: str
    url: str
    query: str
    variables_schema: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    response_path: str = ""


class MCPBridgeManager:
    """
    Manages bridges between external APIs and the MCP protocol.

    Converts REST and GraphQL endpoints into MCP-compatible tools.
    """

    def __init__(self):
        self._rest_bridges: Dict[str, BridgeEndpoint] = {}
        self._graphql_bridges: Dict[str, GraphQLBridge] = {}

    def add_rest_bridge(self, endpoint: BridgeEndpoint):
        """Register a REST endpoint as an MCP tool."""
        tool_name = f"bridge_{endpoint.name}"
        self._rest_bridges[tool_name] = endpoint
        logger.info(f"Registered REST bridge: {tool_name} -> {endpoint.method} {endpoint.url}")

    def add_graphql_bridge(self, bridge: GraphQLBridge):
        """Register a GraphQL query as an MCP tool."""
        tool_name = f"bridge_{bridge.name}"
        self._graphql_bridges[tool_name] = bridge
        logger.info(f"Registered GraphQL bridge: {tool_name} -> {bridge.url}")

    def list_tools(self) -> List[Dict]:
        """List all bridged tools as MCP tool definitions."""
        tools = []

        for name, ep in self._rest_bridges.items():
            schema = ep.input_schema or {
                "type": "object",
                "properties": {},
            }
            tools.append({
                "name": name,
                "description": ep.description,
                "inputSchema": schema,
            })

        for name, gql in self._graphql_bridges.items():
            tools.append({
                "name": name,
                "description": gql.description,
                "inputSchema": gql.variables_schema or {
                    "type": "object",
                    "properties": {},
                },
            })

        return tools

    async def call_tool(self, name: str, arguments: Dict[str, Any] = None) -> Dict:
        """Execute a bridged tool call."""
        arguments = arguments or {}

        if name in self._rest_bridges:
            return await self._call_rest(self._rest_bridges[name], arguments)
        elif name in self._graphql_bridges:
            return await self._call_graphql(self._graphql_bridges[name], arguments)
        else:
            return {"error": f"Unknown bridge: {name}"}

    async def _call_rest(self, endpoint: BridgeEndpoint, args: Dict) -> Dict:
        """Execute a REST bridge call."""
        try:
            import aiohttp

            # Build URL with query params
            url = endpoint.url
            for key, value in args.items():
                url = url.replace(f"{{{key}}}", str(value))

            headers = dict(endpoint.headers)
            # Apply auth
            if endpoint.auth_type == "bearer":
                headers["Authorization"] = f"Bearer {endpoint.auth_value}"
            elif endpoint.auth_type == "api_key":
                headers["X-API-Key"] = endpoint.auth_value

            # Build body
            body = None
            if endpoint.body_template:
                body = dict(endpoint.body_template)
                for key, value in args.items():
                    if key in body:
                        body[key] = value

            async with aiohttp.ClientSession() as session:
                method = getattr(session, endpoint.method.lower(), session.get)
                kwargs = {"headers": headers}
                if body:
                    kwargs["json"] = body
                if endpoint.query_params:
                    params = dict(endpoint.query_params)
                    params.update({k: v for k, v in args.items() if k not in (body or {})})
                    kwargs["params"] = params

                async with method(url, **kwargs) as resp:
                    data = await resp.json()
                    # Extract nested response
                    if endpoint.response_path:
                        for key in endpoint.response_path.split("."):
                            if isinstance(data, dict):
                                data = data.get(key, data)
                    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}

        except Exception as e:
            logger.error(f"REST bridge error ({endpoint.name}): {e}")
            return {"error": str(e)}

    async def _call_graphql(self, bridge: GraphQLBridge, args: Dict) -> Dict:
        """Execute a GraphQL bridge call."""
        try:
            import aiohttp

            headers = {"Content-Type": "application/json", **bridge.headers}

            async with aiohttp.ClientSession() as session:
                async with session.post(bridge.url, headers=headers, json={
                    "query": bridge.query,
                    "variables": args,
                }) as resp:
                    data = await resp.json()
                    if bridge.response_path:
                        for key in bridge.response_path.split("."):
                            if isinstance(data, dict):
                                data = data.get(key, data)
                    return {"content": [{"type": "text", "text": json.dumps(data, default=str)}]}

        except Exception as e:
            logger.error(f"GraphQL bridge error ({bridge.name}): {e}")
            return {"error": str(e)}

    def remove_bridge(self, name: str) -> bool:
        """Remove a bridge by name."""
        if name in self._rest_bridges:
            del self._rest_bridges[name]
            return True
        if name in self._graphql_bridges:
            del self._graphql_bridges[name]
            return True
        return False


# Singleton
_bridge_manager: Optional[MCPBridgeManager] = None


def get_bridge_manager() -> MCPBridgeManager:
    global _bridge_manager
    if _bridge_manager is None:
        _bridge_manager = MCPBridgeManager()
    return _bridge_manager
