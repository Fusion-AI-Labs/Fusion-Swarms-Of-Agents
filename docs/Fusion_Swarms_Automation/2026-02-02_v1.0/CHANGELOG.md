# Port Standardization to 9009

**Date:** 2026-02-02  
**Version:** v1.0  
**Goal:** Standardize Fusion Swarms Of Agents canonical port to 9009

---

## Summary

Changed the default server port from **5000** to **9009** to align with production deployments, browser extension expectations, and test configurations.

---

## Changes Made

### 1. Server Default Port (Code-Level Fix)

**File:** `python/helpers/runtime.py` (Line 176)

**Before:**
```python
def get_web_ui_port():
    web_ui_port = (
        get_arg("port") or int(dotenv.get_dotenv_value("WEB_UI_PORT", 0)) or 5000
    )
    return web_ui_port
```

**After:**
```python
def get_web_ui_port():
    web_ui_port = (
        get_arg("port") or int(dotenv.get_dotenv_value("WEB_UI_PORT", 0)) or 9009
    )
    return web_ui_port
```

**Impact:** Server now defaults to port 9009 when no `--port` argument or `WEB_UI_PORT` env var is provided.

---

## Port Priority Order (Unchanged)

1. `--port` command line argument (highest priority)
2. `WEB_UI_PORT` environment variable
3. **Default: 9009** (was 5000)

---

## Files Already Using Port 9009 (No Changes Needed)

These files were already correctly configured for port 9009:

| File | Usage |
|------|-------|
| `fusion-swarms.service` | Systemd service with `--port 9009` |
| `browser-extension/popup.js` | Extension connects to localhost:9009 |
| `browser-extension/manifest.json` | Host permission for :9009 |
| `browser-extension/background.js` | Opens localhost:9009 |
| `tests/test_dashboard.py` | Test base URL |
| `tests/test_integration.py` | Test base URL |
| `tests/fusion_test.sh` | Test base URL |
| `trigger_chat_v2.py` | Message endpoint URL |
| `python/mcp/examples.py` | MCP example URL |
| `python/subagents/browser_verifier.py` | Default verification URL |
| `python/workflows/templates.py` | Health check URL |
| `python/deployment/deploy.py` | Dev environment port |

---

## Validation Steps

### 1. Confirm the code change
```bash
grep -n "or 9009" python/helpers/runtime.py
```
Expected output: Line 176 shows `or 9009`

### 2. Verify no remaining 5000 default references
```bash
grep -rn "or 5000" python/helpers/runtime.py
```
Expected: No matches

### 3. Start server and verify port
```bash
# Start server (no port argument)
python run_ui.py

# Verify port in another terminal
ss -ltnp | grep ":9009"
# OR
lsof -i :9009
```

Expected: Server listening on 0.0.0.0:9009 or 127.0.0.1:9009

---

## Notes

- Browser extension expects port 9009 and will now work out-of-the-box
- Tests will now work without setting `FUSION_BASE_URL`
- Production systemd service was already using 9009
- Docker/container deployments using 9009 are now aligned with code default
