"""
Audit Logging API — REST endpoints for querying, exporting, and inspecting audit logs.

Provides HTTP endpoints for browsing structured audit logs across all
categories (agent_action, tool_call, deployment, security, workflow, mcp, stitch).
"""

import logging
import os
import time
from typing import Any, Dict

logger = logging.getLogger("FusionAuditAPI")


def register_audit_routes(app):
    """Register audit logging API routes."""

    from python.audit_logger import get_audit_logger, VALID_CATEGORIES

    audit = get_audit_logger()

    @app.route("/api/audit/logs", methods=["GET"])
    async def audit_query_logs():
        """Query audit logs with optional filters.

        Query params:
            category — filter by log category
            start    — epoch timestamp lower bound
            end      — epoch timestamp upper bound
            actor    — filter by actor name
            limit    — max entries to return (default 200)
        """
        from flask import request
        category = request.args.get("category")
        start = request.args.get("start")
        end = request.args.get("end")
        actor = request.args.get("actor")
        limit = int(request.args.get("limit", 200))

        entries = audit.query(
            category=category,
            start=float(start) if start else None,
            end=float(end) if end else None,
            actor=actor,
            limit=limit,
        )
        return {
            "logs": entries,
            "count": len(entries),
            "limit": limit,
            "categories": list(VALID_CATEGORIES),
        }

    @app.route("/api/audit/logs/<category>", methods=["GET"])
    async def audit_category_logs(category: str):
        """Get logs for a specific category."""
        from flask import request
        if category not in VALID_CATEGORIES:
            return {
                "error": f"Invalid category '{category}'. Must be one of: {list(VALID_CATEGORIES)}"
            }, 400
        limit = int(request.args.get("limit", 200))
        entries = audit.get_category_logs(category, limit=limit)
        return {
            "logs": entries,
            "count": len(entries),
            "category": category,
        }

    @app.route("/api/audit/stats", methods=["GET"])
    async def audit_stats():
        """Get audit log statistics across all categories."""
        return audit.stats()

    @app.route("/api/audit/export", methods=["POST"])
    async def audit_export():
        """Export audit logs to a file.

        JSON body:
            format   — "json" or "csv" (default "json")
            category — optional category filter
            start    — optional epoch start
            end      — optional epoch end
            filename — optional output filename (written under logs/audit/exports/)
        """
        from flask import request
        data = request.json if hasattr(request, "json") else {}
        fmt = data.get("format", "json").lower()
        category = data.get("category")
        start = data.get("start")
        end = data.get("end")
        filename = data.get("filename")

        if fmt not in ("json", "csv"):
            return {"error": "Format must be 'json' or 'csv'"}, 400

        export_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "logs",
            "audit",
            "exports",
        )
        os.makedirs(export_dir, exist_ok=True)

        if not filename:
            ts = int(time.time())
            cat_label = category or "all"
            filename = f"audit_export_{cat_label}_{ts}.{fmt}"

        output_path = os.path.join(export_dir, filename)

        kwargs = {
            "output_path": output_path,
            "category": category,
            "start": float(start) if start else None,
            "end": float(end) if end else None,
        }

        if fmt == "csv":
            count = audit.export_csv(**kwargs)
        else:
            count = audit.export_json(**kwargs)

        return {
            "status": "exported",
            "format": fmt,
            "entries": count,
            "path": output_path,
        }

    logger.info("Audit logging API routes registered")
