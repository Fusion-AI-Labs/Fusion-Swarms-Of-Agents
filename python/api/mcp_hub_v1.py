"""
MCP Ecosystem Hub API — REST endpoints for MCP server registration, tool discovery, and invocation.

Provides HTTP endpoints for managing the central MCP server registry,
discovering tools across all servers, invoking tools, and health-checking.
"""

import logging
from typing import Any, Dict

logger = logging.getLogger("FusionMCPHubAPI")


def register_mcp_hub_routes(app):
    """Register MCP Ecosystem Hub API routes."""

    from mcp_hub.registry import MCPHubRegistry

    @app.route("/api/mcp/hub/servers", methods=["GET"])
    async def mcp_hub_servers_list():
        """List all registered MCP servers."""
        servers = MCPHubRegistry.list_servers()
        return {"servers": servers, "count": len(servers)}

    @app.route("/api/mcp/hub/servers", methods=["POST"])
    async def mcp_hub_servers_register():
        """Register a new MCP server (or update an existing one)."""
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        name = data.get("name", "")
        namespace = data.get("namespace", "")
        endpoint = data.get("endpoint", "")
        if not name or not namespace or not endpoint:
            return {"error": "Missing required fields: name, namespace, endpoint"}, 400
        tools = data.get("tools", [])
        metadata = data.get("metadata", {})
        server = MCPHubRegistry.register_server(
            name=name,
            namespace=namespace,
            endpoint=endpoint,
            tools=tools,
            metadata=metadata,
        )
        return {"status": "registered", "server": server}, 201

    @app.route("/api/mcp/hub/servers/<name>", methods=["DELETE"])
    async def mcp_hub_servers_remove(name: str):
        """Remove an MCP server from the registry."""
        removed = MCPHubRegistry.remove_server(name)
        if not removed:
            return {"error": f"Server '{name}' not found"}, 404
        return {"status": "removed", "name": name}

    @app.route("/api/mcp/hub/tools", methods=["GET"])
    async def mcp_hub_tools_list():
        """List all tools across all registered MCP servers.

        Supports optional ?namespace=<ns> query param to filter by namespace.
        """
        from flask import request
        namespace = request.args.get("namespace")
        tools = MCPHubRegistry.list_all_tools(namespace=namespace)
        return {"tools": tools, "count": len(tools)}

    @app.route("/api/mcp/hub/tools/invoke", methods=["POST"])
    async def mcp_hub_tools_invoke():
        """Invoke a tool on any registered MCP server.

        Request body:
            tool: full namespaced tool name (e.g. 'stitch.run_workflow')
            params: dict of parameters to pass to the tool
            timeout: optional invocation timeout in seconds (default 30)
        """
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        tool_name = data.get("tool", "")
        if not tool_name:
            return {"error": "Missing 'tool' field"}, 400
        params = data.get("params", {})
        timeout = data.get("timeout", 30)
        result = MCPHubRegistry.invoke_tool(
            tool_name=tool_name,
            params=params,
            timeout=timeout,
        )
        if "error" in result:
            return result, 502
        return result

    @app.route("/api/mcp/hub/health", methods=["GET"])
    async def mcp_hub_health():
        """Health-check all registered MCP servers (or a single one).

        Supports optional ?server=<name> query param.
        """
        from flask import request
        server_name = request.args.get("server")
        result = MCPHubRegistry.check_health(server_name=server_name)
        if "error" in result:
            return result, 404
        return {"health": result, "servers_checked": len(result)}

    logger.info("MCP Ecosystem Hub API routes registered")
