# Handoff v3: Real-Time Architecture & Stability

**Date:** January 30, 2026
**Previous Version:** [Handoff v2](./Handoff_v2.md)
**Status:** **STABLE / RELEASE CANDIDATE**

---

## 1. Executive Summary

This milestone marks the transition from a polling-based architecture to a **real-time WebSocket architecture** using Flask-SocketIO. This shift significantly reduces latency for chat responses and system logs. Additionally, critical stability fixes (zombie processes, infinite loops, production server errors) and user experience improvements (autonomous API key requests, layout restoration, JSON enforcement) have been completed.

The system is now running in a hybrid mode where:
- **Real-time logs/messages** are pushed via WebSockets.
- **State synchronization** (notifications, task lists) is still handled via efficient polling.

---

## 2. Feature Status Report

| Feature / Component | Status | Notes |
| :--- | :--- | :--- |
| **WebSocket Core** | **DONE** | Backend (`socket_handler`, `socket_io.py`) and Frontend (`socket.io-client`) implemented. Switched to `threading` mode for stability. |
| **Real-time Messaging** | **DONE** | Logs are emitted instantly via `log_update` events. |
| **API Key Popup** | **DONE** | Autonomous fallback triggers UI modal; keys saved securely. |
| **Provider Fallback** | **DONE** | System auto-switches models on error/rate-limit. |
| **Dashboard Layout** | **RESTORED** | Right sidebar and original CSS/layout fully restored. |
| **Process Management** | **FIXED** | Fixed `RFC_PASSWORD` missing error that caused zombie loops. |
| **Ollama Stability** | **FIXED** | Enforced `format: json` to prevent "Message misformat" loops. |
| **Server Stability** | **FIXED** | Resolved Werkzeug production errors and async/sync handler mismatches. |
| **Ollama GPU Config** | **BLOCKED** | **CRITICAL:** Requires user to run `sudo` commands (see below). |
| **Full Polling Removal** | *In Progress* | Polling retained for low-priority state sync (tasks, notifications). |

---

## 3. Architecture Changes (v3)

### Backend
- **Server:** Switched to `run_simple` with `threading` async mode for Flask-SocketIO to ensure compatibility with standard WSGI middlewares and avoid production server errors.
- **SocketIO:** integrated via `python/helpers/socket_handler.py`.
- **Log Emission:** `python/helpers/log.py` now broadcasts `log_update` events to specific context rooms.
- **API:** New `python/api/socket_io.py` handles connection/disconnection and room management (`join_context`, `leave_context`).

### Frontend
- **Library:** Added `socket.io.min.js` to vendors.
- **Logic:** `webui/index.js` initializes the socket connection on load and handles dynamic room switching when users change chats.

---

## 4. Critical Outstanding Tasks

### 🛑 BLOCKER: Ollama GPU Acceleration
The local LLM (Ollama) is running on CPU, causing slow tokens/sec and high system load.
**Action Required (User):**
Run the following commands in your terminal to enable GPU access for the Ollama service:

```bash
sudo systemctl stop ollama
sudo sed -i '/\[Service\]/a Environment="OLLAMA_NUM_GPU=999"' /etc/systemd/system/ollama.service
sudo systemctl daemon-reload
sudo systemctl start ollama
```

### 🧹 Cleanup & Optimization
- [ ] **Remove legacy poll code:** Once confidence in WebSocket stability is 100%, reduce polling frequency or remove legacy message fetching logic from `poll()` endpoint.
- [ ] **Error Handling:** Improve frontend visual indicators when WebSocket connection is lost/reconnecting.

---

## 5. File Manifest (Recent Changes)

**New Files:**
- `python/helpers/socket_handler.py` (Singleton for SocketIO instance)
- `python/api/socket_io.py` (Socket event handlers)
- `webui/vendor/socketio/socket.io.min.js` (Client library)
- `docs/Handoff_v3.md` (This file)
- `scripts/kill_rogue_processes.sh` (Cleanup utility)

**Modified Files:**
- `run_ui.py`: Configured for SocketIO with `threading` mode and `run_simple`.
- `webui/index.js`: Socket initialization and event listeners.
- `webui/index.html`: Script tag for SocketIO.
- `python/helpers/log.py`: Emits socket events on log updates.
- `.env`: Added `RFC_PASSWORD` to fix process control.
- `requirements.txt`: Added `flask-socketio`.
- `conf/model_providers.yaml`: Enforced `format: json` for Ollama.

---

## 6. Release Criteria for v4

To consider the next version (v4) complete, we must:
1.  Confirm Ollama GPU acceleration is active.
2.  Fully refactor `notificationStore` and `tasksStore` to use WebSocket events instead of polling (removing the polling loop entirely).
3.  Implement a connection health indicator in the UI (e.g., "Reconnecting..." toast).
