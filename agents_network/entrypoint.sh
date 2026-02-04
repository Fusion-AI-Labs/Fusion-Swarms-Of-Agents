#!/bin/bash
set -e

echo "[entrypoint] Fusion Swarms Of Agents - agents_network"
echo "[entrypoint] Checking GPU..."
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>/dev/null && echo "[entrypoint] GPU OK" || echo "[entrypoint] WARNING: No GPU detected"

echo "[entrypoint] Attempting Rust binary..."
if /app/agents_network &
then
    RUST_PID=$!
    sleep 3
    if kill -0 $RUST_PID 2>/dev/null; then
        echo "[entrypoint] Rust server running (PID $RUST_PID)"
        wait $RUST_PID
    else
        echo "[entrypoint] Rust binary exited, switching to Python fallback..."
        exec /opt/venv/bin/python -m uvicorn python_fallback.main:app --host 0.0.0.0 --port 8080
    fi
else
    echo "[entrypoint] Rust binary failed to start, switching to Python fallback..."
    exec /opt/venv/bin/python -m uvicorn python_fallback.main:app --host 0.0.0.0 --port 8080
fi
