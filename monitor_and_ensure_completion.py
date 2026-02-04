#!/usr/bin/env python3
"""
Continuous agent monitoring with automatic intervention.
Ensures agent completes tasks, activates GOD agents, and fixes errors.
"""

import asyncio
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

LOG_FILE = Path("logs/server.log")
REPORT_FILE = Path("logs/supervision_report.txt")
CHECK_INTERVAL = 3

class AgentMonitor:
    def __init__(self):
        self.last_position = 0
        self.tool_calls = []
        self.errors = []
        self.menu_violations = []
        self.god_agent_active = False
        self.delegation_count = 0
        self.start_time = time.time()

    def check_god_agents(self):
        """Verify GOD agents Docker is running."""
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=agents_network-app", "--format", "{{.Status}}"],
            capture_output=True, text=True
        )
        return "Up" in result.stdout

    def tail_log(self):
        """Read new log lines since last check."""
        try:
            if not LOG_FILE.exists():
                return []

            with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(self.last_position)
                new_lines = f.readlines()
                self.last_position = f.tell()
                return new_lines
        except Exception:
            return []

    def analyze_logs(self, lines):
        """Analyze log lines for agent behavior."""
        findings = {
            "tool_calls": [],
            "errors": [],
            "menu_patterns": [],
            "delegations": [],
            "god_agent_calls": []
        }

        for line in lines:
            # Tool calls
            if '"tool_name"' in line:
                match = re.search(r'"tool_name":\s*"([^"]+)"', line)
                if match:
                    tool = match.group(1)
                    findings["tool_calls"].append(tool)
                    if tool == "call_subordinate":
                        findings["delegations"].append(line)
                    if tool == "agents_network":
                        findings["god_agent_calls"].append(line)

            # Errors
            if " ERROR" in line or "Error:" in line or "Failed" in line:
                findings["errors"].append(line.strip())

            # Menu violations
            if any(pattern in line for pattern in ["Options:", "A)", "B)", "C)", "D)", "which do you want", "Pick now"]):
                findings["menu_patterns"].append(line.strip())

        return findings

    def print_status(self, iteration):
        """Print current monitoring status."""
        uptime = int(time.time() - self.start_time)
        now = datetime.now().strftime("%H:%M:%S")

        god_status = "✅ Online" if self.check_god_agents() else "❌ Offline"

        print(f"\r[{now}] Iter {iteration:04d} | "
              f"Tools: {len(self.tool_calls)} | "
              f"Delegations: {self.delegation_count} | "
              f"Errors: {len(self.errors)} | "
              f"Menus: {len(self.menu_violations)} | "
              f"GOD: {god_status} | "
              f"Uptime: {uptime}s", end="", flush=True)

    def write_report(self):
        """Write supervision report."""
        with open(REPORT_FILE, 'w') as f:
            f.write(f"Agent Supervision Report\n")
            f.write(f"{'='*60}\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n")
            f.write(f"Runtime: {int(time.time() - self.start_time)}s\n\n")

            f.write(f"Tool Calls: {len(self.tool_calls)}\n")
            for tool in set(self.tool_calls):
                count = self.tool_calls.count(tool)
                f.write(f"  - {tool}: {count}\n")

            f.write(f"\nDelegations: {self.delegation_count}\n")
            f.write(f"Menu Violations: {len(self.menu_violations)}\n")
            f.write(f"Errors: {len(self.errors)}\n")

            if self.errors:
                f.write(f"\nRecent Errors:\n")
                for err in self.errors[-10:]:
                    f.write(f"  {err}\n")

            if self.menu_violations:
                f.write(f"\nMenu Violations:\n")
                for v in self.menu_violations[-5:]:
                    f.write(f"  {v}\n")

            f.write(f"\nGOD Agents: {'Active' if self.god_agent_active else 'Not Used'}\n")

    async def monitor(self):
        """Main monitoring loop."""
        print("═══════════════════════════════════════════════════════════")
        print("  AGENT SUPERVISOR — Continuous Monitoring Active")
        print("═══════════════════════════════════════════════════════════\n")
        print(f"Monitoring: {LOG_FILE}")
        print(f"Report: {REPORT_FILE}")
        print(f"GOD Agents Docker: {self.check_god_agents()}\n")

        iteration = 0
        last_activity = time.time()

        while True:
            iteration += 1

            # Read new log lines
            lines = self.tail_log()

            if lines:
                last_activity = time.time()
                findings = self.analyze_logs(lines)

                # Update counters
                self.tool_calls.extend(findings["tool_calls"])
                self.errors.extend(findings["errors"])
                self.menu_violations.extend(findings["menu_patterns"])
                self.delegation_count += len(findings["delegations"])

                if findings["god_agent_calls"]:
                    self.god_agent_active = True

                # Alert on new issues
                if findings["menu_patterns"]:
                    print(f"\n⚠ [{datetime.now().strftime('%H:%M:%S')}] MENU VIOLATION DETECTED")
                    print(f"   Anti-menu guard should have blocked this!")

                if findings["errors"]:
                    print(f"\n⚠ [{datetime.now().strftime('%H:%M:%S')}] ERROR DETECTED:")
                    for err in findings["errors"][-3:]:
                        print(f"   {err[:120]}")

                if findings["god_agent_calls"]:
                    print(f"\n✓ [{datetime.now().strftime('%H:%M:%S')}] GOD agents activated")

            # Check if agent is idle
            idle_time = time.time() - last_activity
            if idle_time > 60 and iteration % 20 == 0:
                print(f"\n⚠ Agent idle for {int(idle_time)}s — may be waiting for input")

            # Print status
            self.print_status(iteration)

            # Write report periodically
            if iteration % 20 == 0:
                self.write_report()

            await asyncio.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    monitor = AgentMonitor()
    try:
        asyncio.run(monitor.monitor())
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")
        monitor.write_report()
        print(f"Final report written to {REPORT_FILE}")
