#!/usr/bin/env python3
"""
Server Failsafe — Standalone watchdog & recovery system.

This script runs INDEPENDENTLY of the main server and provides:
1. Health monitoring — checks localhost:9009 every 30s
2. Auto-restart — restarts server if health check fails 3 times
3. Syntax validation — checks critical Python files before starting
4. Git stash rollback — if server can't start due to code errors,
   stashes broken changes and tries last known-good commit
5. Log rotation — keeps last 5 crash logs for debugging
6. Notification file — writes alerts to data/failsafe_alerts.json
   so the UI can display them when it comes back up

Usage:
    python server_failsafe.py              # Run as watchdog daemon
    python server_failsafe.py --restart    # Force restart now
    python server_failsafe.py --check      # Health check only
    python server_failsafe.py --validate   # Syntax check only
    python server_failsafe.py --status     # Show current status

This script has ZERO dependencies on the main codebase — it only uses
stdlib so it can run even when the codebase is broken.
"""

import argparse
import datetime
import http.client
import json
import os
import signal
import subprocess
import sys
import time

# ── Configuration ──────────────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
RUN_UI = os.path.join(PROJECT_ROOT, "run_ui.py")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
LOGS_DIR = os.path.join(PROJECT_ROOT, "logs")
STATE_FILE = os.path.join(DATA_DIR, "failsafe_state.json")
ALERTS_FILE = os.path.join(DATA_DIR, "failsafe_alerts.json")

SERVER_HOST = "localhost"
SERVER_PORT = 9009
HEALTH_INTERVAL = 30       # seconds between health checks
FAIL_THRESHOLD = 6         # consecutive failures before restart (gives 3 min grace)
MAX_RESTART_ATTEMPTS = 5   # max restarts before giving up
RESTART_COOLDOWN = 180     # seconds between restart attempts
STARTUP_BOOT_WAIT = 45     # seconds to wait for server process to start
STARTUP_HEALTH_WAIT = 30   # seconds to wait before first health check after boot
CRASH_LOG_KEEP = 5         # number of crash logs to keep

# Critical files that must pass syntax check before server can start
CRITICAL_FILES = [
    "run_ui.py",
    "python/helpers/api.py",
    "python/helpers/settings.py",
    "python/helpers/notification.py",
    "python/cli_monitor/daemon.py",
    "python/cli_monitor/server_guard.py",
]


# ── State management ──────────────────────────────────────────────

def _load_state() -> dict:
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "last_healthy": 0,
            "consecutive_failures": 0,
            "restart_count": 0,
            "last_restart": 0,
            "server_pid": 0,
            "rollback_commit": None,
            "last_known_good_commit": None,
            "status": "unknown",
        }


def _save_state(state: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def _add_alert(level: str, title: str, message: str):
    """Append an alert to the alerts file for the UI to pick up."""
    os.makedirs(DATA_DIR, exist_ok=True)
    alerts = []
    try:
        with open(ALERTS_FILE, "r") as f:
            alerts = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    alerts.append({
        "level": level,  # info, warning, error, critical
        "title": title,
        "message": message,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "failsafe",
    })

    # Keep last 50 alerts
    alerts = alerts[-50:]
    with open(ALERTS_FILE, "w") as f:
        json.dump(alerts, f, indent=2)


def _log(msg: str, level: str = "INFO"):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [{level}] [FAILSAFE] {msg}"
    print(line)
    # Also write to log file
    os.makedirs(LOGS_DIR, exist_ok=True)
    with open(os.path.join(LOGS_DIR, "failsafe.log"), "a") as f:
        f.write(line + "\n")


# ── Health check ──────────────────────────────────────────────────

def check_health() -> dict:
    """Check if the server is responding on the configured port."""
    try:
        conn = http.client.HTTPConnection(SERVER_HOST, SERVER_PORT, timeout=10)
        conn.request("HEAD", "/")
        resp = conn.getresponse()
        conn.close()
        return {"healthy": True, "status_code": resp.status}
    except Exception as e:
        return {"healthy": False, "error": str(e)}


def check_process() -> dict:
    """Check if a run_ui.py process is running."""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "run_ui.py"],
            capture_output=True, text=True, timeout=5
        )
        pids = result.stdout.strip().split("\n") if result.stdout.strip() else []
        # Filter out our own PID
        my_pid = str(os.getpid())
        pids = [p for p in pids if p and p != my_pid]
        return {"running": len(pids) > 0, "pids": pids}
    except Exception as e:
        return {"running": False, "pids": [], "error": str(e)}


