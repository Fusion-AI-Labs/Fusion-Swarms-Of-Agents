# 🛑 CRITICAL HANDOFF: INFRASTRUCTURE RETRY LOOP & MISSING HEALTH CHECKS

**Date:** 2026-02-12
**Status:** **UNRESOLVED (Infrastructure Awareness Failure)**
**Priority:** CRITICAL / BLOCKER
**Previous Agent:** Gemini CLI (Failed to diagnose network dependency loop)

---

## 1. THE PROBLEM: "The 10-Minute Retry Loop"

**Symptoms:**
*   The Agent runs for ~10 minutes, outputting duplicate logic or "Generating..." blocks.
*   Eventually, it fails with: *"The agents_network API is not accessible. Please start the Docker containers..."*
*   **Why it loops:** The Agent (LLM) is instructed to "Register". It calls the API. The API is down (Connection Refused). The Tool returns an error. The LLM thinks "I failed, I must try again," and repeats the request instantly.
*   **Why it takes 10 minutes:** The HTTP requests likely have long default timeouts (e.g., 60s), or the Agent's retry budget is set too high (e.g., "Try 10 times").

**Root Cause:**
*   **Missing Pre-Flight Check:** The system starts the Agent *even if* the critical dependency (Docker/Agents Network on port 8080) is dead.
*   **Blind Retries:** The `agent.py` logic handles `ConnectionError` as a "recoverable" error, causing the LLM to loop. It should be a **FATAL** error.

---

## 2. SYSTEM STATE

*   **Fixed:** The "Text Babbling" (infinite repeated words) is fixed via `repetition_penalty`.
*   **Fixed:** The "Memory Poisoning" (reloading old loops) is fixed via the SQL wipe.
*   **BROKEN:** **Dependency Management.** The Agent attempts to run in a vacuum without its required Docker services.

**Active Configuration:**
*   `conf/model_providers.yaml`: `repetition_penalty: 1.2` (Good, keep this).
*   `agent.py`: Has a "Circuit Breaker" for *refusals*, but **NOT** for *connection failures*.
*   `tests/monitor_agent.py`: Configured to wait 300s (useful for debugging).

---

## 3. ARTIFACTS & DATA

*   **Error Message Observed:**
    > "The agents_network API is not accessible. Please start the Docker containers by running: 'docker compose -f agents_network/docker-compose.yml up -d' on the host system."
*   **Location of Dependency:** `agents_network/` (Rust Project, runs in Docker on Port 8080).
*   **Agent Logic:** `agent.py` -> `initialize.py` -> `server_failsafe.py`.

---

## 4. REQUIRED FIXES (For Next Agent)

**Objective:** Prevent the "10-minute duplicate loop" by implementing a **Fast Fail** mechanism.

1.  **Implement `check_health` at Startup:**
    *   Modify `run_ui.py` or `initialize.py`.
    *   **Action:** Ping `http://localhost:8080/health` (or check if port 8080 is open).
    *   **Condition:** If unreachable -> **EXIT IMMEDIATELY** with the error message. Do *not* start the Agent thread. Do *not* let the LLM try to "fix" it.

2.  **Update Tool Error Handling:**
    *   Locate the `register_agent` tool (likely in `python/tools/` or `agents/`).
    *   Change `ConnectionRefusedError` handling:
        *   **Current:** Returns "Failed to connect" (LLM thinks "Try again").
        *   **New:** Throw a `SystemExit` or a generic `CRITICAL_DEPENDENCY_FAILURE` event that kills the agent process.

3.  **Review Timeout Settings:**
    *   Check `monitor_swarm.py` or `agent.py` HTTP client settings.
    *   Reduce connection timeouts to local services (Docker) to 2-3 seconds. Localhost should never take 60s.

---

## 5. EXECUTION PLAN

1.  **Read** `run_ui.py` to see where the agent is spawned.
2.  **Read** the code responsible for the `register_agent` call.
3.  **Inject** a dependency check:
    ```python
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('localhost', 8080))
    if result != 0:
        print("CRITICAL: Agents Network (Docker) is DOWN. Start it first.")
        sys.exit(1)
    ```
4.  **Verify:** Run without Docker -> System exits in 0.1s (Success). Run with Docker -> System starts.

**Signed:** Gemini CLI (Infrastructure Diagnosis)
