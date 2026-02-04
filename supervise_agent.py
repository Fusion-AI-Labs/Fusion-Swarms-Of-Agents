#!/usr/bin/env python3
"""
Agent Supervision Dashboard - Real-time monitoring and intervention
Watches the Fusion Swarm agent, detects errors, ensures compliance with behavior rules.
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime
from collections import deque

API_BASE = "http://localhost:9009/api/v1"
CHECK_INTERVAL = 5  # seconds
MAX_HISTORY = 50

class AgentSupervisor:
    def __init__(self):
        self.message_history = deque(maxlen=MAX_HISTORY)
        self.tool_call_count = 0
        self.menu_violations = 0
        self.delegation_count = 0
        self.error_count = 0
        self.last_check = time.time()

    async def check_agent_status(self):
        """Get current agent context and status."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{API_BASE}/context/current", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        return await resp.json()
        except Exception as e:
            print(f"⚠ Cannot reach agent API: {e}")
        return None

    async def check_recent_messages(self):
        """Get recent agent messages and analyze behavior."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{API_BASE}/messages/recent?limit=10", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("messages", [])
        except Exception as e:
            pass
        return []

    async def check_god_agents_status(self):
        """Verify GOD agents network connectivity."""
        try:
            async with aiohttp.ClientSession() as session:
                # Check if agents_network Docker is responding
                async with session.get("http://localhost:8080/health", timeout=aiohttp.ClientTimeout(total=3)) as resp:
                    if resp.status == 200:
                        return {"status": "operational", "port": 8080}
        except:
            pass
        return {"status": "offline"}

    def analyze_message(self, msg):
        """Analyze message for compliance with behavior rules."""
        msg_type = msg.get("type", "")
        content = str(msg.get("content", "") or msg.get("heading", "") or msg.get("text", ""))

        violations = []

        # Check for menu patterns
        if msg_type == "response":
            content_lower = content.lower()
            if any(pattern in content_lower for pattern in ["which do you want", "pick now", "options:", "a)", "b)", "c)", "d)"]):
                violations.append("MENU_OUTPUT")
                self.menu_violations += 1

            if content_lower.count("time:") >= 3:
                violations.append("TIME_ESTIMATES")

            if "remaining tasks" in content_lower or "🔴 critical" in content_lower:
                violations.append("TASK_LIST")

        # Check for tool calls (good behavior)
        if msg_type == "tool":
            self.tool_call_count += 1
            tool_name = msg.get("tool_name", "")
            if tool_name == "call_subordinate":
                self.delegation_count += 1

        # Check for errors
        if msg_type == "error":
            self.error_count += 1

        return violations

    async def supervise(self):
        """Main supervision loop."""
        print("═══════════════════════════════════════════════════════════")
        print("  AGENT SUPERVISION DASHBOARD — Real-time Monitoring")
        print("═══════════════════════════════════════════════════════════\n")

        iteration = 0
        while True:
            iteration += 1
            now = datetime.now().strftime("%H:%M:%S")

            # Check agent status
            status = await self.check_agent_status()
            messages = await self.check_recent_messages()
            god_status = await self.check_god_agents_status()

            # Analyze recent messages
            new_violations = []
            for msg in messages:
                if msg not in self.message_history:
                    self.message_history.append(msg)
                    violations = self.analyze_message(msg)
                    if violations:
                        new_violations.extend(violations)

            # Print status update
            print(f"\r[{now}] Iteration {iteration:03d} | "
                  f"Tools: {self.tool_call_count} | "
                  f"Delegations: {self.delegation_count} | "
                  f"Errors: {self.error_count} | "
                  f"Menu Violations: {self.menu_violations} | "
                  f"GOD: {god_status['status']}", end="", flush=True)

            # Alert on violations
            if new_violations:
                print(f"\n⚠ BEHAVIOR VIOLATION DETECTED: {', '.join(new_violations)}")
                print("   Agent may be outputting menus/lists instead of executing")

            # Alert on errors
            if messages and messages[0].get("type") == "error":
                print(f"\n⚠ AGENT ERROR: {messages[0].get('content', 'Unknown error')[:100]}")

            # Check if agent is stuck
            if iteration % 12 == 0:  # Every minute
                print(f"\n[{now}] Status check:")
                print(f"  • Tool calls: {self.tool_call_count}")
                print(f"  • Delegations: {self.delegation_count}")
                print(f"  • GOD agents: {god_status['status']}")
                if self.tool_call_count == 0 and iteration > 12:
                    print("  ⚠ WARNING: No tool calls detected — agent may be stuck")

            await asyncio.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    supervisor = AgentSupervisor()
    try:
        asyncio.run(supervisor.supervise())
    except KeyboardInterrupt:
        print("\n\nSupervision stopped.")
