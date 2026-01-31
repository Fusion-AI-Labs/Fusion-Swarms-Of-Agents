# Ollama GPU Configuration Guide

## Current Status

The script `configure_ollama_gpu.sh` has identified that:

1. ✅ **GPU Available**: NVIDIA GeForce RTX 4090 Laptop GPU detected
2. ❌ **OLLAMA_NUM_GPU Missing**: Not configured in systemd
3. ❌ **Ollama Using CPU**: Models running with 100% CPU, 0% GPU
4. ❌ **No GPU Processes**: nvidia-smi shows no Ollama GPU usage

## Solution

To enable GPU usage for Ollama, you need to add the `OLLAMA_NUM_GPU=999` environment variable to the systemd configuration.

### Step-by-Step Instructions

#### 1. Backup Current Configuration

```bash
# Backup the current override.conf
sudo cp /etc/systemd/system/ollama.service.d/override.conf \
     /etc/systemd/system/ollama.service.d/override.conf.backup.gpu_fix
```

#### 2. Edit Systemd Configuration

```bash
# Edit the systemd configuration
sudo systemctl edit ollama
```

#### 3. Add GPU Environment Variable

Add the following content to the editor:

```ini
[Service]
Environment="OLLAMA_NUM_GPU=999"
```

#### 4. Reload and Restart

```bash
# Reload systemd configuration
sudo systemctl daemon-reload

# Restart Ollama service
sudo systemctl restart ollama
```

#### 5. Verify Configuration

```bash
# Check environment variables
systemctl show ollama -p Environment

# Should show: OLLAMA_NUM_GPU=999
```

#### 6. Test GPU Usage

```bash
# Start a model to test GPU usage
ollama run llama3.2:latest "test gpu usage"

# In another terminal, check GPU usage
watch -n 1 "nvidia-smi"

# Check Ollama processes
watch -n 1 "ollama ps"
```

### Expected Results After Configuration

#### Before (Current State)
```
# ollama ps
NAME               ID              SIZE      PROCESSOR    CONTEXT    UNTIL
llama3.2:latest    a80c4f17acd5    2.5 GB    100% CPU     4096       About a minute from now

# nvidia-smi (no Ollama processes)
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|    0   N/A  N/A            1416      G   /usr/lib/Xorg                             4MiB |
|    0   N/A  N/A            1666      G   /usr/bin/kwin_wayland                     3MiB |
```

#### After (Expected State)
```
# ollama ps
NAME               ID              SIZE      PROCESSOR    CONTEXT    UNTIL
llama3.2:latest    a80c4f17acd5    2.5 GB    100% GPU     4096       About a minute from now

# nvidia-smi (should show Ollama process)
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|    0   N/A  N/A            1416      G   /usr/lib/Xorg                             4MiB |
|    0   N/A  N/A            1666      G   /usr/bin/kwin_wayland                     3MiB |
|    0   N/A  N/A          365335      C   ...ollama...                          2048MiB |
```

### Troubleshooting

#### If GPU still not working after configuration:

1. **Check logs**:
   ```bash
   journalctl -u ollama -n 100 --no-pager | grep -iE "(gpu|cuda|nvidia|vram)"
   ```

2. **Check CUDA availability**:
   ```bash
   nvcc --version
   ```

3. **Check Ollama can detect GPU**:
   ```bash
   OLLAMA_NUM_GPU=999 ollama serve
   # Then check logs for GPU detection
   ```

4. **Check permissions**:
   ```bash
   # Ensure the ollama user can access GPU devices
   sudo usermod -aG video ollama
   sudo systemctl restart ollama
   ```

### Alternative Approach: Manual Testing

If you can't modify systemd, you can test GPU usage manually:

```bash
# Stop current Ollama service
sudo systemctl stop ollama

# Start Ollama with GPU environment variable
OLLAMA_NUM_GPU=999 ollama serve

# In another terminal, test a model
ollama run llama3.2:latest "test"

# Check GPU usage
watch -n 1 "nvidia-smi"
```

### Final Configuration File

The final `/etc/systemd/system/ollama.service.d/override.conf` should contain:

```ini
[Service]
Environment="OLLAMA_MODELS=/home/blackarch/LLM_MODELS_DATABASE/OLLAMA_PROVIDER/models"
Environment="OLLAMA_LIBRARY_PATH=/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin"
Environment="LD_LIBRARY_PATH=/opt/cuda/lib64:/usr/lib:/mnt/ai_models/0_1_LLM_Models_Database/OLLAMA_PROVIDER/bin"
Environment="OLLAMA_DEBUG=2"
Environment="OLLAMA_SCHED_SPREAD=true"
Environment="OLLAMA_NUM_GPU=999"
```

## Summary

The key issue is that `OLLAMA_NUM_GPU=999` is missing from the systemd configuration. Once added and the service restarted, Ollama should automatically detect and use the available GPU for inference, significantly improving performance and reducing CPU load.