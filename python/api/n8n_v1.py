"""
n8n Workflow Integration -- Production Contract
Bridges Fusion Swarms dashboard <-> n8n automation runtime via webhooks.

Architecture (Option A: Dashboard triggers workflows via Webhooks):
  - Flask backend calls n8n Webhook endpoints to run workflows
  - n8n calls back to Flask API with status/results
  - The n8n editor stays private; only webhooks are used

Security headers:
  - X-Fusion-Webhook-Token : authenticates Python -> n8n (outbound)
  - X-Fusion-Automation-Token : authenticates n8n -> Python (inbound callbacks)
"""

import requests
import os
import json
import uuid
import hmac
import logging
from datetime import datetime, timezone

logger = logging.getLogger("FusionN8N")

# ---------------------------------------------------------------------------
# Configuration (from environment or sensible defaults)
# ---------------------------------------------------------------------------
N8N_BASE_URL = os.getenv("N8N_BASE_URL", "http://127.0.0.1:5678")
N8N_WEBHOOK_BASE = os.getenv("N8N_WEBHOOK_BASE", f"{N8N_BASE_URL}/webhook")
N8N_API_KEY = os.getenv("N8N_API_KEY", "")
N8N_CALLBACK_SECRET = os.getenv("N8N_CALLBACK_SECRET", "")
FUSION_WEBHOOK_TOKEN = os.getenv("FUSION_WEBHOOK_TOKEN", "dev-token")
FUSION_AUTOMATION_TOKEN = os.getenv("FUSION_AUTOMATION_TOKEN", "")

# Default timeout (seconds) for outbound HTTP calls to n8n
N8N_TIMEOUT = int(os.getenv("N8N_TIMEOUT", "15"))

# ---------------------------------------------------------------------------
# In-memory execution tracking
# ---------------------------------------------------------------------------
_executions: dict = {}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _outbound_headers() -> dict:
    """Headers sent on every request from this backend to n8n."""
    headers = {
        "Content-Type": "application/json",
        "X-Fusion-Webhook-Token": FUSION_WEBHOOK_TOKEN,
    }
    if N8N_API_KEY:
        headers["X-N8n-Api-Key"] = N8N_API_KEY
    return headers


def _verify_callback(req) -> bool:
    """
    Validate that an inbound callback genuinely came from our n8n instance.
    Checks the X-Fusion-Automation-Token header (shared secret).
    Returns True when no secret is configured (dev mode) or when the
    header matches.
    """
    if not N8N_CALLBACK_SECRET and not FUSION_AUTOMATION_TOKEN:
        # Dev mode -- no secret configured, allow everything
        return True

    expected = N8N_CALLBACK_SECRET or FUSION_AUTOMATION_TOKEN
    provided = (
        req.headers.get("X-Fusion-Automation-Token", "")
        or req.headers.get("X-N8N-Callback-Secret", "")
    )
    if not provided:
        return False
    return hmac.compare_digest(expected, provided)


def _record_execution(execution_id: str, webhook_path: str, payload: dict) -> dict:
    """Create a new execution tracking record."""
    record = {
        "id": execution_id,
        "webhook_path": webhook_path,
        "status": "triggered",
        "triggered_at": _now_iso(),
        "updated_at": _now_iso(),
        "payload_summary": {
            k: v for k, v in payload.items() if k != "data"
        } if isinstance(payload, dict) else {},
        "result": None,
        "error": None,
        "events": [],
    }
    _executions[execution_id] = record
    return record


