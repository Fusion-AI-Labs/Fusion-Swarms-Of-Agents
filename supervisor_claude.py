#!/usr/bin/env python3
"""
Claude Supervisor - Active agent supervision with error fixing and instruction.
Monitors the Fusion Swarm agent, detects errors, and provides guidance.
"""

import socketio
import time
import sys
import json
from datetime import datetime
from collections import defaultdict

class ClaudeSupervisor:
    def __init__(self):
        self.sio = socketio.Client()
        self.setup_handlers()

        # Monitoring state
        self.errors = []
        self.tool_calls = []
        self.agent_messages = []
        self.last_activity = None
        self.stuck_counter = 0

        # Stats
        self.stats = {
            'messages': 0,
            'tool_calls': 0,
            'errors': 0,
            'interventions': 0
        }

    def setup_handlers(self):
        """Set up Socket.IO event handlers."""

        @self.sio.event
        def connect():
            self.log("🟢 SUPERVISOR CONNECTED TO FUSION SWARM", "SUCCESS")
            self.log("=" * 70, "INFO")

        @self.sio.event
        def disconnect():
            self.log("🔴 SUPERVISOR DISCONNECTED", "ERROR")

        @self.sio.on('log_update')
        def on_log_update(data):
            """Monitor agent activity."""
            self.last_activity = time.time()
            msg_type = data.get('type', 'unknown')
            heading = data.get('heading', '')
            content = data.get('content', '')

            self.log(f"📨 AGENT {msg_type.upper()}: {heading}", "AGENT")

            if content:
                content_str = str(content)[:300]
                self.log(f"   Content: {content_str}", "DETAIL")

            # Track activity
            if msg_type == 'tool':
                self.tool_calls.append({'time': datetime.now(), 'tool': heading, 'content': content})
                self.stats['tool_calls'] += 1

            if msg_type == 'error':
                self.errors.append({'time': datetime.now(), 'error': content})
                self.stats['errors'] += 1
                self.log(f"⚠️  ERROR DETECTED: {content}", "ERROR")

            if msg_type == 'agent':
                self.agent_messages.append({'time': datetime.now(), 'message': heading})
                self.stats['messages'] += 1

        @self.sio.on('message_stream')
        def on_message_stream(data):
            """Monitor streaming responses."""
            chunk = data.get('chunk', '')
            if chunk:
                print(chunk, end='', flush=True)

    def log(self, message, level="INFO"):
        """Formatted logging."""
        timestamp = datetime.now().strftime('%H:%M:%S')

        colors = {
            'SUCCESS': '\033[92m',
            'ERROR': '\033[91m',
            'WARNING': '\033[93m',
            'AGENT': '\033[94m',
            'SUPERVISOR': '\033[95m',
            'DETAIL': '\033[90m',
            'INFO': '\033[0m'
        }

        reset = '\033[0m'
        color = colors.get(level, colors['INFO'])

        print(f"{color}[{timestamp}] {message}{reset}")

    def send_instruction(self, instruction):
        """Send instruction to the agent."""
        self.log(f"📤 SENDING INSTRUCTION TO AGENT", "SUPERVISOR")
        self.log(f"   > {instruction[:200]}", "DETAIL")

        self.sio.emit('user_message', {'text': instruction})
        self.stats['interventions'] += 1

    def check_if_stuck(self):
        """Detect if agent is stuck."""
        if self.last_activity:
            idle_time = time.time() - self.last_activity
            if idle_time > 60:  # 60 seconds no activity
                self.log(f"⚠️  AGENT IDLE FOR {int(idle_time)}s", "WARNING")
                return True
        return False

    def analyze_errors(self):
        """Analyze recent errors and suggest fixes."""
        if not self.errors:
            return None

        recent_errors = self.errors[-5:]  # Last 5 errors
        self.log(f"\n📊 ERROR ANALYSIS: {len(recent_errors)} recent errors", "SUPERVISOR")

        for err in recent_errors:
            self.log(f"   • {err['error'][:100]}", "ERROR")

        return recent_errors

    def print_status(self):
        """Print current supervision status."""
        print("\n" + "=" * 70)
        print("📊 SUPERVISOR STATUS")
        print("=" * 70)
        print(f"Agent Messages:  {self.stats['messages']}")
        print(f"Tool Calls:      {self.stats['tool_calls']}")
        print(f"Errors Detected: {self.stats['errors']}")
        print(f"Interventions:   {self.stats['interventions']}")

        if self.last_activity:
            idle = int(time.time() - self.last_activity)
            print(f"Last Activity:   {idle}s ago")

        print("=" * 70 + "\n")

    def supervise(self):
        """Main supervision loop."""
        try:
            self.log("🚀 CLAUDE SUPERVISOR STARTING...", "SUCCESS")
            self.log("Connecting to Fusion Swarm on port 9009...", "INFO")

            self.sio.connect('http://localhost:9009')

            self.log("\n👁️  ACTIVE SUPERVISION MODE", "SUCCESS")
            self.log("Monitoring agent activity, errors, and performance...\n", "INFO")

            iteration = 0

            while True:
                time.sleep(5)  # Check every 5 seconds
                iteration += 1

                # Periodic status
                if iteration % 12 == 0:  # Every minute
                    self.print_status()

                # Check if stuck
                if self.check_if_stuck():
                    self.log("🔧 INTERVENING: Agent appears stuck", "WARNING")
                    self.send_instruction(
                        "STATUS CHECK: Please report your current task and any blockers. "
                        "If you're waiting for user input, proceed with the most logical option."
                    )
                    self.last_activity = time.time()

                # Analyze errors periodically
                if iteration % 20 == 0 and self.errors:  # Every 100 seconds
                    self.analyze_errors()

        except KeyboardInterrupt:
            self.log("\n\n🛑 SUPERVISOR SHUTDOWN BY USER", "WARNING")
            self.print_status()
        except Exception as e:
            self.log(f"\n❌ SUPERVISOR ERROR: {e}", "ERROR")
            import traceback
            traceback.print_exc()
        finally:
            if self.sio.connected:
                self.sio.disconnect()

if __name__ == "__main__":
    supervisor = ClaudeSupervisor()
    supervisor.supervise()
