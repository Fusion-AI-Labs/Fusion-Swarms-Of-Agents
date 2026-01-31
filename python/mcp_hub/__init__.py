"""
MCP Ecosystem Hub — Central registry for MCP servers and cross-server tool discovery.

Bridges Stitch MCP, n8n MCP, Chrome DevTools MCP, and custom MCP servers
into a unified tool invocation layer.
"""

from .registry import MCPHubRegistry

__all__ = ["MCPHubRegistry"]
