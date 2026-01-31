"""
Vercel Deployment Integration
Bridges Fusion Swarms dashboard <-> Vercel deployment API.

Architecture:
  - Flask backend proxies dashboard requests to Vercel REST API v6
  - Supports project listing, deployment triggers, domain management,
    environment variable inspection, and build log retrieval
  - Token-based auth via VERCEL_TOKEN environment variable

Security:
  - VERCEL_TOKEN is never exposed to the frontend
  - Environment variable values are never returned (names only)
  - Rate-limit headers from Vercel are forwarded to the caller
"""

import requests
import os
import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger("FusionVercel")

# ---------------------------------------------------------------------------
# Configuration (from environment or sensible defaults)
# ---------------------------------------------------------------------------
VERCEL_TOKEN = os.getenv("VERCEL_TOKEN", "")
VERCEL_API = "https://api.vercel.com"
VERCEL_TEAM_ID = os.getenv("VERCEL_TEAM_ID", "")

# Default timeout (seconds) for outbound HTTP calls to Vercel
VERCEL_TIMEOUT = int(os.getenv("VERCEL_TIMEOUT", "20"))


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _headers() -> dict:
    """Headers sent on every request from this backend to Vercel."""
    return {
        "Authorization": f"Bearer {VERCEL_TOKEN}",
        "Content-Type": "application/json",
    }


def _team_params() -> dict:
    """Return query params dict with teamId if configured."""
    if VERCEL_TEAM_ID:
        return {"teamId": VERCEL_TEAM_ID}
    return {}


def _check_token():
    """
    Return a JSON error response tuple if the token is missing,
    or None if the token is present.
    """
    if not VERCEL_TOKEN:
        return {
            "status": "error",
            "message": "VERCEL_TOKEN is not configured",
            "hint": "Set VERCEL_TOKEN in your environment to enable Vercel integration",
        }, 401
    return None


def _forward_rate_limits(vercel_resp) -> dict:
    """
    Extract Vercel rate-limit headers and return them as a dict
    for inclusion in our response payload.
    """
    rl = {}
    for key in ("X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"):
        val = vercel_resp.headers.get(key)
        if val is not None:
            rl[key.lower()] = val
    return rl


def _vercel_get(path: str, params: dict | None = None, timeout: int | None = None) -> requests.Response:
    """
    Perform a GET request to the Vercel API.
    Automatically injects team params and auth headers.
    """
    merged_params = {**_team_params(), **(params or {})}
    return requests.get(
        f"{VERCEL_API}{path}",
        headers=_headers(),
        params=merged_params,
        timeout=timeout or VERCEL_TIMEOUT,
    )


def _vercel_post(path: str, body: dict | None = None, params: dict | None = None, timeout: int | None = None) -> requests.Response:
    """
    Perform a POST request to the Vercel API.
    Automatically injects team params and auth headers.
    """
    merged_params = {**_team_params(), **(params or {})}
    return requests.post(
        f"{VERCEL_API}{path}",
        headers=_headers(),
        json=body or {},
        params=merged_params,
        timeout=timeout or VERCEL_TIMEOUT,
    )


