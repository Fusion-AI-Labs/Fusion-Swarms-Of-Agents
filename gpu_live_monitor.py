#!/usr/bin/env python3
"""GPU live status writer — runs nvidia-smi every 3s, writes JSON to webui/data/gpu_live.json.
Flask serves webui/ as static files, so the sidebar can fetch /data/gpu_live.json directly.
No new Flask routes needed — works without server restart.
"""
import subprocess, json, time, os, signal, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SCRIPT_DIR, "webui", "data", "gpu_live.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

INTERVAL = 3  # seconds

def handle_signal(sig, frame):
    sys.exit(0)

signal.signal(signal.SIGTERM, handle_signal)
signal.signal(signal.SIGINT, handle_signal)

def query_gpu():
    try:
        r = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=name,temperature.gpu,power.draw,memory.used,memory.total,utilization.gpu,clocks.gr,clocks.mem",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode != 0 or not r.stdout.strip():
            return {"ok": False, "error": "nvidia-smi returned no data"}

        parts = [p.strip() for p in r.stdout.strip().split(",")]
        n = len(parts)
        if n < 8:
            return {"ok": False, "error": "unexpected nvidia-smi output"}

        # Name may contain commas — everything before the last 7 fields
        name = ", ".join(parts[:n - 7])
        vals = parts[n - 7:]
        temp = float(vals[0])
        power = float(vals[1])
        vram_used = float(vals[2])
        vram_total = float(vals[3])
        gpu_util = float(vals[4])
        clk_gpu = int(float(vals[5]))
        clk_mem = int(float(vals[6]))
        vram_pct = round(vram_used / vram_total * 100, 1) if vram_total > 0 else 0

        return {
            "ok": True,
            "name": name,
            "temp_c": temp,
            "power_w": power,
            "vram_used_mb": vram_used,
            "vram_total_mb": vram_total,
            "vram_pct": vram_pct,
            "gpu_util_pct": gpu_util,
            "clock_gpu_mhz": clk_gpu,
            "clock_mem_mhz": clk_mem,
            "ts": time.time()
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}

if __name__ == "__main__":
    print(f"[GPU Monitor] Writing to {OUT} every {INTERVAL}s")
    while True:
        data = query_gpu()
        try:
            tmp = OUT + ".tmp"
            with open(tmp, "w") as f:
                json.dump(data, f)
            os.replace(tmp, OUT)
        except Exception:
            pass
        time.sleep(INTERVAL)
