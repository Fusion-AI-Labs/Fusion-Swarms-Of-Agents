#!/bin/bash

# Kill Fusion Swarms Of Agents UI
echo "Killing Fusion Swarms Of Agents UI..."
pkill -f "python.*run_ui.py"
pkill -f "python3.*run_ui.py"

# Kill Ollama runners (interactive sessions)
echo "Killing interactive Ollama sessions..."
pkill -f "ollama run"

# Kill potentially stuck python processes related to the project
# Be careful not to kill system python processes
echo "Checking for other stuck python processes in this directory..."
# This finds python processes whose CWD is inside the current directory
for pid in $(pgrep python); do
    cwd=$(readlink /proc/$pid/cwd 2>/dev/null)
    if [[ "$cwd" == "$PWD"* ]]; then
        echo "Killing stuck python process $pid (CWD: $cwd)"
        kill -9 $pid
    fi
done

echo "Cleanup complete."
