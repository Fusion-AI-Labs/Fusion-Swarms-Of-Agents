"""
GPU Status API routes — /api/gpu/*
Returns real-time GPU metrics from nvidia-smi for the sidebar.
"""

import subprocess
import time
from flask import Flask, jsonify

# Cache GPU data for 2 seconds to avoid hammering nvidia-smi
_gpu_cache = {"data": None, "ts": 0}
_CACHE_TTL = 2


def _query_gpu():
    """Query nvidia-smi and return parsed GPU data."""
    now = time.time()
    if _gpu_cache["data"] and (now - _gpu_cache["ts"]) < _CACHE_TTL:
        return _gpu_cache["data"]

    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,temperature.gpu,power.draw,memory.used,memory.total,utilization.gpu,clocks.gr,clocks.mem",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return None

        line = result.stdout.strip()
        if not line:
            return None

        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 8:
            return None

        def safe_float(val):
            try:
                v = val.strip().replace("[N/A]", "")
                return float(v) if v else None
            except (ValueError, TypeError):
                return None

        data = {
            "name": parts[0],
            "temp_c": safe_float(parts[1]),
            "power_w": safe_float(parts[2]),
            "vram_used_mb": safe_float(parts[3]),
            "vram_total_mb": safe_float(parts[4]),
            "gpu_util_pct": safe_float(parts[5]),
            "clock_gpu_mhz": safe_float(parts[6]),
            "clock_mem_mhz": safe_float(parts[7]),
            "vram_pct": round((safe_float(parts[3]) or 0) / max(safe_float(parts[4]) or 1, 1) * 100, 1),
            "ok": True,
            "timestamp": now,
        }

        _gpu_cache["data"] = data
        _gpu_cache["ts"] = now
        return data

    except Exception:
        return None


def register_gpu_status_routes(app: Flask):
    """Register /api/gpu/* routes."""

    @app.route("/api/gpu/status", methods=["GET"])
    def gpu_status():
        """Get real-time GPU metrics."""
        data = _query_gpu()
        if not data:
            return jsonify({"ok": False, "name": "GPU", "error": "nvidia-smi unavailable"})
        return jsonify(data)

    @app.route("/api/gpu/live", methods=["GET"])
    def gpu_live():
        """Get real-time GPU metrics (alias for /api/gpu/status).
        Provides a proper API endpoint so callers don't rely on static files.
        """
        data = _query_gpu()
        if not data:
            return jsonify({"ok": False, "name": "GPU", "error": "nvidia-smi unavailable"})
        return jsonify(data)