def _update_execution(execution_id: str, **kwargs) -> dict | None:
    """Update fields on an existing execution record."""
    record = _executions.get(execution_id)
    if not record:
        return None
    record.update(kwargs)
    record["updated_at"] = _now_iso()
    return record


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_n8n_routes(app):
    """Register n8n workflow integration API routes."""

    @app.route("/api/n8n/status", methods=["GET"])
    async def n8n_status():
        """
        Check n8n connectivity and health.
        Tries to reach the n8n /healthz endpoint (available since n8n 1.x).
        """
        try:
            resp = requests.get(
                f"{N8N_BASE_URL}/healthz",
                headers=_outbound_headers(),
                timeout=N8N_TIMEOUT,
            )
            reachable = resp.status_code < 500
            body = None
            try:
                body = resp.json()
            except ValueError:
                body = resp.text[:500]

            return {
                "status": "ok" if reachable else "degraded",
                "n8n_base_url": N8N_BASE_URL,
                "n8n_reachable": reachable,
                "n8n_status_code": resp.status_code,
                "n8n_response": body,
                "checked_at": _now_iso(),
            }

        except requests.ConnectionError:
            return {
                "status": "unreachable",
                "n8n_base_url": N8N_BASE_URL,
                "n8n_reachable": False,
                "error": "Connection refused or host not found",
                "checked_at": _now_iso(),
            }

        except requests.Timeout:
            return {
                "status": "timeout",
                "n8n_base_url": N8N_BASE_URL,
                "n8n_reachable": False,
                "error": f"Timed out after {N8N_TIMEOUT}s",
                "checked_at": _now_iso(),
            }

        except Exception as exc:
            logger.exception("n8n health check failed")
            return {
                "status": "error",
                "n8n_base_url": N8N_BASE_URL,
                "n8n_reachable": False,
                "error": str(exc),
                "checked_at": _now_iso(),
            }, 500

    @app.route("/api/n8n/workflows", methods=["GET"])
    async def n8n_list_workflows():
        """
        List available n8n workflows via the n8n REST API.
        Requires N8N_API_KEY to be set (n8n must have its public API enabled).
        Returns a filtered view with id, name, active status, and tags.
        """
        if not N8N_API_KEY:
            return {
                "status": "error",
                "message": "N8N_API_KEY is not configured; cannot query n8n REST API",
                "hint": "Set N8N_API_KEY in your environment or use /api/n8n/trigger directly with webhook paths",
            }, 400

        try:
            resp = requests.get(
                f"{N8N_BASE_URL}/api/v1/workflows",
                headers=_outbound_headers(),
                timeout=N8N_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()

            # n8n returns { "data": [...], "nextCursor": ... }
            workflows_raw = data.get("data", data) if isinstance(data, dict) else data
            workflows = []
            for wf in (workflows_raw if isinstance(workflows_raw, list) else []):
                workflows.append({
                    "id": wf.get("id"),
                    "name": wf.get("name"),
                    "active": wf.get("active", False),
                    "tags": [t.get("name", t) for t in wf.get("tags", [])],
                    "created_at": wf.get("createdAt"),
                    "updated_at": wf.get("updatedAt"),
                })

            return {
                "status": "ok",
                "count": len(workflows),
                "workflows": workflows,
            }

        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else 502
            body = None
            try:
                body = exc.response.json() if exc.response is not None else None
            except ValueError:
                body = exc.response.text[:500] if exc.response is not None else None
            return {
                "status": "error",
                "message": "n8n API returned an error",
                "n8n_status": status,
                "n8n_response": body,
            }, 502

        except requests.ConnectionError:
            return {
                "status": "error",
                "message": "Cannot reach n8n API",
            }, 502

        except requests.Timeout:
            return {
                "status": "error",
                "message": f"n8n API timed out after {N8N_TIMEOUT}s",
            }, 504

        except Exception as exc:
            logger.exception("Failed to list n8n workflows")
            return {"status": "error", "message": str(exc)}, 500

    @app.route("/api/n8n/trigger", methods=["POST"])
    async def n8n_trigger_workflow():
        """
        Trigger an n8n workflow via webhook.

        Request body:
            {
                "webhook_path": "fusion/v1/execute",   # path appended to N8N_WEBHOOK_BASE
                "payload": { ... },                     # arbitrary JSON forwarded to n8n
                "timeout": 30                           # optional per-request timeout (seconds)
            }

        The full URL called will be:  <N8N_WEBHOOK_BASE>/<webhook_path>

        Returns the execution tracking record with a unique execution_id that
        can be used to query status later via GET /api/n8n/executions.
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        webhook_path = body.get("webhook_path", "").strip().strip("/")
        payload = body.get("payload", {})
        timeout = body.get("timeout", N8N_TIMEOUT)

        if not webhook_path:
            return {
                "status": "error",
                "message": "Missing required field: webhook_path",
            }, 400

        if not isinstance(payload, dict):
            return {
                "status": "error",
                "message": "payload must be a JSON object",
            }, 400

        execution_id = str(uuid.uuid4())

        # Inject Fusion metadata envelope (consistent with automation.py contract)
        enriched_payload = {
            "meta": {
                "version": "1.0",
                "request_id": execution_id,
                "sent_at": _now_iso(),
                "actor": {"type": "service", "id": "n8n-integration-bp"},
            },
            "data": payload,
        }

        url = f"{N8N_WEBHOOK_BASE}/{webhook_path}"

        try:
            logger.info("Triggering n8n webhook: %s [exec=%s]", url, execution_id)
            resp = requests.post(
                url,
                json=enriched_payload,
                headers=_outbound_headers(),
                timeout=timeout,
            )

            n8n_body = None
            try:
                n8n_body = resp.json()
            except ValueError:
                n8n_body = resp.text[:1000] if resp.text else None

            record = _record_execution(execution_id, webhook_path, payload)

            if resp.status_code < 400:
                record["status"] = "accepted"
                record["result"] = n8n_body
                logger.info("n8n accepted execution %s (HTTP %d)", execution_id, resp.status_code)
                return {
                    "status": "ok",
                    "message": "Workflow triggered",
                    "execution_id": execution_id,
                    "n8n_status": resp.status_code,
                    "n8n_response": n8n_body,
                }, 202
            else:
                record["status"] = "rejected"
                record["error"] = n8n_body
                logger.warning(
                    "n8n rejected execution %s (HTTP %d): %s",
                    execution_id, resp.status_code, n8n_body,
                )
                return {
                    "status": "error",
                    "message": "n8n rejected the webhook call",
                    "execution_id": execution_id,
                    "n8n_status": resp.status_code,
                    "n8n_response": n8n_body,
                }, 502

        except requests.ConnectionError:
            record = _record_execution(execution_id, webhook_path, payload)
            record["status"] = "failed"
            record["error"] = "Connection refused"
            return {
                "status": "error",
                "message": "Cannot reach n8n webhook endpoint",
                "execution_id": execution_id,
            }, 502

        except requests.Timeout:
            record = _record_execution(execution_id, webhook_path, payload)
            record["status"] = "timeout"
            record["error"] = f"Timed out after {timeout}s"
            return {
                "status": "error",
                "message": f"n8n webhook timed out after {timeout}s",
                "execution_id": execution_id,
            }, 504

        except Exception as exc:
            logger.exception("Unexpected error triggering n8n webhook")
            record = _record_execution(execution_id, webhook_path, payload)
            record["status"] = "error"
            record["error"] = str(exc)
            return {
                "status": "error",
                "message": str(exc),
                "execution_id": execution_id,
            }, 500

    @app.route("/api/n8n/callback", methods=["POST"])
    async def n8n_workflow_callback():
        """
        Receive execution results from n8n.

        n8n workflows call this endpoint to report completion, failure, or
        intermediate status updates. The request must carry a valid
        X-Fusion-Automation-Token (or X-N8N-Callback-Secret) header when
        N8N_CALLBACK_SECRET / FUSION_AUTOMATION_TOKEN is configured.

        Expected body:
            {
                "execution_id": "...",          # matches the request_id we sent
                "status": "completed|failed|running|approval_required",
                "result": { ... },              # optional result payload
                "error": "...",                 # optional error message
                "event_type": "...",            # optional event classification
                "resume_url": "..."             # optional n8n Wait-node resume URL
            }
        """
        from flask import request

        if not _verify_callback(request):
            logger.warning("Callback rejected: invalid or missing auth token")
            return {
                "status": "error",
                "message": "Unauthorized: invalid callback token",
            }, 401

        body = request.get_json(silent=True) or {}
        execution_id = body.get("execution_id", "")
        cb_status = body.get("status", "unknown")
        result = body.get("result")
        error = body.get("error")
        event_type = body.get("event_type", "callback")
        resume_url = body.get("resume_url")

        if not execution_id:
            return {
                "status": "error",
                "message": "Missing required field: execution_id",
            }, 400

        # Build an event record
        event = {
            "type": event_type,
            "status": cb_status,
            "received_at": _now_iso(),
            "result": result,
            "error": error,
        }
        if resume_url:
            event["resume_url"] = resume_url

        # Update existing execution or create a stub
        record = _executions.get(execution_id)
        if record:
            record["status"] = cb_status
            record["updated_at"] = _now_iso()
            record["events"].append(event)
            if result is not None:
                record["result"] = result
            if error is not None:
                record["error"] = error
        else:
            # We received a callback for an execution we did not trigger
            # (could be from a workflow started outside this integration).
            # Store it anyway for visibility.
            record = {
                "id": execution_id,
                "webhook_path": None,
                "status": cb_status,
                "triggered_at": None,
                "updated_at": _now_iso(),
                "payload_summary": {},
                "result": result,
                "error": error,
                "events": [event],
            }
            _executions[execution_id] = record

        logger.info(
            "Callback received for %s: status=%s event=%s",
            execution_id, cb_status, event_type,
        )

        return {
            "status": "accepted",
            "execution_id": execution_id,
            "recorded_status": cb_status,
        }, 202

    @app.route("/api/n8n/executions", methods=["GET"])
    async def n8n_get_executions():
        """
        Get tracked workflow execution statuses.

        Query params:
            ?status=completed       filter by status
            ?limit=50               max records to return (default 50)
            ?offset=0               pagination offset
        """
        from flask import request

        status_filter = request.args.get("status", "").strip()
        limit = min(int(request.args.get("limit", "50")), 500)
        offset = int(request.args.get("offset", "0"))

        records = list(_executions.values())

        # Sort by most recently updated first
        records.sort(key=lambda r: r.get("updated_at", ""), reverse=True)

        if status_filter:
            records = [r for r in records if r.get("status") == status_filter]

        total = len(records)
        page = records[offset: offset + limit]

        return {
            "status": "ok",
            "total": total,
            "offset": offset,
            "limit": limit,
            "executions": page,
        }

    @app.route("/api/n8n/executions/<execution_id>", methods=["GET"])
    async def n8n_get_execution(execution_id: str):
        """Get a single execution record by ID."""
        record = _executions.get(execution_id)
        if not record:
            return {
                "status": "error",
                "message": f"Execution {execution_id} not found",
            }, 404

        return {
            "status": "ok",
            "execution": record,
        }

    @app.route("/api/n8n/config", methods=["GET"])
    async def n8n_get_config():
        """
        Return current n8n integration config (no secrets exposed).
        Safe to call from the dashboard frontend.
        """
        return {
            "status": "ok",
            "config": {
                "n8n_base_url": N8N_BASE_URL,
                "n8n_webhook_base": N8N_WEBHOOK_BASE,
                "n8n_api_key_set": bool(N8N_API_KEY),
                "callback_secret_set": bool(N8N_CALLBACK_SECRET or FUSION_AUTOMATION_TOKEN),
                "fusion_webhook_token_set": bool(FUSION_WEBHOOK_TOKEN and FUSION_WEBHOOK_TOKEN != "dev-token"),
                "timeout_seconds": N8N_TIMEOUT,
                "tracked_executions": len(_executions),
            },
        }

    @app.route("/api/n8n/config", methods=["POST"])
    async def n8n_update_config():
        """
        Update n8n integration config at runtime (in-memory only).

        Accepts any subset of:
            {
                "n8n_base_url": "...",
                "n8n_webhook_base": "...",
                "n8n_api_key": "...",
                "callback_secret": "...",
                "fusion_webhook_token": "...",
                "timeout": 15
            }

        Changes take effect immediately but do NOT persist across restarts.
        For permanent changes, set the corresponding environment variables.
        """
        from flask import request

        global N8N_BASE_URL, N8N_WEBHOOK_BASE, N8N_API_KEY
        global N8N_CALLBACK_SECRET, FUSION_WEBHOOK_TOKEN, N8N_TIMEOUT

        body = request.get_json(silent=True) or {}
        updated = []

        if "n8n_base_url" in body:
            N8N_BASE_URL = body["n8n_base_url"].rstrip("/")
            updated.append("n8n_base_url")

        if "n8n_webhook_base" in body:
            N8N_WEBHOOK_BASE = body["n8n_webhook_base"].rstrip("/")
            updated.append("n8n_webhook_base")
        elif "n8n_base_url" in body and "n8n_webhook_base" not in body:
            # Auto-derive webhook base when only base_url changes
            N8N_WEBHOOK_BASE = f"{N8N_BASE_URL}/webhook"
            updated.append("n8n_webhook_base (auto-derived)")

        if "n8n_api_key" in body:
            N8N_API_KEY = body["n8n_api_key"]
            updated.append("n8n_api_key")

        if "callback_secret" in body:
            N8N_CALLBACK_SECRET = body["callback_secret"]
            updated.append("callback_secret")

        if "fusion_webhook_token" in body:
            FUSION_WEBHOOK_TOKEN = body["fusion_webhook_token"]
            updated.append("fusion_webhook_token")

        if "timeout" in body:
            try:
                N8N_TIMEOUT = max(1, min(int(body["timeout"]), 300))
                updated.append("timeout")
            except (TypeError, ValueError):
                return {
                    "status": "error",
                    "message": "timeout must be an integer between 1 and 300",
                }, 400

        if not updated:
            return {
                "status": "noop",
                "message": "No recognised config fields provided",
            }

        logger.info("n8n config updated: %s", ", ".join(updated))

        return {
            "status": "ok",
            "message": "Config updated (runtime only, not persisted)",
            "updated_fields": updated,
        }

    logger.info("n8n workflow integration API routes registered")
