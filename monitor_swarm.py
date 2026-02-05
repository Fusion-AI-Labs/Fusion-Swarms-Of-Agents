#!/usr/bin/env python3
"""
Real-time monitor for Fusion Swarms agent activity.
Connects via Socket.IO and displays all agent events.
"""

import socketio
import time
import sys
from datetime import datetime

sio = socketio.Client()

print("=" * 60)
print("  FUSION SWARM AGENT MONITOR")
print("=" * 60)
print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

@sio.event
def connect():
    print(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Connected to Fusion Swarm")
    print("=" * 60)

@sio.event
def disconnect():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ✗ Disconnected from Fusion Swarm")

@sio.on('log_update')
def on_log_update(data):
    """Receive agent activity updates."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    msg_type = data.get('type', 'unknown')
    heading = data.get('heading', '')
    content = data.get('content', '')

    type_emoji = {
        'agent': '🤖',
        'tool': '🔧',
        'response': '💬',
        'error': '❌',
        'warning': '⚠️',
        'info': 'ℹ️'
    }

    emoji = type_emoji.get(msg_type, '📝')

    print(f"\n[{timestamp}] {emoji} {msg_type.upper()}")
    if heading:
        print(f"  ► {heading}")
    if content:
        content_str = str(content)
        if len(content_str) > 500:
            print(f"  {content_str[:500]}...")
        else:
            print(f"  {content_str}")

@sio.on('message_stream')
def on_message_stream(data):
    """Receive streaming message chunks."""
    chunk = data.get('chunk', '')
    if chunk:
        print(chunk, end='', flush=True)

@sio.on('task_update')
def on_task_update(data):
    """Receive task status updates."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    print(f"\n[{timestamp}] 📋 TASK UPDATE")
    print(f"  Task: {data.get('task_id', 'unknown')}")
    print(f"  Status: {data.get('status', 'unknown')}")
    if data.get('progress'):
        print(f"  Progress: {data.get('progress')}")

@sio.on('agent_status')
def on_agent_status(data):
    """Receive agent status updates."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    status = data.get('status', 'unknown')
    status_emoji = '🟢' if status == 'active' else '🟡' if status == 'idle' else '🔴'
    print(f"\n[{timestamp}] {status_emoji} AGENT STATUS: {status}")
    if data.get('message'):
        print(f"  {data.get('message')}")

def monitor():
    """Connect to agent and monitor activity."""
    try:
        sio.connect('http://localhost:9009')

        print("\nMonitoring agent activity... (Press Ctrl+C to stop)\n")
        print("=" * 60)

        # Keep monitoring
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("Monitor stopped by user")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
    finally:
        if sio.connected:
            sio.disconnect()

if __name__ == "__main__":
    monitor()