def _handle_vercel_error(exc: Exception, context: str) -> tuple:
    """Standardised error handling for Vercel API calls."""
    if isinstance(exc, requests.HTTPError):
        status = exc.response.status_code if exc.response is not None else 502
        body = None
        try:
            body = exc.response.json() if exc.response is not None else None
        except ValueError:
            body = exc.response.text[:500] if exc.response is not None else None

        # Surface rate-limit errors clearly
        if status == 429:
            return {
                "status": "rate_limited",
                "message": "Vercel API rate limit exceeded",
                "vercel_response": body,
                "rate_limits": _forward_rate_limits(exc.response) if exc.response else {},
                "checked_at": _now_iso(),
            }, 429

        return {
            "status": "error",
            "message": f"Vercel API error during {context}",
            "vercel_status": status,
            "vercel_response": body,
        }, 502

    if isinstance(exc, requests.ConnectionError):
        return {
            "status": "error",
            "message": "Cannot reach Vercel API",
        }, 502

    if isinstance(exc, requests.Timeout):
        return {
            "status": "error",
            "message": f"Vercel API timed out after {VERCEL_TIMEOUT}s",
        }, 504

    logger.exception("Unexpected error: %s", context)
    return {
        "status": "error",
        "message": str(exc),
    }, 500


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_vercel_routes(app):
    """Register Vercel deployment integration API routes."""

    @app.route("/api/vercel/status", methods=["GET"])
    async def vercel_status():
        """
        Check Vercel connectivity and auth status.
        Calls /v2/user to verify the token is valid and returns account info.
        """
        token_err = _check_token()
        if token_err:
            return {
                "status": "unconfigured",
                "connected": False,
                "message": "VERCEL_TOKEN is not set",
                "checked_at": _now_iso(),
            }

        try:
            resp = _vercel_get("/v2/user")
            rate_limits = _forward_rate_limits(resp)

            if resp.status_code == 200:
                user_data = resp.json().get("user", {})
                return {
                    "status": "ok",
                    "connected": True,
                    "user": {
                        "username": user_data.get("username"),
                        "email": user_data.get("email"),
                        "name": user_data.get("name"),
                        "id": user_data.get("id"),
                    },
                    "team_id": VERCEL_TEAM_ID or None,
                    "rate_limits": rate_limits,
                    "checked_at": _now_iso(),
                }

            if resp.status_code == 403 or resp.status_code == 401:
                return {
                    "status": "auth_failed",
                    "connected": False,
                    "message": "VERCEL_TOKEN is invalid or expired",
                    "vercel_status": resp.status_code,
                    "rate_limits": rate_limits,
                    "checked_at": _now_iso(),
                }

            resp.raise_for_status()

        except Exception as exc:
            if isinstance(exc, (requests.ConnectionError, requests.Timeout)):
                return {
                    "status": "unreachable",
                    "connected": False,
                    "message": str(exc),
                    "checked_at": _now_iso(),
                }
            return _handle_vercel_error(exc, "status check")

    @app.route("/api/vercel/projects", methods=["GET"])
    async def vercel_list_projects():
        """
        List Vercel projects.
        Query params: limit (default 20), from (pagination cursor).
        """
        from flask import request

        token_err = _check_token()
        if token_err:
            return token_err

        try:
            limit = min(int(request.args.get("limit", "20")), 100)
            params = {"limit": limit}
            cursor = request.args.get("from")
            if cursor:
                params["from"] = cursor

            resp = _vercel_get("/v9/projects", params=params)
            resp.raise_for_status()
            data = resp.json()

            projects = []
            for p in data.get("projects", []):
                projects.append({
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "framework": p.get("framework"),
                    "created_at": p.get("createdAt"),
                    "updated_at": p.get("updatedAt"),
                    "latest_deployments": [
                        {
                            "id": d.get("id"),
                            "url": d.get("url"),
                            "state": d.get("state"),
                            "created_at": d.get("createdAt"),
                            "target": d.get("target"),
                        }
                        for d in (p.get("latestDeployments") or [])[:3]
                    ],
                    "targets": {
                        k: {
                            "id": v.get("id") if isinstance(v, dict) else None,
                            "url": v.get("url") if isinstance(v, dict) else None,
                        }
                        for k, v in (p.get("targets") or {}).items()
                    } if p.get("targets") else {},
                })

            return {
                "status": "ok",
                "count": len(projects),
                "projects": projects,
                "pagination": data.get("pagination"),
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, "list projects")

    @app.route("/api/vercel/deployments", methods=["GET"])
    async def vercel_list_deployments():
        """
        List recent deployments.
        Query params:
            project  - project name or ID (optional)
            limit    - max records (default 20, max 100)
            target   - "production" or "preview" (optional)
            state    - filter by state e.g. "READY", "ERROR" (optional)
            from     - pagination cursor (optional)
        """
        from flask import request

        token_err = _check_token()
        if token_err:
            return token_err

        try:
            limit = min(int(request.args.get("limit", "20")), 100)
            params = {"limit": limit}

            project = request.args.get("project")
            if project:
                params["projectId"] = project

            target = request.args.get("target")
            if target:
                params["target"] = target

            state = request.args.get("state")
            if state:
                params["state"] = state.upper()

            cursor = request.args.get("from")
            if cursor:
                params["from"] = cursor

            resp = _vercel_get("/v6/deployments", params=params)
            resp.raise_for_status()
            data = resp.json()

            deployments = []
            for d in data.get("deployments", []):
                deployments.append({
                    "id": d.get("uid"),
                    "name": d.get("name"),
                    "url": d.get("url"),
                    "state": d.get("state"),
                    "target": d.get("target"),
                    "created_at": d.get("created"),
                    "ready_at": d.get("ready"),
                    "source": d.get("source"),
                    "meta": {
                        "git_commit_sha": (d.get("meta") or {}).get("githubCommitSha"),
                        "git_commit_message": (d.get("meta") or {}).get("githubCommitMessage"),
                        "git_branch": (d.get("meta") or {}).get("githubCommitRef"),
                    },
                    "inspectorUrl": d.get("inspectorUrl"),
                })

            return {
                "status": "ok",
                "count": len(deployments),
                "deployments": deployments,
                "pagination": data.get("pagination"),
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, "list deployments")

    @app.route("/api/vercel/deploy", methods=["POST"])
    async def vercel_trigger_deployment():
        """
        Trigger a new deployment.

        Request body:
            {
                "project": "my-project",                    # required: project name or ID
                "target": "production" | "preview",         # optional, default "production"
                "ref": "main",                              # optional: git ref / branch
                "gitSource": {                              # optional: full git source override
                    "type": "github",
                    "repo": "owner/repo",
                    "ref": "main"
                }
            }

        Uses the Vercel v13 deployments API to create a new deployment.
        For git-based deployments, a deploy hook or gitSource must be provided.
        """
        from flask import request

        token_err = _check_token()
        if token_err:
            return token_err

        body = request.get_json(silent=True) or {}
        project = body.get("project", "").strip()
        target = body.get("target", "production")
        ref = body.get("ref", "main")
        git_source = body.get("gitSource")

        if not project:
            return {
                "status": "error",
                "message": "Missing required field: project",
            }, 400

        if target not in ("production", "preview"):
            return {
                "status": "error",
                "message": "target must be 'production' or 'preview'",
            }, 400

        try:
            # Build the deployment payload
            deploy_body = {
                "name": project,
                "target": target,
            }

            if git_source:
                deploy_body["gitSource"] = git_source
            elif ref:
                # If no explicit gitSource, set gitMetadata for branch tracking
                deploy_body["gitMetadata"] = {
                    "remoteUrl": "",  # Vercel infers from project config
                    "commitRef": ref,
                }

            logger.info(
                "Triggering Vercel deployment: project=%s target=%s ref=%s",
                project, target, ref,
            )

            resp = _vercel_post("/v13/deployments", body=deploy_body, timeout=30)
            rate_limits = _forward_rate_limits(resp)

            if resp.status_code in (200, 201):
                data = resp.json()
                return {
                    "status": "ok",
                    "message": "Deployment triggered",
                    "deployment": {
                        "id": data.get("id"),
                        "url": data.get("url"),
                        "state": data.get("readyState") or data.get("state"),
                        "target": target,
                        "created_at": data.get("createdAt"),
                        "inspectorUrl": data.get("inspectorUrl"),
                    },
                    "rate_limits": rate_limits,
                }, 202
            else:
                vercel_body = None
                try:
                    vercel_body = resp.json()
                except ValueError:
                    vercel_body = resp.text[:500]

                return {
                    "status": "error",
                    "message": "Vercel rejected the deployment request",
                    "vercel_status": resp.status_code,
                    "vercel_response": vercel_body,
                    "rate_limits": rate_limits,
                }, 502

        except Exception as exc:
            return _handle_vercel_error(exc, "trigger deployment")

    @app.route("/api/vercel/deployments/<deploy_id>", methods=["GET"])
    async def vercel_get_deployment(deploy_id: str):
        """
        Get deployment details and status.
        Returns comprehensive information about a single deployment.
        """
        token_err = _check_token()
        if token_err:
            return token_err

        try:
            resp = _vercel_get(f"/v13/deployments/{deploy_id}")
            resp.raise_for_status()
            d = resp.json()

            deployment = {
                "id": d.get("id"),
                "name": d.get("name"),
                "url": d.get("url"),
                "state": d.get("readyState"),
                "target": d.get("target"),
                "created_at": d.get("createdAt"),
                "building_at": d.get("buildingAt"),
                "ready_at": d.get("ready"),
                "source": d.get("source"),
                "inspectorUrl": d.get("inspectorUrl"),
                "meta": {
                    "git_commit_sha": (d.get("meta") or {}).get("githubCommitSha"),
                    "git_commit_message": (d.get("meta") or {}).get("githubCommitMessage"),
                    "git_branch": (d.get("meta") or {}).get("githubCommitRef"),
                    "git_repo": (d.get("meta") or {}).get("githubRepo"),
                },
                "alias_assigned": d.get("aliasAssigned"),
                "alias_error": d.get("aliasError"),
                "routes": d.get("routes"),
                "regions": d.get("regions"),
                "functions": d.get("functions"),
                "error_code": d.get("errorCode"),
                "error_message": d.get("errorMessage"),
            }

            return {
                "status": "ok",
                "deployment": deployment,
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, f"get deployment {deploy_id}")

    @app.route("/api/vercel/domains", methods=["GET"])
    async def vercel_list_domains():
        """
        List configured domains.
        Query params:
            limit  - max records (default 20, max 100)
            since  - pagination timestamp (optional)
            until  - pagination timestamp (optional)
        """
        from flask import request

        token_err = _check_token()
        if token_err:
            return token_err

        try:
            limit = min(int(request.args.get("limit", "20")), 100)
            params = {"limit": limit}

            since = request.args.get("since")
            if since:
                params["since"] = since

            until_param = request.args.get("until")
            if until_param:
                params["until"] = until_param

            resp = _vercel_get("/v5/domains", params=params)
            resp.raise_for_status()
            data = resp.json()

            domains = []
            for d in data.get("domains", []):
                domains.append({
                    "name": d.get("name"),
                    "configured": d.get("configured"),
                    "verified": d.get("verified"),
                    "nameservers": d.get("intendedNameservers"),
                    "custom_nameservers": d.get("customNameservers"),
                    "created_at": d.get("createdAt"),
                    "expires_at": d.get("expiresAt"),
                    "renew": d.get("renew"),
                    "cdn_enabled": d.get("cdnEnabled"),
                })

            return {
                "status": "ok",
                "count": len(domains),
                "domains": domains,
                "pagination": data.get("pagination"),
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, "list domains")

    @app.route("/api/vercel/env", methods=["GET"])
    async def vercel_list_env_vars():
        """
        List environment variables for a project (names only, no values).
        Query params:
            project  - required: project name or ID
        """
        from flask import request

        token_err = _check_token()
        if token_err:
            return token_err

        project = request.args.get("project", "").strip()
        if not project:
            return {
                "status": "error",
                "message": "Missing required query param: project",
            }, 400

        try:
            resp = _vercel_get(f"/v9/projects/{project}/env")
            resp.raise_for_status()
            data = resp.json()

            env_vars = []
            for e in data.get("envs", []):
                env_vars.append({
                    "id": e.get("id"),
                    "key": e.get("key"),
                    "type": e.get("type"),
                    "target": e.get("target"),
                    "git_branch": e.get("gitBranch"),
                    "created_at": e.get("createdAt"),
                    "updated_at": e.get("updatedAt"),
                    # value is intentionally omitted for security
                })

            return {
                "status": "ok",
                "project": project,
                "count": len(env_vars),
                "env_vars": env_vars,
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, f"list env vars for {project}")

    @app.route("/api/vercel/logs/<deploy_id>", methods=["GET"])
    async def vercel_get_deploy_logs(deploy_id: str):
        """
        Get deployment build logs.
        Returns build output for a specific deployment.
        Query params:
            follow  - not supported in this proxy; logs are fetched once
        """
        token_err = _check_token()
        if token_err:
            return token_err

        try:
            # Use the events endpoint to retrieve build logs
            resp = _vercel_get(
                f"/v3/deployments/{deploy_id}/events",
                params={"direction": "forward", "limit": 500},
                timeout=30,
            )
            resp.raise_for_status()
            events = resp.json()

            # Events is typically a list of log line objects
            log_lines = []
            if isinstance(events, list):
                for event in events:
                    log_lines.append({
                        "timestamp": event.get("created"),
                        "type": event.get("type"),
                        "text": event.get("text") or event.get("payload", {}).get("text", ""),
                        "serial": event.get("serial"),
                    })
            elif isinstance(events, dict) and "events" in events:
                for event in events["events"]:
                    log_lines.append({
                        "timestamp": event.get("created"),
                        "type": event.get("type"),
                        "text": event.get("text") or event.get("payload", {}).get("text", ""),
                        "serial": event.get("serial"),
                    })

            return {
                "status": "ok",
                "deployment_id": deploy_id,
                "count": len(log_lines),
                "logs": log_lines,
                "rate_limits": _forward_rate_limits(resp),
            }

        except Exception as exc:
            return _handle_vercel_error(exc, f"get logs for {deploy_id}")

    @app.route("/api/vercel/config", methods=["GET"])
    async def vercel_get_config():
        """
        Return current Vercel integration config (no token exposed).
        Safe to call from the dashboard frontend.
        """
        return {
            "status": "ok",
            "config": {
                "vercel_api": VERCEL_API,
                "vercel_token_set": bool(VERCEL_TOKEN),
                "vercel_team_id": VERCEL_TEAM_ID or None,
                "timeout_seconds": VERCEL_TIMEOUT,
            },
        }

    @app.route("/api/vercel/config", methods=["POST"])
    async def vercel_update_config():
        """
        Update Vercel integration config at runtime (in-memory only).

        Accepts any subset of:
            {
                "vercel_token": "...",
                "vercel_team_id": "...",
                "timeout": 20
            }

        Changes take effect immediately but do NOT persist across restarts.
        For permanent changes, set the corresponding environment variables.
        """
        from flask import request

        global VERCEL_TOKEN, VERCEL_TEAM_ID, VERCEL_TIMEOUT

        body = request.get_json(silent=True) or {}
        updated = []

        if "vercel_token" in body:
            VERCEL_TOKEN = body["vercel_token"]
            updated.append("vercel_token")

        if "vercel_team_id" in body:
            VERCEL_TEAM_ID = body["vercel_team_id"]
            updated.append("vercel_team_id")

        if "timeout" in body:
            try:
                VERCEL_TIMEOUT = max(1, min(int(body["timeout"]), 300))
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

        logger.info("Vercel config updated: %s", ", ".join(updated))

        return {
            "status": "ok",
            "message": "Config updated (runtime only, not persisted)",
            "updated_fields": updated,
        }

    logger.info("Vercel deployment integration API routes registered")
