#!/bin/bash
# Native messaging host for starting/stopping the Fusion Swarms server
# Called by the browser extension via native messaging protocol
# Protocol: 4-byte little-endian length prefix + JSON payload on stdin/stdout

PROJECT_DIR="/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents"
# Use the pyenv python that has all dependencies installed
# The venv python is a broken symlink; the actual working python is from pyenv
VENV_PYTHON="/home/blackarch/.pyenv/versions/3.12.8/bin/python"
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