# ── Syntax validation ────────────────────────────────────────────

def validate_syntax() -> dict:
    """Check critical Python files for syntax errors."""
    errors = []
    checked = 0

    for rel_path in CRITICAL_FILES:
        full_path = os.path.join(PROJECT_ROOT, rel_path)
        if not os.path.exists(full_path):
            errors.append({"file": rel_path, "error": "file not found"})
            continue
        checked += 1
        try:
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", full_path],
                capture_output=True, text=True, timeout=15
            )
            if result.returncode != 0:
                errors.append({
                    "file": rel_path,
                    "error": (result.stderr or result.stdout).strip()[:500],
                })
        except Exception as e:
            errors.append({"file": rel_path, "error": str(e)})

    # Also check all files in python/api/ that will be loaded
    api_dir = os.path.join(PROJECT_ROOT, "python", "api")
    if os.path.isdir(api_dir):
        for fn in sorted(os.listdir(api_dir)):
            if fn.endswith(".py") and not fn.startswith("_"):
                rel = f"python/api/{fn}"
                full = os.path.join(api_dir, fn)
                checked += 1
                try:
                    result = subprocess.run(
                        [sys.executable, "-m", "py_compile", full],
                        capture_output=True, text=True, timeout=15
                    )
                    if result.returncode != 0:
                        errors.append({
                            "file": rel,
                            "error": (result.stderr or result.stdout).strip()[:500],
                        })
                except Exception as e:
                    errors.append({"file": rel, "error": str(e)})

    return {
        "valid": len(errors) == 0,
        "checked": checked,
        "errors": errors,
    }


# ── Git operations ────────────────────────────────────────────────

def get_current_commit() -> str:
    """Get the current git HEAD commit hash."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5,
            cwd=PROJECT_ROOT,
        )
        return result.stdout.strip()
    except Exception:
        return ""


def stash_and_rollback(commit: str) -> bool:
    """Stash current changes and reset to a known-good commit."""
    try:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        # Stash everything including untracked
        subprocess.run(
            ["git", "stash", "push", "-m", f"failsafe_rollback_{ts}", "--include-untracked"],
            capture_output=True, text=True, timeout=30,
            cwd=PROJECT_ROOT,
        )
        # Reset to known-good commit
        subprocess.run(
            ["git", "checkout", commit],
            capture_output=True, text=True, timeout=30,
            cwd=PROJECT_ROOT,
        )
        _log(f"Rolled back to commit {commit[:12]}", "WARNING")
        return True
    except Exception as e:
        _log(f"Rollback failed: {e}", "ERROR")
        return False


# ── Server start / stop ──────────────────────────────────────────

def kill_server():
    """Kill any running run_ui.py processes."""
    proc_info = check_process()
    if proc_info["running"]:
        for pid in proc_info["pids"]:
            try:
                os.kill(int(pid), signal.SIGTERM)
                _log(f"Sent SIGTERM to PID {pid}")
            except (ProcessLookupError, ValueError):
                pass
        time.sleep(3)
        # Force kill if still running
        proc_info = check_process()
        for pid in proc_info.get("pids", []):
            try:
                os.kill(int(pid), signal.SIGKILL)
                _log(f"Sent SIGKILL to PID {pid}", "WARNING")
            except (ProcessLookupError, ValueError):
                pass


def start_server() -> dict:
    """Start the server with syntax pre-check."""
    # Step 1: Syntax validation
    validation = validate_syntax()
    if not validation["valid"]:
        error_files = [e["file"] for e in validation["errors"]]
        _log(f"Syntax errors in: {', '.join(error_files)}", "ERROR")
        _add_alert("error", "Server Start Blocked",
                    f"Syntax errors in {len(validation['errors'])} file(s): {', '.join(error_files)}")
        return {"started": False, "reason": "syntax_errors", "errors": validation["errors"]}

    # Step 2: Kill any existing server
    kill_server()
    time.sleep(2)

    # Step 3: Start new server
    try:
        env = os.environ.copy()
        # MKL threading fix — prevents SIGSEGV in FAISS/NumPy operations
        env.setdefault("MKL_THREADING_LAYER", "GNU")
        env.setdefault("MKL_NUM_THREADS", "2")
        env.setdefault("OMP_NUM_THREADS", "2")
        proc = subprocess.Popen(
            [sys.executable, RUN_UI],
            cwd=PROJECT_ROOT,
            env=env,
            start_new_session=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

        # Wait for the server process to start (heavy init: FAISS, MCP, swarms, etc.)
        _log(f"Waiting {STARTUP_BOOT_WAIT}s for server process to initialize...")
        time.sleep(STARTUP_BOOT_WAIT)

        # Check if process is still running
        if proc.poll() is not None:
            # Process died — capture output
            output = ""
            try:
                output = proc.stdout.read().decode("utf-8", errors="replace")[:2000]
            except Exception:
                pass

            # Save crash log
            _save_crash_log(output)

            _log(f"Server process died immediately. Exit code: {proc.returncode}", "ERROR")
            _add_alert("critical", "Server Crashed on Start", output[:500])
            return {"started": False, "reason": "crashed", "output": output[:500]}

        # Step 4: Wait longer, then verify health — server may still be loading
        _log(f"Process alive (PID: {proc.pid}). Waiting {STARTUP_HEALTH_WAIT}s before health check...")
        time.sleep(STARTUP_HEALTH_WAIT)
        health = check_health()
        if health["healthy"]:
            _log(f"Server started successfully. PID: {proc.pid}")
            _add_alert("info", "Server Started", f"Server is running on port {SERVER_PORT} (PID: {proc.pid})")
            return {"started": True, "pid": proc.pid}
        else:
            _log(f"Server started but health check failed: {health.get('error')} — may still be booting", "WARNING")
            return {"started": True, "pid": proc.pid, "warning": "health check failed initially"}

    except Exception as e:
        _log(f"Failed to start server: {e}", "ERROR")
        _add_alert("critical", "Server Start Failed", str(e))
        return {"started": False, "reason": str(e)}


def _save_crash_log(output: str):
    """Save crash output to a rotating log file."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    crash_file = os.path.join(LOGS_DIR, f"crash_{ts}.log")
    with open(crash_file, "w") as f:
        f.write(output)

    # Rotate — keep only last N crash logs
    crash_files = sorted(
        [f for f in os.listdir(LOGS_DIR) if f.startswith("crash_") and f.endswith(".log")]
    )
    while len(crash_files) > CRASH_LOG_KEEP:
        old = crash_files.pop(0)
        try:
            os.remove(os.path.join(LOGS_DIR, old))
        except OSError:
            pass


