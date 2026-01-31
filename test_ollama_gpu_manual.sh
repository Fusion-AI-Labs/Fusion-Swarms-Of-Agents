#!/usr/bin/env bash
#
# Manual GPU Testing Script for Ollama
# This script tests Ollama GPU usage without modifying systemd
#

set -euo pipefail

echo "=== Manual Ollama GPU Testing ==="
echo ""

# Check if we can stop the current service
echo "1. Checking current Ollama status..."
if systemctl is-active ollama >/dev/null 2>&1; then
    echo "Ollama service is running. We'll need to stop it for manual testing."
    echo "Note: This requires sudo privileges."
else
    echo "Ollama service is not running. We can proceed with manual testing."
fi

echo ""
echo "2. Testing GPU detection with environment variable..."
echo ""

# Test if we can run Ollama with GPU environment variable
echo "Starting Ollama with OLLAMA_NUM_GPU=999..."
echo "Command: OLLAMA_NUM_GPU=999 ollama serve"
echo ""

# Start Ollama in background with GPU enabled
OLLAMA_NUM_GPU=999 ollama serve &
OLLAMA_PID=$!
echo "Ollama started with PID: $OLLAMA_PID"
echo ""

# Wait a bit for Ollama to start
sleep 3

# Check if Ollama is running
echo "3. Checking if Ollama started successfully..."
if ps -p $OLLAMA_PID > /dev/null; then
    echo "✅ Ollama is running with PID $OLLAMA_PID"
else
    echo "❌ Failed to start Ollama"
    exit 1
fi

echo ""
echo "4. Testing model inference..."
echo ""

# Test a simple inference
echo "Running test inference..."
timeout 30 ollama run llama3.2:latest "Test GPU usage with this simple prompt" || true

echo ""
echo "5. Checking GPU usage during inference..."
echo ""

# Check GPU usage
echo "GPU usage (should show Ollama process if GPU is working):"
nvidia-smi
echo ""

# Check Ollama processes
echo "Ollama processes:"
ollama ps
echo ""

# Check logs for GPU detection
echo "6. Checking Ollama logs for GPU detection..."
echo ""

# Get Ollama logs
OLLAMA_LOG=$(journalctl -u ollama -n 50 --no-pager 2>/dev/null || echo "No systemd logs available")
echo "$OLLAMA_LOG" | grep -iE "(gpu|cuda|nvidia|vram)" || echo "No GPU-related logs found in recent entries"

echo ""
echo "7. Cleaning up..."
echo ""

# Stop the manual Ollama instance
kill $OLLAMA_PID 2>/dev/null || true
sleep 2

# Restart the original service if it was running
if systemctl is-active ollama >/dev/null 2>&1; then
    echo "Original Ollama service is still running"
else
    echo "Restarting original Ollama service..."
    sudo systemctl restart ollama 2>/dev/null || echo "Could not restart service (sudo required)"
fi

echo ""
echo "=== Test Complete ==="
echo ""
echo "Results:"
echo "- If GPU was used: nvidia-smi should have shown an Ollama process"
echo "- If GPU was used: ollama ps should show 'GPU' instead of 'CPU'"
echo "- If GPU was used: logs should mention VRAM usage > 0"
echo ""
echo "Next steps:"
echo "1. If GPU worked: Add OLLAMA_NUM_GPU=999 to systemd configuration"
echo "2. If GPU didn't work: Check CUDA installation and permissions"
echo "3. For permanent fix: Follow the guide in ollama_gpu_config_guide.md"