#!/usr/bin/env bash
#
# Script to configure Ollama for GPU usage
# This script demonstrates how to add the OLLAMA_NUM_GPU environment variable
# to the systemd configuration for Ollama service
#

set -euo pipefail

echo "=== Ollama GPU Configuration Script ==="
echo ""

# Check if nvidia-smi is available
echo "1. Checking GPU availability..."
if ! command -v nvidia-smi >/dev/null; then
    echo "ERROR: nvidia-smi not found. NVIDIA drivers may not be installed."
    exit 1
fi

echo "GPU detected:"
nvidia-smi -L
echo ""

# Check current Ollama status
echo "2. Checking current Ollama service status..."
if ! systemctl is-active ollama >/dev/null 2>&1; then
    echo "Ollama service is not running. Starting it..."
    sudo systemctl start ollama
fi

systemctl is-active ollama
echo ""

# Check current environment variables
echo "3. Checking current Ollama environment variables..."
systemctl show ollama -p Environment --no-pager | grep -E "(OLLAMA|CUDA|NVIDIA)" || echo "No GPU-related environment variables found"
echo ""

# Check if OLLAMA_NUM_GPU is already set
if systemctl show ollama -p Environment --no-pager | grep -q "OLLAMA_NUM_GPU"; then
    echo "OLLAMA_NUM_GPU is already configured in systemd."
else
    echo "OLLAMA_NUM_GPU is NOT configured. This needs to be added to enable GPU usage."
    echo ""
    echo "To configure Ollama for GPU usage, you need to add the following to the systemd configuration:"
    echo ""
    echo "1. Create or edit the systemd drop-in configuration file:"
    echo "   sudo systemctl edit ollama"
    echo ""
    echo "2. Add the following content:"
    echo "[Service]"
    echo "Environment=\"OLLAMA_NUM_GPU=999\""
    echo ""
    echo "3. Then run:"
    echo "   sudo systemctl daemon-reload"
    echo "   sudo systemctl restart ollama"
    echo ""
    echo "4. Verify the configuration:"
    echo "   systemctl show ollama -p Environment"
    echo "   ollama ps  # Should show GPU usage when models are running"
    echo "   nvidia-smi  # Should show Ollama processes using GPU"
    echo ""
fi

# Check current Ollama ps output
echo "4. Current Ollama processes:"
ollama ps
echo ""

# Check GPU usage
echo "5. Current GPU usage:"
nvidia-smi
echo ""

# Check Ollama logs for GPU detection
echo "6. Checking Ollama logs for GPU detection..."
journalctl -u ollama -n 100 --no-pager | grep -iE "(gpu|cuda|nvidia|vram)" || echo "No GPU-related logs found"
echo ""

echo "=== Configuration Check Complete ==="
echo ""
echo "If OLLAMA_NUM_GPU is not configured, follow the instructions above to enable GPU usage."
echo "After configuration, restart Ollama and check 'ollama ps' and 'nvidia-smi' to verify GPU usage."