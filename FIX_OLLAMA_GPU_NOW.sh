#!/usr/bin/env bash
#
# CRITICAL FIX: Enable Ollama GPU Acceleration
# This script fixes the Ollama GPU configuration issue
# Run this with sudo to resolve slow/stuck responses
#

set -euo pipefail

echo "=========================================="
echo "CRITICAL FIX: Ollama GPU Configuration"
echo "=========================================="
echo ""

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo "❌ ERROR: This script must be run with sudo"
    echo ""
    echo "Please run: sudo ./FIX_OLLAMA_GPU_NOW.sh"
    echo ""
    exit 1
fi

echo "✅ Running as root - proceeding with fix"
echo ""

# Step 1: Stop Ollama service
echo "Step 1/5: Stopping Ollama service..."
if systemctl is-active ollama >/dev/null 2>&1; then
    systemctl stop ollama
    echo "✅ Ollama service stopped"
else
    echo "ℹ️  Ollama service not running"
fi
echo ""

# Step 2: Backup current configuration
echo "Step 2/5: Backing up current configuration..."
BACKUP_FILE="/etc/systemd/system/ollama.service.d/override.conf.backup.$(date +%Y%m%d_%H%M%S)"
if [ -f "/etc/systemd/system/ollama.service.d/override.conf" ]; then
    cp "/etc/systemd/system/ollama.service.d/override.conf" "$BACKUP_FILE"
    echo "✅ Backup created: $BACKUP_FILE"
else
    echo "ℹ️  No existing override.conf to backup"
fi
echo ""

# Step 3: Add GPU environment variable
echo "Step 3/5: Adding OLLAMA_NUM_GPU=999 to configuration..."

# Check if the line already exists
if grep -q "OLLAMA_NUM_GPU" "/etc/systemd/system/ollama.service.d/override.conf" 2>/dev/null; then
    echo "ℹ️  OLLAMA_NUM_GPU already exists in configuration"
else
    # Add the GPU environment variable
    echo "Environment=\"OLLAMA_NUM_GPU=999\"" >> "/etc/systemd/system/ollama.service.d/override.conf"
    echo "✅ Added OLLAMA_NUM_GPU=999 to configuration"
fi
echo ""

# Step 4: Reload systemd
echo "Step 4/5: Reloading systemd configuration..."
systemctl daemon-reload
echo "✅ Systemd configuration reloaded"
echo ""

# Step 5: Start Ollama service
echo "Step 5/5: Starting Ollama service..."
systemctl start ollama
echo "✅ Ollama service started"
echo ""

echo "=========================================="
echo "✅ FIX COMPLETE: Ollama GPU Configuration"
echo "=========================================="
echo ""

echo "Verifying the fix..."
echo ""

# Verify environment variable
echo "1. Checking environment variables:"
if systemctl show ollama -p Environment --no-pager | grep -q "OLLAMA_NUM_GPU=999"; then
    echo "✅ OLLAMA_NUM_GPU=999 is configured"
else
    echo "❌ OLLAMA_NUM_GPU=999 NOT found in configuration"
fi
echo ""

# Check service status
echo "2. Checking Ollama service status:"
if systemctl is-active ollama >/dev/null 2>&1; then
    echo "✅ Ollama service is active"
else
    echo "❌ Ollama service is NOT active"
fi
echo ""

echo "=========================================="
echo "NEXT STEPS: Verify GPU Usage"
echo "=========================================="
echo ""
echo "Run these commands to verify GPU is working:"
echo ""
echo "1. ollama ps"
echo "   Should show 'GPU' instead of 'CPU' when models run"
echo ""
echo "2. nvidia-smi"
echo "   Should show Ollama processes using GPU memory"
echo ""
echo "3. Test a model:"
echo "   ollama run llama3.2:latest 'test gpu acceleration'"
echo ""
echo "=========================================="
echo "EXPECTED RESULTS"
echo "=========================================="
echo ""
echo "BEFORE FIX:"
echo "  ollama ps → 100% CPU usage"
echo "  nvidia-smi → No Ollama processes"
echo "  Response → Slow/stuck"
echo ""
echo "AFTER FIX:"
echo "  ollama ps → 100% GPU usage"
echo "  nvidia-smi → Ollama using VRAM"
echo "  Response → Fast and responsive"
echo ""
echo "=========================================="
echo "FIX COMPLETE - Please verify GPU usage!"
echo "=========================================="