# ── Watchdog loop ─────────────────────────────────────────────────

def watchdog(startup_delay: int = 0):
    """Main watchdog loop — monitors and auto-restarts the server."""
    _log("Failsafe watchdog starting")

    # When auto-launched by run_ui.py, wait for the server to fully start
    # before checking health. Without this, the failsafe detects the server
    # as unhealthy during startup and tries to restart it, causing port conflicts.
    if startup_delay > 0:
        _log(f"Startup delay: waiting {startup_delay}s before first health check")
        time.sleep(startup_delay)

    state = _load_state()
    # Reset failure counters on fresh start to avoid stale state triggering restarts
    state["consecutive_failures"] = 0
    state["status"] = "starting"
    _save_state(state)

    # Record last known good commit if server is healthy now
    health = check_health()
    if health["healthy"]:
        commit = get_current_commit()
        if commit:
            state["last_known_good_commit"] = commit
            state["status"] = "healthy"
            _save_state(state)
        _log(f"Server is healthy. Monitoring every {HEALTH_INTERVAL}s...")
    else:
        _log("Server is NOT healthy. Will attempt recovery...")

    while True:
        try:
            health = check_health()
            proc_info = check_process()

            if health["healthy"]:
                # All good
                state["consecutive_failures"] = 0
                state["last_healthy"] = time.time()
                state["status"] = "healthy"
                # Update last known good commit
                commit = get_current_commit()
                if commit:
                    state["last_known_good_commit"] = commit
                _save_state(state)
            else:
                state["consecutive_failures"] += 1
                state["status"] = "degraded"
                _log(f"Health check failed ({state['consecutive_failures']}/{FAIL_THRESHOLD}): "
                     f"{health.get('error', 'unknown')}", "WARNING")

                if state["consecutive_failures"] >= FAIL_THRESHOLD:
                    _log("Failure threshold reached — attempting recovery", "ERROR")
                    state["status"] = "recovering"
                    _save_state(state)

                    # Check cooldown
                    since_last = time.time() - state.get("last_restart", 0)
                    if since_last < RESTART_COOLDOWN:
                        wait = int(RESTART_COOLDOWN - since_last)
                        _log(f"Restart cooldown: waiting {wait}s", "WARNING")
                        time.sleep(wait)

                    # Check max restarts
                    if state["restart_count"] >= MAX_RESTART_ATTEMPTS:
                        _log("Max restart attempts reached. Manual intervention required.", "CRITICAL")
                        _add_alert("critical", "Server Unrecoverable",
                                   f"Failed to recover after {MAX_RESTART_ATTEMPTS} attempts. "
                                   f"Manual restart required.")
                        state["status"] = "failed"
                        _save_state(state)
                        # Wait longer before trying again
                        time.sleep(300)
                        state["restart_count"] = 0
                        continue

                    # Attempt 1: Simple restart
                    _log("Attempting simple restart...")
                    result = start_server()

                    if result.get("started"):
                        _log("Simple restart successful! Giving server 90s grace period to finish booting...")
                        state["restart_count"] += 1
                        state["last_restart"] = time.time()
                        state["consecutive_failures"] = 0
                        state["status"] = "recovered"
                        _save_state(state)
                        # Grace period — server may take 2+ minutes to fully initialize
                        # (FAISS, embeddings, MCP, swarms, supervisor, GOD agents)
                        time.sleep(90)
                        continue

                    # Attempt 2: If syntax errors, try rollback
                    if result.get("reason") == "syntax_errors" and state.get("last_known_good_commit"):
                        _log(f"Syntax errors detected — rolling back to {state['last_known_good_commit'][:12]}",
                             "WARNING")
                        _add_alert("warning", "Failsafe Rollback",
                                   f"Rolling back to commit {state['last_known_good_commit'][:12]} "
                                   f"due to syntax errors")
                        state["rollback_commit"] = get_current_commit()
                        if stash_and_rollback(state["last_known_good_commit"]):
                            result = start_server()
                            if result.get("started"):
                                _log("Rollback restart successful!")
                                state["restart_count"] += 1
                                state["last_restart"] = time.time()
                                state["consecutive_failures"] = 0
                                state["status"] = "recovered_rollback"
                                _save_state(state)
                                continue

                    # Attempt 3: Just increment and try again next cycle
                    state["restart_count"] += 1
                    state["last_restart"] = time.time()
                    state["status"] = "retry_pending"
                    _add_alert("error", "Server Recovery Failed",
                               f"Attempt {state['restart_count']}/{MAX_RESTART_ATTEMPTS} failed. "
                               f"Reason: {result.get('reason', 'unknown')}")
                    _save_state(state)

                _save_state(state)

        except KeyboardInterrupt:
            _log("Watchdog stopped by user")
            break
        except Exception as e:
            _log(f"Watchdog error: {e}", "ERROR")

        time.sleep(HEALTH_INTERVAL)


