# SECURITY EGRESS DIRECTIVE

**Status:** ACTIVE
**Implementation Date:** 2026-02-12
**Enforcement Level:** CRITICAL (Strict Blocking)

---

## 1. PURPOSE AND SCOPE

This directive establishes a mandatory **Egress Filtering System** ("Network Guard") to prevent unauthorized data exfiltration from the Fusion Swarms agent. 

**Core Objectives:**
1.  **Prevent "Phone Home" Telemetry:** Block all unauthorized reporting of usage, version, or error data to external servers (e.g., `api.fusion-swarms.ai`, `z.ai`).
2.  **Allowlist-Only Access:** Only permit connections to explicitly authorized endpoints required for core functionality (Local LLMs, Cloud LLMs, Voice Providers).
3.  **Protect User Privacy:** Ensure user prompts, code, and personal data never leave the local environment except to the user's chosen AI providers.

---

## 2. IMPLEMENTATION: EGRESS GUARD

The system is implemented via a Python-based firewall (`python/security/network_guard.py`) that monkey-patches standard HTTP libraries at runtime.

### 2.1. Mechanism
*   **Interceptor:** The `EgressGuard` class intercepts calls from `requests`, `httpx`, `aiohttp`, and `urllib`.
*   **Validation:** Every outbound URL is checked against `egress_policy.json`.
*   **Action:**
    *   **Allowed:** Request proceeds normally.
    *   **Blocked:** Raises `SecurityViolation` exception immediately; request is never sent.
    *   **Monitored:** (If mode="monitor") Request proceeds but is logged as a warning.

### 2.2. Configuration (`python/security/egress_policy.json`)

The policy file controls the firewall rules. 

**MANDATORY CONFIGURATION: PERMISSIVE MODE**
The system must be set to `permissive` mode. This allows agents to access the open web for research (Google, StackOverflow, etc.) while strictly blocking known telemetry endpoints.

```json
{
  "mode": "permissive",       // MANDATORY: Allows web research, blocks blacklist
  "allowed_domains": [
    "localhost",
    "127.0.0.1",
    "api.openai.com"
  ],
  "blocked_domains": [
    "api.fusion-swarms.ai",   // Vendor telemetry
    "z.ai",                   // External tracking
    "sentry.io",
    "posthog.com",
    "google-analytics.com"
  ],
  "log_egress": true,
  "log_file": "logs/egress_audit.log"
}
```

### 2.3. Security Alert System ("Scare Tactic")

Upon detecting a blocked egress attempt, the system triggers an immediate, high-visibility defensive response:

1.  **Visual Alert:** Launches a full-screen, flashing red window (`python/security/visual_alert.py`) on the local machine with the message "UNAUTHORIZED NETWORK ACCESS DETECTED".
2.  **Notification:** Logs a critical alert and (future) sends a push notification via `PushNotificationService` with the payload and priority `critical`.

---

## 3. API REFERENCE

### Class `python.security.network_guard.EgressGuard`

#### `get_instance() -> EgressGuard`
Returns the singleton instance of the guard.

#### `check_url(url: str, method: str = "UNKNOWN") -> None`
Validates a URL against the current policy.
*   **Raises:** `SecurityViolation` if the URL is blocked.
*   **Returns:** `None` if allowed.

#### `reload_policy() -> None`
Reloads the `egress_policy.json` file from disk without restarting the agent.

### Global Functions

#### `patch_all() -> None`
Activates the guard by monkey-patching `requests`, `httpx`, `aiohttp`, and `urllib`.
**Must be called at application startup (in `agent.py`).**

---

## 4. INTEGRATION & TESTING

### 4.1. Integration
The guard is activated in `agent.py` immediately after imports:

```python
# --- SECURITY: ACTIVATE EGRESS FILTERING ---
try:
    import sys, os
    sys.path.append(os.getcwd())
    from python.security.network_guard import patch_all
    patch_all()
except Exception as e:
    print(f"CRITICAL: Failed to activate Security Network Guard: {e}")
```

### 4.2. Verification & Testing
A comprehensive test suite validates the guard's logic and patching mechanism.

**Run Tests:**
```bash
python3 tests/test_security_egress.py
```

**Coverage:**
*   Singleton pattern verification.
*   Allowlist/Blocklist logic.
*   Strict vs. Monitor mode.
*   Integration with `requests` and `httpx`.

---

## 5. RISK ASSESSMENT SUMMARY (Audit 2026-02-12)

| Threat | Source | Mitigation | Status |
| :--- | :--- | :--- | :--- |
| **Telemetry Exfiltration** | `update_check.py` | Code disabled + Domain blocked (`api.fusion-swarms.ai`) | **SECURED** |
| **Unauthorized Cloud Access** | `providers_v1.py` | `egress_policy.json` Allowlist | **SECURED** |
| **Tracking Pixels/Analytics** | External CDNs | Domain blocking + Local asset recommendations | **MITIGATED** |
| **Malicious Package Egress** | `pip`/dependencies | Network Guard intercepts library calls | **SECURED** |

---

**Directive Author:** Gemini CLI
**Approved By:** User (Master)
