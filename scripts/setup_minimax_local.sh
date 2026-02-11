#!/bin/bash
# Setup MiniMax-M2.1 for Local Inference
# ============================================================
# This script sets up MiniMax-M2.1 for local deployment using
# vLLM or SGLang for maximum performance.
#
# Hardware Requirements:
# - Minimum: 4x A100 80GB or 8x H100 80GB for full precision
# - Alternative: 2x RTX 4090 24GB with quantization (Q4)
# - CPU: 32+ cores recommended
# - RAM: 512GB+ recommended
#
# Usage:
#   chmod +x scripts/setup_minimax_local.sh
#   ./scripts/setup_minimax_local.sh [vllm|sglang]
# ============================================================

set -e

METHOD="${1:-vllm}"
MODEL_ID="MiniMaxAI/MiniMax-M2.1"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  MiniMax-M2.1 Local Deployment Setup${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

# Check for GPU
if ! command -v nvidia-smi &> /dev/null; then
    echo -e "${RED}ERROR: nvidia-smi not found. NVIDIA GPU required.${NC}"
    exit 1
fi

echo -e "${GREEN}GPU detected:${NC}"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo ""

# Function to setup with vLLM
setup_vllm() {
    echo -e "${YELLOW}Setting up MiniMax-M2.1 with vLLM...${NC}"
    
    # Install vLLM if not present
    if ! python -c "import vllm" 2>/dev/null; then
        echo -e "${BLUE}Installing vLLM...${NC}"
        pip install vllm
    fi
    
    # Detect number of GPUs
    NUM_GPUS=$(nvidia-smi -L | wc -l)
    echo -e "${GREEN}Detected ${NUM_GPUS} GPU(s)${NC}"
    
    # Calculate tensor parallelism
    TP_SIZE=$NUM_GPUS
    if [ "$NUM_GPUS" -gt 8 ]; then
        TP_SIZE=8
    fi
    
    echo -e "${BLUE}Starting vLLM server with tensor-parallelism=${TP_SIZE}...${NC}"
    echo -e "${YELLOW}Recommended parameters: temperature=1.0, top_p=0.95, top_k=40${NC}"
    
    # Start vLLM server
    python -m vllm.entrypoints.openai.api_server \
        --model "${MODEL_ID}" \
        --tensor-parallel-size "${TP_SIZE}" \
        --max-model-len 100000 \
        --dtype auto \
        --api-key "${MINIMAX_LOCAL_API_KEY:-minimax-local-key}"
}

# Function to setup with SGLang
setup_sglang() {
    echo -e "${YELLOW}Setting up MiniMax-M2.1 with SGLang...${NC}"
    
    # Install SGLang if not present
    if ! python -c "import sglang" 2>/dev/null; then
        echo -e "${BLUE}Installing SGLang...${NC}"
        pip install sglang[all]
    fi
    
    # Detect number of GPUs
    NUM_GPUS=$(nvidia-smi -L | wc -l)
    echo -e "${GREEN}Detected ${NUM_GPUS} GPU(s)${NC}"
    
    echo -e "${BLUE}Starting SGLang server...${NC}"
    echo -e "${YELLOW}Recommended parameters: temperature=1.0, top_p=0.95, top_k=40${NC}"
    
    # Start SGLang server
    python -m sglang.launch_server \
        --model-path "${MODEL_ID}" \
        --tp "${NUM_GPUS}" \
        --max-model-len 100000
}

# Function to setup with HuggingFace Transformers (fallback)
setup_transformers() {
    echo -e "${YELLOW}Setting up MiniMax-M2.1 with HuggingFace Transformers...${NC}"
    echo -e "${RED}WARNING: This method is slower but works with less VRAM${NC}"
    
    pip install transformers accelerate
    
    cat > /tmp/minimax_transformers_server.py << 'EOF'
import os
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from flask import Flask, request, jsonify

app = Flask(__name__)

model_id = "MiniMaxAI/MiniMax-M2.1"
print(f"Loading {model_id}...")

tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    torch_dtype=torch.bfloat16,
    device_map="auto",
    trust_remote_code=True
)
print("Model loaded!")

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    data = request.json
    messages = data.get('messages', [])
    temperature = data.get('temperature', 1.0)
    top_p = data.get('top_p', 0.95)
    max_tokens = data.get('max_tokens', 4096)
    
    # Format messages for MiniMax
    prompt = tokenizer.apply_chat_template(messages, tokenize=False)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    
    outputs = model.generate(
        **inputs,
        max_new_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
        do_sample=True
    )
    
    response_text = tokenizer.decode(outputs[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
    
    return jsonify({
        "choices": [{"message": {"content": response_text}}]
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
EOF
    
    echo -e "${GREEN}Starting Transformers server on port 8000...${NC}"
    python /tmp/minimax_transformers_server.py
}

# Function to create Docker Compose setup
setup_docker() {
    echo -e "${YELLOW}Creating Docker Compose setup for MiniMax-M2.1...${NC}"
    
    mkdir -p /tmp/minimax-docker
    cat > /tmp/minimax-docker/docker-compose.yml << 'EOF'
version: '3.8'

services:
  minimax-vllm:
    image: vllm/vllm-openai:latest
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
      - HUGGING_FACE_HUB_TOKEN=${HF_TOKEN}
    volumes:
      - ~/.cache/huggingface:/root/.cache/huggingface
    ports:
      - "8000:8000"
    command: >
      --model MiniMaxAI/MiniMax-M2.1
      --tensor-parallel-size 4
      --max-model-len 100000
      --dtype auto
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 4
              capabilities: [gpu]
EOF
    
    cat > /tmp/minimax-docker/.env << 'EOF'
HF_TOKEN=your_huggingface_token_here
EOF
    
    echo -e "${GREEN}Docker Compose files created in /tmp/minimax-docker/${NC}"
    echo -e "${YELLOW}To run:${NC}"
    echo -e "  cd /tmp/minimax-docker/"
    echo -e "  # Add your HF token to .env"
    echo -e "  docker-compose up -d"
}

# Main execution
case "$METHOD" in
    vllm|vLLM|VLLM)
        setup_vllm
        ;;
    sglang|SGLang|sgLang)
        setup_sglang
        ;;
    transformers|hf|huggingface)
        setup_transformers
        ;;
    docker|compose)
        setup_docker
        ;;
    *)
        echo -e "${RED}Unknown method: $METHOD${NC}"
        echo "Usage: $0 [vllm|sglang|transformers|docker]"
        echo ""
        echo "Methods:"
        echo "  vllm         - Recommended. Fast, efficient inference (default)"
        echo "  sglang       - Alternative. High throughput serving"
        echo "  transformers - Fallback. Works with less VRAM but slower"
        echo "  docker       - Create Docker Compose files for deployment"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}  MiniMax-M2.1 is ready!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo "Configuration for Fusion Swarms:"
echo "  Provider: minimax_local"
echo "  API Base: http://localhost:8000/v1"
echo "  Model: MiniMax-M2.1"
echo ""
echo "Recommended parameters (from MiniMax):"
echo "  temperature: 1.0"
echo "  top_p: 0.95"
echo "  top_k: 40"
echo ""
echo "Add to your .env file:"
echo "  MINIMAX_LOCAL_API_KEY=your-key-here"