# ── CLI entrypoint ────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fusion Swarms Server Failsafe")
    parser.add_argument("--restart", action="store_true", help="Force restart the server now")
    parser.add_argument("--check", action="store_true", help="Run health check only")
    parser.add_argument("--validate", action="store_true", help="Run syntax validation only")
    parser.add_argument("--status", action="store_true", help="Show current status")
    parser.add_argument("--kill", action="store_true", help="Kill the server")
    parser.add_argument("--startup-delay", type=int, default=0,
                        help="Seconds to wait before first health check (used by auto-launch)")
    args = parser.parse_args()

    if args.check:
        health = check_health()
        proc = check_process()
        print(json.dumps({"health": health, "process": proc}, indent=2))
        sys.exit(0 if health["healthy"] else 1)

    elif args.validate:
        result = validate_syntax()
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["valid"] else 1)

    elif args.status:
        state = _load_state()
        health = check_health()
        proc = check_process()
        state["current_health"] = health
        state["current_process"] = proc
        state["current_commit"] = get_current_commit()[:12]
        print(json.dumps(state, indent=2))
        sys.exit(0)

    elif args.restart:
        _log("Force restart requested")
        result = start_server()
        print(json.dumps(result, indent=2))
        sys.exit(0 if result.get("started") else 1)

    elif args.kill:
        kill_server()
        print("Server killed")
        sys.exit(0)

    else:
        # Default: run watchdog
        watchdog(startup_delay=args.startup_delay)


if __name__ == "__main__":
    main()
