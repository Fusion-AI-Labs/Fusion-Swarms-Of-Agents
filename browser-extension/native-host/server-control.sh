#!/bin/bash
# Native messaging host for starting the Fusion Swarms server
# Called by the browser extension when the server is offline

PROJECT_DIR="/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents"
VENV_PYTHON="$PROJECT_DIR/venv/bin/python"
LOG_FILE="$PROJECT_DIR/logs/server.log"

mkdir -p "$PROJECT_DIR/logs"

# Start the server in the background
cd "$PROJECT_DIR"
nohup "$VENV_PYTHON" run_ui.py >> "$LOG_FILE" 2>&1 &

# Send JSON response back to the extension (native messaging protocol: 4-byte length prefix + JSON)
RESPONSE='{"ok":true,"pid":'$!'}'
LENGTH=${#RESPONSE}
printf "$(printf '\\x%02x\\x%02x\\x%02x\\x%02x' $((LENGTH & 0xFF)) $(((LENGTH >> 8) & 0xFF)) $(((LENGTH >> 16) & 0xFF)) $(((LENGTH >> 24) & 0xFF)))"
printf "%s" "$RESPONSE"
