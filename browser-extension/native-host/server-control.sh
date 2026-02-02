#!/bin/bash
# Native messaging host for starting/stopping the Fusion Swarms server
# Called by the browser extension via native messaging protocol
# Protocol: 4-byte little-endian length prefix + JSON payload on stdin/stdout

# Determine project directory dynamically
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Python interpreter configuration
# Use the pyenv python if available (fix for broken venv symlinks), otherwise fallback to system python3
VENV_PYTHON="/home/blackarch/.pyenv/versions/3.12.8/bin/python"
if [ ! -x "$VENV_PYTHON" ]; then
    VENV_PYTHON="python3"
fi

LOG_FILE="$PROJECT_DIR/logs/server.log"
PORT=9009

mkdir -p "$PROJECT_DIR/logs"

# Read native messaging input: 4-byte LE length + JSON
# Use python to handle the binary protocol correctly
COMMAND=$(python3 -c "
import sys, json, struct
raw_len = sys.stdin.buffer.read(4)
if len(raw_len) < 4:
    print('start')
else:
    msg_len = struct.unpack('<I', raw_len)[0]
    msg = sys.stdin.buffer.read(msg_len)
    try:
        data = json.loads(msg)
        print(data.get('command', 'start'))
    except:
        print('start')
" 2>/dev/null) || COMMAND="start"

# Send native messaging response: 4-byte LE length + JSON
send_response() {
  python3 -c "
import sys, struct
msg = sys.argv[1].encode('utf-8')
sys.stdout.buffer.write(struct.pack('<I', len(msg)))
sys.stdout.buffer.write(msg)
sys.stdout.buffer.flush()
" "$1"
}

case "$COMMAND" in
  stop)
    fuser -k ${PORT}/tcp >/dev/null 2>&1
    send_response '{"ok":true,"action":"stop"}'
    ;;
  start)
    # Kill any existing process on the port first
    fuser -k ${PORT}/tcp >/dev/null 2>&1
    sleep 1
    # Start the server in the background
    cd "$PROJECT_DIR"
    nohup "$VENV_PYTHON" run_ui.py --port=${PORT} >> "$LOG_FILE" 2>&1 &
    PID=$!
    send_response "{\"ok\":true,\"action\":\"start\",\"pid\":${PID}}"
    ;;
  *)
    send_response '{"ok":false,"error":"unknown command"}'
    ;;
esac
