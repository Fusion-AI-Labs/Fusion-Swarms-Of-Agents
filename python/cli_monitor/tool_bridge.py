"""
Tool Bridge — bridges CLI model tools into the Fusion Swarms agent tool system.
Caches tool call results from CLI agents to reduce duplicate API calls.
"""

import time


class ToolBridge:
    def __init__(self, agent=None):
        self.agent = agent
        self.shared_tools: dict[str, dict] = {}  # tool_name -> {provider, last_result, ttl, timestamp}

    def register_tool_result(self, tool_name: str, result: str,
                             provider: str = "", ttl: int = 300):
        """Register a tool result from a CLI agent for sharing."""
        self.shared_tools[tool_name] = {
            "provider": provider,
            "last_result": result[:5000],
            "ttl": ttl,
            "timestamp": time.time(),
        }

    def get_cached_result(self, tool_name: str, args: dict = None) -> str | None:
        """Get a cached result if still valid (within TTL)."""
        entry = self.shared_tools.get(tool_name)
        if not entry:
            return None
        if time.time() - entry["timestamp"] > entry["ttl"]:
            del self.shared_tools[tool_name]
            return None
        return entry["last_result"]

    def get_shared_tools(self) -> list[dict]:
        """List all currently shared tools with their metadata."""
        now = time.time()
        result = []
        expired = []
        for name, entry in self.shared_tools.items():
            if now - entry["timestamp"] > entry["ttl"]:
                expired.append(name)
                continue
            result.append({
                "tool_name": name,
                "provider": entry["provider"],
                "age_seconds": int(now - entry["timestamp"]),
                "ttl": entry["ttl"],
                "has_result": bool(entry["last_result"]),
            })
        # Clean up expired
        for name in expired:
            del self.shared_tools[name]
        return result

    def clear(self):
        """Clear all cached tools."""
        self.shared_tools.clear()
