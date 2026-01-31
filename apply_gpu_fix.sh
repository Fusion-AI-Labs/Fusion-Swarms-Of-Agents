#!/usr/bin/env bash
#
# Apply GPU Fix for Ollama
# This script demonstrates the exact configuration change needed
# Note: Requires sudo privileges to modify systemd configuration
#

set -euo pipefail

echo "=== Ollama GPU Fix Application Script ==="
echo ""

# Check if we have sudo privileges
if [ "$(id -u)" -ne 0 ]; then
    echo "This script requires sudo privileges to modify systemd configuration."
    echo "Please run with sudo or follow the manual instructions."
    echo ""
fi

echo "1. Creating backup of current configuration..."
BACKUP_FILE="/etc/systemd/system/ollama.service.d/override.conf.backup.$(date +%Y%m%d_%H%M%S)"
echo "Backup location: $BACKUP_FILE"

# Show what would be backed up
if [ -f "/etc/systemd/system/ollama.service.d/override.conf" ]; then
    echo "Current configuration:"
    cat "/etc/systemd/system/ollama.service.d/override.conf"
    echo ""
else
    echo "No existing override.conf found"
fi

echo ""
echo "2. This is the configuration change needed:"
echo ""
echo "ADD THIS LINE to /etc/systemd/system/ollama.service.d/override.conf:"
echo "Environment=\"OLLAMA_NUM_GPU=999\""
echo ""

echo "3. The complete configuration should look like:"
echo ""
cat << 'EOF'
[Service]
Environment="OLLAMA_MODELS=/home/blackarch/LLM_MODELS_DATABASE/OLLAMA_PROVIDER/models"
Environment="OLLAMA_LIBRARY_PATH=/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin"
Environment="LD_LIBRARY_PATH=/opt/cuda/lib64:/usr/lib:/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin"
Environment="OLLAMA_DEBUG=2"
Environment="OLLAMA_SCHED_SPREAD=true"
Environment="OLLAMA_NUM_GPU=999"
EOF

echo ""
echo "4. After adding the line, run these commands:"
echo ""
echo "sudo systemctl daemon-reload"
echo "sudo systemctl restart ollama"
echo ""

echo "5. Then verify with:"
echo ""
echo "systemctl show ollama -p Environment | grep OLLAMA_NUM_GPU"
echo "ollama ps  # Should show GPU instead of CPU when models are running"
echo "nvidia-smi  # Should show Ollama processes using GPU"
echo ""

echo "=== Configuration Instructions Complete ==="
echo ""
echo "The exact change needed is to add one line:"
echo "Environment=\"OLLAMA_NUM_GPU=999\""
echo ""
echo "This can be done by:"
echo "1. sudo systemctl edit ollama"
echo "2. Paste: Environment=\"OLLAMA_NUM_GPU=999\""
echo "3. Save and exit"
echo "4. sudo systemctl daemon-reload"
echo "5. sudo systemctl restart ollama"
echo ""
echo "For detailed instructions, see ollama_gpu_config_guide.md"
