#!/bin/bash
# Live agent activity monitor

echo "======================================================================"
echo "  🔴 LIVE FUSION SWARM MONITOR - Press Ctrl+C to stop"
echo "======================================================================"
echo ""

tail -f logs/server.log | while read line; do
    # Filter for interesting events
    if echo "$line" | grep -qE "AGENT|Tool|ERROR|code_execution|response|god_model"; then
        timestamp=$(date +"%H:%M:%S")

        if echo "$line" | grep -q "ERROR"; then
            echo -e "\033[91m[$timestamp] ❌ $line\033[0m"
        elif echo "$line" | grep -q "code_execution"; then
            echo -e "\033[94m[$timestamp] 🔧 TOOL: $line\033[0m"
        elif echo "$line" | grep -q "response"; then
            echo -e "\033[92m[$timestamp] 💬 RESPONSE: $line\033[0m"
        else
            echo -e "\033[90m[$timestamp] $line\033[0m"
        fi
    fi
done
