"""
Memory Manager API routes — /api/memory/manager/*

Provides health status, size info, and manual cleanup controls
for the memory management system.
"""

from flask import Flask, jsonify, request

def register_memory_manager_routes(app: Flask):
    """Register memory manager API routes."""

    @app.route("/api/memory/manager/health", methods=["GET"])
    async def memory_manager_health():
        """Get comprehensive memory health status."""
        from python.helpers.memory_manager import get_memory_manager

        try:
            manager = get_memory_manager()
            health = await manager.get_memory_health()

            return jsonify({
                "rust_available": health.rust_available,
                "faiss_available": health.faiss_available,
                "size_mb": health.size_info.total_mb if health.size_info else 0,
                "threshold_mb": health.size_info.threshold_mb if health.size_info else 2048,
                "at_limit": health.size_info.at_limit if health.size_info else False,
                "needs_cleanup": health.size_info.needs_cleanup if health.size_info else False,
                "errors": health.errors,
                "last_check": health.last_check
            })

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/memory/manager/size", methods=["GET"])
    async def memory_manager_size():
        """Get current memory size breakdown."""
        from python.helpers.memory_manager import get_memory_manager

        try:
            manager = get_memory_manager()
            size_info = await manager.check_memory_size()

            return jsonify({
                "rust_db_mb": size_info.rust_db_mb,
                "faiss_index_mb": size_info.faiss_index_mb,
                "total_mb": size_info.total_mb,
                "threshold_mb": size_info.threshold_mb,
                "cleanup_target_mb": size_info.cleanup_target_mb,
                "at_limit": size_info.at_limit,
                "needs_cleanup": size_info.needs_cleanup
            })

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/memory/manager/cleanup", methods=["POST"])
    async def memory_manager_cleanup():
        """Manually trigger memory cleanup."""
        from python.helpers.memory_manager import get_memory_manager

        try:
            data = request.get_json() or {}
            target_mb = float(data.get("target_mb", 500))

            manager = get_memory_manager()
            result = await manager.cleanup_old_memories(target_mb)

            return jsonify({
                "success": result["success"],
                "deleted_count": result["deleted_count"],
                "freed_mb": result["freed_mb"],
                "errors": result.get("errors", [])
            })

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/memory/manager/daemon/status", methods=["GET"])
    def memory_daemon_status():
        """Get memory daemon status."""
        from python.helpers.memory_daemon import is_daemon_running

        return jsonify({
            "running": is_daemon_running()
        })

    @app.route("/api/memory/manager/daemon/stop", methods=["POST"])
    def memory_daemon_stop():
        """Stop the memory daemon."""
        from python.helpers.memory_daemon import stop_memory_daemon

        try:
            stop_memory_daemon()
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/memory/manager/daemon/start", methods=["POST"])
    def memory_daemon_start():
        """Start the memory daemon."""
        from python.helpers.memory_daemon import start_memory_daemon
        from agent import AgentContext

        try:
            # Get agent 0
            contexts = AgentContext.all()
            if not contexts:
                return jsonify({"error": "No agent context available"}), 503

            agent = contexts[0].root_agent
            if not agent:
                return jsonify({"error": "No root agent available"}), 503

            start_memory_daemon(agent)
            return jsonify({"success": True})

        except Exception as e:
            return jsonify({"error": str(e)}), 500
