# Troubleshooting Log (Session 2026-01-30)

## Issue: "Message misformat" Loop & "Generating..." Hang

**Diagnosis:**
1.  **JSON Format Mismatch:** The local Llama 3.2 model, when forced into `format: json` mode via `litellm` and `ollama`, occasionally outputs invalid JSON (e.g., Markdown blocks) or hangs completely ("Generating...").
2.  **Hang Cause:** The "Generating..." hang is often due to the `ollama` service itself getting stuck when handling constrained generation requests without GPU acceleration.
3.  **Loop Cause:** The `agent.py` logic previously didn't handle missing `tool_name` fields gracefully, causing it to re-parse the same malformed message in an infinite loop.
4.  **Code Hallucination:** Even with `format: json` removed, Llama 3.2 sometimes hallucinates Python code (`def tool(...)`) instead of valid JSON, triggering the "misformat" error.
5.  **Thread Blocking (Failed to Fetch):** Heavy operations like `VectorDB` initialization or long-running CPU inference block the Flask main thread, causing browser timeouts and `TypeError: Failed to fetch`.

**Actions Taken:**
1.  **Strict Validation:** Updated `agent.py` to explicitly check for `tool_name`. If missing, it now logs the `RAW MESSAGE CONTENT` and sends a specific error back to the model.
2.  **Retry Limit:** Implemented a **3-strike rule** in `agent.py`. If the model fails to output valid JSON 3 times in a single iteration, the agent aborts the task with a clear error message instead of looping infinitely.
3.  **Removed JSON Enforcement:** Removed `format: json` from `conf/model_providers.yaml` to prevent Ollama from hanging.
4.  **Frontend Stability:** Added an `isPolling` flag to `webui/index.js` to prevent overlapping poll requests that were worsening the connection stability issues.
5.  **Infrastructure Fixes:**
    *   Switched Flask-SocketIO to `threading` mode to fix production server errors.
    *   Created `scripts/kill_rogue_processes.sh` to reliably clean up zombie Python processes.
    *   Fixed `RFC_PASSWORD` environment variable to stop "Failed to pause job loop" errors from spawning zombies.
6.  **Prompt Reinforcement:** Updated `prompts/agent.system.main.communication.md` to explicitly forbid Python code blocks and enforce JSON structure more aggressively.
7.  **Hallucination Detection:** Added logic to `agent.py` to detect ` ```python ` blocks in the response. If found, it immediately sends a "STOP writing code, use JSON" warning to the model.

**Current Status:**
*   **Server:** Stable on port 5000.
*   **Agent:** Robust against malformed tools and code hallucinations; protected by a retry limit.
*   **Ollama:** Configured for stability over strictness. **MUST BE RESTARTED MANUALLY** (`sudo systemctl restart ollama`) if it hangs.

**Findings for Future Agents:**
*   **DO NOT** re-enable `format: json` for Ollama unless GPU acceleration is active and tested. It causes CPU-only instances to hang.
*   **DO NOT** ignore "Message misformat" logs. Use `tail -n 100 run_ui.log` to see the `RAW MESSAGE CONTENT`.
*   **WebSockets:** The system now uses WebSockets for real-time logs. Ensure `socketio` handlers in `python/api/socket_io.py` remain synchronous (`def`, not `async def`) when using `threading` mode.
*   **Failed to Fetch:** If this persists, the bottleneck is CPU-bound inference/embeddings blocking the thread pool. Increasing worker threads or moving to a production WSGI server (Gunicorn) is the next step.