"""
Batch Processing API V1 — REST endpoints at /batch/v1/*.
"""

import logging
from typing import Any

logger = logging.getLogger("FusionAPI.Batch")


def register_batch_routes(app: Any):
    """Register batch processing REST API routes."""
    from flask import jsonify, request

    @app.route("/batch/v1/submit", methods=["POST"])
    async def batch_submit():
        """Submit a batch of requests."""
        from python.batch.engine import get_batch_engine, BatchRequest, BatchConfig, BatchEndpoint
        data = request.get_json(force=True)

        requests_data = data.get("requests", [])
        batch_requests = [
            BatchRequest(
                custom_id=r.get("custom_id", f"req_{i}"),
                endpoint=r.get("endpoint", "chat_completions"),
                body=r.get("body", {}),
                metadata=r.get("metadata", {}),
            )
            for i, r in enumerate(requests_data)
        ]

        config = BatchConfig(
            endpoint=BatchEndpoint(data.get("endpoint", "chat_completions")),
            provider=data.get("provider", ""),
            model=data.get("model", ""),
            max_concurrent=data.get("max_concurrent", 10),
            priority=data.get("priority", 0),
            scheduled_at=data.get("scheduled_at"),
        )

        engine = get_batch_engine()
        job = await engine.submit(batch_requests, config)

        # Start processing in background
        import asyncio
        asyncio.ensure_future(engine.process_batch(job.config.batch_id))

        return jsonify(engine.get_status(job.config.batch_id))

    @app.route("/batch/v1/status/<batch_id>", methods=["GET"])
    def batch_status(batch_id: str):
        from python.batch.engine import get_batch_engine
        engine = get_batch_engine()
        status = engine.get_status(batch_id)
        if not status:
            return jsonify({"error": "Batch not found"}), 404
        return jsonify(status)

    @app.route("/batch/v1/results/<batch_id>", methods=["GET"])
    def batch_results(batch_id: str):
        from python.batch.engine import get_batch_engine
        engine = get_batch_engine()
        results = engine.get_results(batch_id)
        if results is None:
            return jsonify({"error": "Batch not found"}), 404
        return jsonify({"batch_id": batch_id, "results": results})

    @app.route("/batch/v1/cancel/<batch_id>", methods=["POST"])
    def batch_cancel(batch_id: str):
        from python.batch.engine import get_batch_engine
        engine = get_batch_engine()
        ok = engine.cancel(batch_id)
        return jsonify({"cancelled": ok})

    @app.route("/batch/v1/jobs", methods=["GET"])
    def batch_list_jobs():
        from python.batch.engine import get_batch_engine
        engine = get_batch_engine()
        status_filter = request.args.get("status")
        return jsonify({"jobs": engine.list_jobs(status_filter)})

    logger.info("Batch V1 routes registered")
