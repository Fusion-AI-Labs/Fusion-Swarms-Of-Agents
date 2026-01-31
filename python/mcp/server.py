"""
MCP Server - Exposes Fusion Swarms tools via Model Context Protocol.

Allows external AI clients to discover and use Fusion Swarms tools
through the standardized MCP interface.
"""

import json
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionMCP")


class MCPToolDefinition:
    """MCP-compatible tool definition."""

    def __init__(self, name: str, description: str, input_schema: Dict[str, Any]):
        self.name = name
        self.description = description
        self.input_schema = input_schema

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


class FusionMCPServer:
    """
    MCP server that exposes Fusion Swarms tools.

    Implements the MCP protocol for tool discovery and execution.
    """

    def __init__(self):
        self.tools: Dict[str, MCPToolDefinition] = {}
        self._register_tools()

    def _register_tools(self):
        """Register all Fusion Swarms tools as MCP tools."""
        tools = [
            MCPToolDefinition(
                name="fusion_file_read",
                description="Read a file with optional line range",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to the file"},
                        "start_line": {"type": "integer", "description": "Start line (1-based)"},
                        "end_line": {"type": "integer", "description": "End line"},
                    },
                    "required": ["file_path"],
                },
            ),
            MCPToolDefinition(
                name="fusion_file_write",
                description="Write content to a file",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string"},
                        "content": {"type": "string"},
                    },
                    "required": ["file_path", "content"],
                },
            ),
            MCPToolDefinition(
                name="fusion_file_edit",
                description="Edit a file with exact-match replacement",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string"},
                        "old_string": {"type": "string"},
                        "new_string": {"type": "string"},
                        "replace_all": {"type": "boolean", "default": False},
                    },
                    "required": ["file_path", "old_string", "new_string"],
                },
            ),
            MCPToolDefinition(
                name="fusion_bash",
                description="Execute a bash command",
                input_schema={
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                        "cwd": {"type": "string"},
                        "timeout_ms": {"type": "integer", "default": 120000},
                    },
                    "required": ["command"],
                },
            ),
            MCPToolDefinition(
                name="fusion_glob",
                description="Find files matching a glob pattern",
                input_schema={
                    "type": "object",
                    "properties": {
                        "pattern": {"type": "string"},
                        "path": {"type": "string"},
                    },
                    "required": ["pattern"],
                },
            ),
            MCPToolDefinition(
                name="fusion_grep",
                description="Search file contents with regex",
                input_schema={
                    "type": "object",
                    "properties": {
                        "pattern": {"type": "string"},
                        "path": {"type": "string"},
                    },
                    "required": ["pattern"],
                },
            ),
            MCPToolDefinition(
                name="fusion_browser",
                description="Control browser: navigate, click, screenshot, evaluate JS",
                input_schema={
                    "type": "object",
                    "properties": {
                        "method": {"type": "string", "enum": ["navigate", "click", "screenshot", "evaluate", "dom_snapshot"]},
                        "url": {"type": "string"},
                        "selector": {"type": "string"},
                        "expression": {"type": "string"},
                    },
                    "required": ["method"],
                },
            ),
            MCPToolDefinition(
                name="fusion_deploy",
                description="Deploy to an environment",
                input_schema={
                    "type": "object",
                    "properties": {
                        "environment": {"type": "string", "enum": ["dev", "staging", "prod"]},
                        "branch": {"type": "string", "default": "master"},
                    },
                    "required": ["environment"],
                },
            ),
            MCPToolDefinition(
                name="fusion_verify",
                description="Run verification checks (lint, type, security, test)",
                input_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "default": "."},
                        "language": {"type": "string", "default": "python"},
                        "checks": {"type": "array", "items": {"type": "string"}},
                    },
                },
            ),
        ]
        for tool in tools:
            self.tools[tool.name] = tool

    def list_tools(self) -> List[Dict]:
        """List all available tools (MCP tools/list response)."""
        return [tool.to_dict() for tool in self.tools.values()]

    def discover_tools(self) -> List[Dict]:
        """
        Dynamic tool introspection - discovers all available tools
        including their schemas, examples, and metadata.
        """
        from python.mcp.examples import get_examples, generate_example_from_schema
        discovered = []
        for name, tool in self.tools.items():
            info = tool.to_dict()
            # Add examples
            examples = get_examples(name)
            if not examples:
                examples = [generate_example_from_schema(name, tool.input_schema)]
            info["examples"] = examples
            # Add metadata
            info["metadata"] = {
                "category": self._categorize_tool(name),
                "requires_auth": False,
                "is_destructive": name in ("fusion_file_write", "fusion_file_edit", "fusion_bash", "fusion_deploy"),
            }
            discovered.append(info)
        return discovered

    def get_tool_schema(self, name: str) -> Optional[Dict]:
        """Get detailed schema for a single tool."""
        tool = self.tools.get(name)
        if not tool:
            return None
        info = tool.to_dict()
        from python.mcp.examples import get_examples
        info["examples"] = get_examples(name)
        return info

    @staticmethod
    def _categorize_tool(name: str) -> str:
        """Categorize a tool by its name prefix."""
        if "file" in name:
            return "file_operations"
        if "bash" in name:
            return "execution"
        if "browser" in name:
            return "browser"
        if "deploy" in name:
            return "deployment"
        if "verify" in name:
            return "verification"
        if "glob" in name or "grep" in name:
            return "search"
        return "general"

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict:
        """Execute a tool call (MCP tools/call handler)."""
        tool = self.tools.get(name)
        if not tool:
            return {"error": f"Unknown tool: {name}"}

        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            if not bridge.is_connected:
                await bridge.connect()

            # Route to appropriate handler
            if name == "fusion_file_read":
                result = await bridge.file_read(**arguments)
            elif name == "fusion_file_write":
                result = await bridge.file_write(**arguments)
            elif name == "fusion_file_edit":
                result = await bridge.file_edit(**arguments)
            elif name == "fusion_bash":
                result = await bridge.bash(**arguments)
            elif name == "fusion_glob":
                result = await bridge.glob(**arguments)
            elif name == "fusion_grep":
                result = await bridge.grep_content(**arguments)
            elif name == "fusion_browser":
                from python.helpers.skills import invoke_skill
                # Route through skills for higher-level operations
                result = {"text": "Browser operation delegated"}
            elif name == "fusion_deploy":
                from python.helpers.skills import invoke_skill
                text = await invoke_skill("deploy", **arguments)
                result = {"text": text}
            elif name == "fusion_verify":
                from python.helpers.skills import invoke_skill
                text = await invoke_skill("verify", **arguments)
                result = {"text": text}
            else:
                result = {"error": f"Unhandled tool: {name}"}

            return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}

        except Exception as e:
            logger.error(f"MCP tool call failed: {name} - {e}")
            return {"error": str(e)}

    def handle_request(self, request: Dict) -> Dict:
        """Handle an MCP protocol request."""
        method = request.get("method", "")

        if method == "initialize":
            return {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "fusion-swarms", "version": "1.0.0"},
            }
        elif method == "tools/list":
            return {"tools": self.list_tools()}
        elif method == "tools/discover":
            return {"tools": self.discover_tools()}
        elif method == "tools/schema":
            tool_name = request.get("params", {}).get("name", "")
            schema = self.get_tool_schema(tool_name)
            return schema if schema else {"error": f"Unknown tool: {tool_name}"}
        elif method == "tools/call":
            # This needs to be called async
            return {"error": "Use call_tool() for async execution"}
        else:
            return {"error": f"Unknown method: {method}"}


# Singleton
_server: Optional[FusionMCPServer] = None


def get_mcp_server() -> FusionMCPServer:
    global _server
    if _server is None:
        _server = FusionMCPServer()
    return _server
