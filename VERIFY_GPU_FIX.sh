#!/usr/bin/env bash
#
# Verify Ollama GPU Fix
# Run this AFTER running FIX_OLLAMA_GPU_NOW.sh with sudo
#

set -euo pipefail

echo "=========================================="
echo "VERIFY: Ollama GPU Configuration Fix"
echo "=========================================="
echo ""

# Check environment variables
echo "1. Checking Ollama environment variables..."
if systemctl show ollama -p Environment --no-pager | grep -q "OLLAMA_NUM_GPU=999"; then
    echo "✅ OLLAMA_NUM_GPU=999 is configured"
    systemctl show ollama -p Environment --no-pager | grep OLLAMA_NUM_GPU
else
    echo "❌ OLLAMA_NUM_GPU=999 NOT found"
    echo "Run: sudo ./FIX_OLLAMA_GPU_NOW.sh"
fi
echo ""

# Check service status
echo "2. Checking Ollama service status..."
if systemctl is-active ollama >/dev/null 2>&1; then
    echo "✅ Ollama service is active"
else
    echo "❌ Ollama service is NOT active"
    echo "Try: sudo systemctl start ollama"
fi
echo ""

# Check current Ollama processes
echo "3. Current Ollama processes:"
ollama ps
echo ""

# Check GPU usage
echo "4. Current GPU usage:"
nvidia-smi
echo ""

# Test with a quick model run
echo "5. Testing model inference..."
echo "Running: ollama run llama3.2:latest 'test'"
echo ""

# Run a quick test
timeout 15 ollama run llama3.2:latest "test" || echo "Test timed out or failed"
echo ""

# Check GPU usage again
echo "6. GPU usage after test:"
nvidia-smi
echo ""

# Check Ollama processes again
echo "7. Ollama processes after test:"
ollama ps
echo ""

echo "=========================================="
echo "VERIFICATION RESULTS"
echo "=========================================="
echo ""

# Check if GPU is being used
if ollama ps | grep -q "GPU"; then
    echo "✅ SUCCESS: Ollama is using GPU!"
    echo "✅ Fix is working - responses should be fast now"
else
    echo "⚠️  WARNING: Ollama still showing CPU usage"
    echo "Check if OLLAMA_NUM_GPU=999 was added correctly"
fi
echo ""

echo "=========================================="
echo "TROUBLESHOOTING"
echo "=========================================="
echo ""

if ollama ps | grep -q "CPU"; then
    echo "If still using CPU, try:"
    echo ""
    echo "1. Check configuration:"
    echo "   systemctl show ollama -p Environment"
    echo ""
    echo "2. Restart service:"
    echo "   sudo systemctl restart ollama"
    echo ""
    echo "3. Check logs:"
    echo "   journalctl -u ollama -n 50 --no-pager"
    echo ""
else
    echo "✅ GPU configuration appears to be working!"
    echo "✅ Chat responses should now be fast and responsive"
fi

echo ""
echo "=========================================="
echo "VERIFICATION COMPLETE"
echo "=========================================="
