# Handoff v4: Critical Agent Hang & JSON Parsing

**Date:** January 30, 2026
**Previous Version:** [Handoff v3](./Handoff_v3.md)
**Status:** **TESTING FINAL FIXES**

---

## 1. The Critical Issue: Agent "Hang" vs "Loop"

We identified two distinct failure modes with the local Ollama (Llama 3.2) setup:

1.  **The "Misformat" Loop:**
    *   **Symptom:** Agent output invalid JSON (e.g. Markdown text), causing `extract_tools.py` to fail. Agent logged "Message misformat" and retried infinitely.
    *   **Final Fix:** Implemented a **3-strike retry limit** in `agent.py`. The agent now aborts with a clear error after 3 failures instead of looping infinitely.

2.  **The "Generating" Hang:**
    *   **Symptom:** Agent stuck on "Generating..." (pending) indefinitely.
    *   **Cause:** Enforcing `format: json` on Llama 3.2 via LiteLLM/Ollama caused the model generation to hang/freeze on CPU.
    *   **Final Fix:** Removed `format: json` and implemented **Strict Validation** in `agent.py` to catch malformed outputs manually.

3.  **Connection Stability ("Failed to Fetch"):**
    *   **Symptom:** Browser console shows repeated fetch errors.
    *   **Final Fix:** Added `isPolling` lock in `index.js` to prevent request stacking.

---

## 2. Configuration Status (v4)

| Component | Status | Notes |
| :--- | :--- | :--- |
| **Ollama Config** | `format: json` REMOVED | Prevents inference engine freezes. |
| **Agent Logic** | **Retry Limit** ACTIVE | Stops loops after 3 failures. |
| **Agent Logic** | **Strict Validation** ACTIVE | catches missing `tool_name` and logs `RAW MESSAGE CONTENT`. |
| **Server** | **Stable** | Running on port 5000 via `run_simple`. |

---

## 3. Troubleshooting / Repeated Issues (Reference)

### Issue: "Message misformat, no valid tool request found"
*   **Cause:** The LLM output text/markdown instead of the required JSON structure.
*   **Fix:** Check `run_ui.log` for `RAW MESSAGE CONTENT`. The agent will now abort after 3 attempts.

### Issue: Agent stuck on "Generating..."
*   **Cause:** Ollama is not returning tokens.
*   **Action:** **Restart Ollama Service** (`sudo systemctl restart ollama`).

### Issue: "Internal Server Error" / Async Errors
*   **Fix:** Use synchronous `def` for socket handlers in `python/api/socket_io.py`.

---

## 4. Detailed Troubleshooting Log

For a complete history of the "Message misformat" loop and "Generating..." hang, including specific error messages and failed attempts, please refer to:
[**docs/troubleshooting_log.md**](./troubleshooting_log.md)

---

## 5. Outstanding Tasks

- [ ] **User:** Enable GPU (`sudo sed -i ...` - see `todo.md`) to fix extreme CPU slowness.
- [ ] **Dev:** Monitor if Llama 3.2 can follow JSON structure without API enforcement.