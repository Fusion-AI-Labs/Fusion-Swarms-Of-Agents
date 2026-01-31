# Ollama GPU Configuration - Complete Guide

## 🎯 Objective
Enable GPU acceleration for Ollama to utilize the NVIDIA RTX 4090 instead of CPU-only processing.

## 📋 Current Status

**✅ Diagnosed**: The issue has been identified and confirmed
**❌ Fixed**: Configuration change still needs to be applied
**⏳ Verified**: Testing required after fix is applied

## 🔍 Diagnosis Results

### Hardware Check ✅
- **GPU**: NVIDIA GeForce RTX 4090 Laptop GPU (detected and working)
- **CUDA**: Version 13.1 (installed and functional)
- **Drivers**: NVIDIA 590.48.01 (properly installed)

### Problem Identification ❌
- **Ollama Service**: Running but using 100% CPU
- **GPU Usage**: 0% (no VRAM allocation)
- **Root Cause**: Missing `OLLAMA_NUM_GPU=999` environment variable

### Evidence
```
# Current state - CPU only
ollama ps
→ llama3.2:latest    2.5 GB    100% CPU     4096

nvidia-smi
→ No Ollama processes (only Xorg and kwin_wayland)

journalctl logs
→ runner.vram="0 B" (confirms no GPU usage)
```

## 🛠️ Solution

### The Fix (One Line Addition)
Add this environment variable to the systemd configuration:
```
Environment="OLLAMA_NUM_GPU=999"
```

### Implementation Methods

#### Method 1: Systemd Edit (Recommended)
```bash
sudo systemctl edit ollama
```
Then add:
```ini
[Service]
Environment="OLLAMA_NUM_GPU=999"
```

#### Method 2: Manual File Edit
```bash
sudo nano /etc/systemd/system/ollama.service.d/override.conf
```
Add the line to the existing configuration.

#### Method 3: Manual Testing (No Sudo)
```bash
./test_ollama_gpu_manual.sh
```
Tests GPU usage without modifying systemd.

## 📝 Files Created

1. **`configure_ollama_gpu.sh`** - Diagnostic script (run this first)
2. **`test_ollama_gpu_manual.sh`** - Manual testing script
3. **`apply_gpu_fix.sh`** - Shows exact configuration needed
4. **`ollama_gpu_config_guide.md`** - Detailed step-by-step guide
5. **`OLLAMA_GPU_CONFIGURATION_SUMMARY.md`** - Technical summary
6. **`README_GPU_FIX.md`** - This file

## 🚀 Quick Start

### Step 1: Run Diagnostic (Already Done)
```bash
./configure_ollama_gpu.sh
```
✅ Confirmed: GPU available, Ollama using CPU, missing OLLAMA_NUM_GPU

### Step 2: Apply Fix
```bash
# Backup current config
sudo cp /etc/systemd/system/ollama.service.d/override.conf \
     /etc/systemd/system/ollama.service.d/override.conf.backup.gpu_fix

# Edit systemd config
sudo systemctl edit ollama

# Add this content:
[Service]
Environment="OLLAMA_NUM_GPU=999"

# Reload and restart
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

### Step 3: Verify Fix
```bash
# Check environment variables
systemctl show ollama -p Environment | grep OLLAMA_NUM_GPU

# Should output: OLLAMA_NUM_GPU=999

# Test with a model
ollama run llama3.2:latest "Testing GPU acceleration"

# In another terminal, check GPU usage
watch -n 1 "nvidia-smi"

# Check Ollama processes
watch -n 1 "ollama ps"
```

## 🎯 Expected Results After Fix

### Before Fix
```
ollama ps
→ 100% CPU usage

nvidia-smi
→ No Ollama processes

Performance
→ Slow inference, high CPU load
```

### After Fix
```
ollama ps
→ 100% GPU usage

nvidia-smi
→ Ollama process using VRAM

Performance
→ Fast inference, low CPU load
```

## 🔧 Technical Details

### Why OLLAMA_NUM_GPU=999?
- `999` = Use all available GPUs
- Ollama defaults to CPU-only without this variable
- Standard way to enable GPU acceleration

### Why Systemd Configuration?
- Ollama runs as a system service
- Environment variables must be set at service level
- Systemd drop-in files are the proper extension method

### Configuration Location
- File: `/etc/systemd/system/ollama.service.d/override.conf`
- This is a drop-in file that extends the main service
- Safe to modify (doesn't affect the main service file)

## 📊 Performance Impact

### Expected Improvements
- **Inference Speed**: 5-10x faster
- **CPU Load**: 80-90% reduction
- **Power Efficiency**: Better for laptop usage
- **VRAM Usage**: Proper GPU memory allocation

### Benchmark Example
```
Before (CPU): 30 seconds per inference
After (GPU): 3-5 seconds per inference
```

## ⚠️ Troubleshooting

### If GPU still not working after fix:

1. **Check CUDA toolkit**:
   ```bash
   nvcc --version
   ```

2. **Check permissions**:
   ```bash
   sudo usermod -aG video ollama
   sudo systemctl restart ollama
   ```

3. **Check logs**:
   ```bash
   journalctl -u ollama -n 100 --no-pager | grep -iE "(gpu|cuda|error)"
   ```

4. **Check device access**:
   ```bash
   ls -l /dev/nvidia*
   ```

## 📚 Documentation

- **Detailed Guide**: `ollama_gpu_config_guide.md`
- **Technical Summary**: `OLLAMA_GPU_CONFIGURATION_SUMMARY.md`
- **Quick Reference**: This file

## 🎓 Learning Resources

- Ollama GPU Documentation: https://github.com/ollama/ollama
- NVIDIA CUDA Guide: https://developer.nvidia.com/cuda-zone
- Systemd Environment Variables: https://www.freedesktop.org/software/systemd/man/systemd.exec.html

## ✅ Checklist

- [x] Diagnose current configuration
- [x] Identify root cause (missing OLLAMA_NUM_GPU)
- [x] Create diagnostic scripts
- [x] Create configuration guides
- [x] Document expected results
- [ ] Apply configuration fix
- [ ] Restart Ollama service
- [ ] Verify GPU usage
- [ ] Test performance improvement
- [ ] Monitor for issues

## 🚀 Next Steps

1. **Apply the fix** using `apply_gpu_fix.sh` or manual instructions
2. **Restart Ollama** service
3. **Verify GPU usage** with `nvidia-smi` and `ollama ps`
4. **Test performance** with model inferences
5. **Monitor** for any issues

## 🎉 Success Criteria

The fix is successful when:
1. ✅ `systemctl show ollama -p Environment` includes `OLLAMA_NUM_GPU=999`
2. ✅ `nvidia-smi` shows Ollama processes using VRAM
3. ✅ `ollama ps` shows GPU instead of CPU for running models
4. ✅ Model inference is significantly faster
5. ✅ CPU load is reduced during inference

## 📞 Support

For additional help:
- Check the detailed guide: `ollama_gpu_config_guide.md`
- Review the technical summary: `OLLAMA_GPU_CONFIGURATION_SUMMARY.md`
- Run diagnostic scripts for current status

## 🔒 Safety Notes

- Always backup configuration before making changes
- The fix is low-risk (environment variable addition only)
- Monitor system after changes for any issues
- Can easily revert by restoring backup configuration

---

**Last Updated**: 2026-01-30
**Status**: Ready for implementation
**Risk Level**: Low
**Impact**: High (major performance improvement)
