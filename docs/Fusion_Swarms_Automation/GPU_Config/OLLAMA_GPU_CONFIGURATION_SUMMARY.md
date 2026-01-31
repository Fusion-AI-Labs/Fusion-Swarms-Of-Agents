# Ollama GPU Configuration - Current Status and Solution

## Executive Summary

**Problem**: Ollama is currently using 100% CPU instead of the available NVIDIA RTX 4090 GPU for model inference.

**Root Cause**: The `OLLAMA_NUM_GPU=999` environment variable is missing from the systemd configuration.

**Solution**: Add the environment variable to the systemd configuration and restart the service.

## Current Configuration Analysis

### Hardware Status
- ✅ **GPU Available**: NVIDIA GeForce RTX 4090 Laptop GPU (detected)
- ✅ **CUDA Installed**: CUDA Version 13.1 (from nvidia-smi)
- ✅ **NVIDIA Drivers**: Version 590.48.01 (working)

### Ollama Status
- ✅ **Service Running**: Ollama service is active
- ❌ **GPU Usage**: 0% (all models using CPU)
- ❌ **VRAM Usage**: 0 B (confirmed in logs)
- ❌ **OLLAMA_NUM_GPU**: Not configured

### Current Systemd Configuration
```
Environment=OLLAMA_MODELS=/home/blackarch/LLM_MODELS_DATABASE/OLLAMA_PROVIDER/models
Environment=OLLAMA_LIBRARY_PATH=/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin
Environment=LD_LIBRARY_PATH=/opt/cuda/lib64:/usr/lib:/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin
Environment=OLLAMA_DEBUG=2
Environment=OLLAMA_SCHED_SPREAD=true
```

**Missing**: `Environment="OLLAMA_NUM_GPU=999"`

## Evidence from Logs

### Current Behavior (CPU-only)
```
# From journalctl -u ollama
runner.vram="0 B" runner.parallel=1 runner.pid=365335

# From ollama ps
llama3.2:latest    a80c4f17acd5    2.5 GB    100% CPU     4096

# From nvidia-smi
No Ollama processes listed
```

### Expected Behavior (GPU-enabled)
```
# Should show in logs
runner.vram="2048 MiB" (or similar non-zero value)

# Should show in ollama ps
llama3.2:latest    a80c4f17acd5    2.5 GB    100% GPU     4096

# Should show in nvidia-smi
PID 365335: ...ollama... using 2048MiB
```

## Step-by-Step Fix

### Method 1: Systemd Configuration (Recommended)

```bash
# 1. Backup current configuration
sudo cp /etc/systemd/system/ollama.service.d/override.conf \
     /etc/systemd/system/ollama.service.d/override.conf.backup.gpu_fix

# 2. Edit systemd configuration
sudo systemctl edit ollama

# 3. Add this content:
[Service]
Environment="OLLAMA_NUM_GPU=999"

# 4. Reload and restart
sudo systemctl daemon-reload
sudo systemctl restart ollama

# 5. Verify
systemctl show ollama -p Environment
grep OLLAMA_NUM_GPU
```

### Method 2: Manual Testing (No Sudo Required)

```bash
# Run the manual test script
./test_ollama_gpu_manual.sh

# This will:
# 1. Start Ollama with OLLAMA_NUM_GPU=999
# 2. Test a model inference
# 3. Check GPU usage
# 4. Clean up and restore original service
```

## Expected Results After Fix

### Performance Improvement
- **CPU Usage**: Should decrease significantly
- **GPU Usage**: Should show active Ollama processes
- **Inference Speed**: Should be faster (GPU-accelerated)
- **Power Efficiency**: Better for laptop usage

### Verification Commands

```bash
# Check environment variables
systemctl show ollama -p Environment

# Check running processes
ollama ps

# Check GPU usage
nvidia-smi

# Check logs for VRAM usage
journalctl -u ollama -n 20 --no-pager | grep vram
```

## Troubleshooting

### If GPU still not working after configuration:

1. **Check CUDA toolkit**:
   ```bash
   nvcc --version
   ```

2. **Check permissions**:
   ```bash
   sudo usermod -aG video ollama
   sudo systemctl restart ollama
   ```

3. **Check device access**:
   ```bash
   ls -l /dev/nvidia*
   ```

4. **Check Ollama logs**:
   ```bash
   journalctl -u ollama -n 100 --no-pager | grep -iE "(gpu|cuda|error)"
   ```

## Files Created

1. **configure_ollama_gpu.sh** - Diagnostic script
2. **test_ollama_gpu_manual.sh** - Manual testing script
3. **ollama_gpu_config_guide.md** - Detailed guide
4. **OLLAMA_GPU_CONFIGURATION_SUMMARY.md** - This summary

## Next Steps

1. ✅ **Run diagnostic**: `./configure_ollama_gpu.sh` (already done)
2. ⏳ **Apply fix**: Add `OLLAMA_NUM_GPU=999` to systemd
3. ⏳ **Restart service**: `sudo systemctl restart ollama`
4. ⏳ **Verify**: Check `ollama ps` and `nvidia-smi`
5. ⏳ **Test performance**: Run model inferences and compare

## Technical Details

### Why OLLAMA_NUM_GPU=999?
- `999` means "use all available GPUs"
- Ollama will automatically detect and use the RTX 4090
- This is the standard way to enable GPU acceleration

### Why Systemd Configuration?
- Ollama runs as a system service
- Environment variables must be set in the service configuration
- Systemd drop-in files are the proper way to extend configurations

### Why Not Working Currently?
- Without the environment variable, Ollama defaults to CPU-only mode
- The CUDA libraries are available but not being utilized
- All inference is happening on CPU cores instead of GPU

## Conclusion

The fix is straightforward: add one environment variable to the systemd configuration. This will enable GPU acceleration for all Ollama model inferences, significantly improving performance and reducing CPU load.

**Time to implement**: ~2 minutes
**Expected impact**: Major performance improvement
**Risk level**: Low (backed up configuration)

Once implemented, monitor the system to ensure:
- GPU usage increases during inference
- CPU usage decreases
- No error messages in logs
- Models run faster and more efficiently