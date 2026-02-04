#!/usr/bin/env python3
"""
Test agent responsiveness and behavior via Socket.IO.
Sends a message and watches for the response in real-time.
"""

import socketio
import time
import sys

sio = socketio.Client()

@sio.event
def connect():
    print("✓ Connected to agent")

@sio.event
def disconnect():
    print("✗ Disconnected from agent")

@sio.on('log_update')
def on_log_update(data):
    """Receive agent activity updates."""
    msg_type = data.get('type', 'unknown')
    heading = data.get('heading', '')
    content = data.get('content', '')

    if msg_type in ['agent', 'tool', 'response']:
        print(f"\n[{msg_type.upper()}] {heading}")
        if content and len(str(content)) < 200:
            print(f"  {content[:200]}")

@sio.on('message_stream')
def on_message_stream(data):
    """Receive streaming message chunks."""
    chunk = data.get('chunk', '')
    if chunk:
        print(chunk, end='', flush=True)

def send_test_message():
    """Send a test message to the agent."""
    try:
        print("Connecting to Fusion Swarms agent...")
        sio.connect('http://localhost:9009')

        print("Sending test message...")
        sio.emit('user_message', {
            'text': 'SUPERVISION TEST: Verify the GOD agents network is working. Use the agents_network tool with method="me" to get your profile from the network.'
        })

        print("\nWaiting for agent response (30 seconds)...\n")
        time.sleep(30)

        sio.disconnect()
        print("\n\n✓ Test complete")

    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    send_test_message()
