"""
CLI Monitor API routes — /api/cli/*
Provides endpoints for the CLI Monitor dashboard tab.
"""

import json
from flask import Flask, request, jsonify
from agent import AgentContext


def _get_daemon():
    """Get the CLI Monitor daemon singleton."""
    from python.cli_monitor.daemon import CLIMonitorDaemon
    daemon = CLIMonitorDaemon.get_instance()
    if daemon:
        return daemon
    # Fallback: check agent 0 data (legacy path)
    try:
        ctx = AgentContext.first()
        if not ctx:
            return None
        agent = getattr(ctx, "root_agent", None) or ctx.get_agent()
        if not agent:
            return None
        return agent.get_data("_cli_monitor_daemon")
    except Exception:
        return None


def register_cli_monitor_routes(app: Flask):
    """Register all /api/cli/* routes."""

    @app.route("/api/cli/status", methods=["GET"])
    def cli_status():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"running": False, "error": "CLI Monitor not started"}), 200
        return jsonify(daemon.get_status())

    @app.route("/api/cli/providers", methods=["GET"])
    def cli_providers():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"providers": [], "error": "CLI Monitor not started"}), 200
        providers = daemon.ranker.get_available_providers()
        return jsonify({"providers": providers})

    @app.route("/api/cli/providers/<name>/test", methods=["POST"])
    def cli_provider_test(name):
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        # Check if provider has a valid key
        has_key = daemon.ranker._has_key(name)
        return jsonify({
            "provider": name,
            "success": has_key,
            "message": "API key valid" if has_key else "API key missing or invalid",
        })

    @app.route("/api/cli/book", methods=["GET"])
    def cli_book():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"chapters": [], "todos": [], "error": "CLI Monitor not started"}), 200
        return jsonify(daemon.book.get_all())

    @app.route("/api/cli/book/todos", methods=["GET"])
    def cli_book_todos():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"todos": []}), 200
        return jsonify({"todos": daemon.book.get_pending_todos()})

    @app.route("/api/cli/book/todos/<todo_id>/done", methods=["POST"])
    def cli_book_todo_done(todo_id):
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        data = request.get_json(silent=True) or {}
        resolution = data.get("resolution", "Marked done from dashboard")
        result = daemon.book.mark_todo_done(todo_id, resolution)
        return jsonify({"success": result})

    @app.route("/api/cli/book/search", methods=["POST"])
    def cli_book_search():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"results": []}), 200
        data = request.get_json(silent=True) or {}
        query = data.get("query", "")
        results = daemon.book.search(query) if query else []
        return jsonify({"results": results})

    @app.route("/api/cli/book/cleanup", methods=["POST"])
    def cli_book_cleanup():
        """Bulk-resolve all stale open problems and purge noise entries."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        count = daemon.book.bulk_resolve_stale(
            "Bulk-resolved via API cleanup"
        )
        try:
            daemon.book.regenerate_markdown()
        except Exception:
            pass
        return jsonify({"success": True, "resolved": count, "open_problems": daemon.book.get_stats()["open_problems"]})

    @app.route("/api/cli/agents", methods=["GET"])
    def cli_agents():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"active": [], "history": []}), 200
        return jsonify(daemon.get_agents())

    @app.route("/api/cli/agents/dispatch", methods=["POST"])
    def cli_agents_dispatch():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        data = request.get_json(silent=True) or {}
        provider = data.get("provider", "anthropic")
        task = data.get("task", "")
        if not task:
            return jsonify({"success": False, "error": "Task description required"}), 400
        result = daemon.dispatch_manual(provider, task)
        return jsonify({"success": True, **result})

    @app.route("/api/cli/dispatch/status", methods=["GET"])
    def cli_dispatch_status():
        """Rate limit cooldowns, costs, and active dispatch info."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"error": "CLI Monitor not started"}), 200
        return jsonify(daemon.get_dispatch_status())

    @app.route("/api/cli/dispatch/history", methods=["GET"])
    def cli_dispatch_history():
        """Historical dispatch results with LLM outputs."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"history": []}), 200
        limit = request.args.get("limit", 50, type=int)
        return jsonify({"history": daemon.get_dispatch_history(limit)})

    @app.route("/api/cli/dispatch/test", methods=["POST"])
    def cli_dispatch_test():
        """Inject a test problem to trigger auto-dispatch pipeline."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        data = request.get_json(silent=True) or {}
        problem_text = data.get("problem", "Test: Agent response latency exceeds 30 seconds — possible LiteLLM timeout or Ollama model swap bottleneck")
        severity = data.get("severity", "high")
        # Add as open problem in the book (pass as dict so severity is extracted)
        pid = daemon.book.add_problem({"message": problem_text, "severity": severity}, context="manual_test_inject")
        # Also queue an event so the daemon picks it up in next tick
        import asyncio
        try:
            daemon.event_queue.put_nowait({
                "type": "error",
                "response": problem_text,
                "direction": "out",
                "tool_name": "test_inject",
            })
        except asyncio.QueueFull:
            pass
        return jsonify({"success": True, "problem_id": pid, "message": "Problem injected — daemon will auto-dispatch on next tick (~10s)"})

    @app.route("/api/cli/traffic", methods=["GET"])
    def cli_traffic():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"stats": {}, "recent": [], "anomalies": []}), 200
        return jsonify(daemon.get_traffic())

    @app.route("/api/cli/traffic/stats", methods=["GET"])
    def cli_traffic_stats():
        daemon = _get_daemon()
        if not daemon:
            return jsonify({}), 200
        return jsonify(daemon.traffic.get_stats())

    @app.route("/api/cli/config", methods=["POST"])
    def cli_config():
        from python.helpers import settings as settings_module
        data = request.get_json(silent=True) or {}

        # Only allow updating cli_monitor_* keys
        updates = {}
        for key, value in data.items():
            if key.startswith("cli_monitor_"):
                updates[key] = value

        if updates:
            settings_module.set_settings_delta(updates)
            return jsonify({"success": True, "updated": list(updates.keys())})
        return jsonify({"success": False, "error": "No valid cli_monitor_ keys provided"}), 400

    @app.route("/api/cli/config", methods=["GET"])
    def cli_config_get():
        from python.helpers import settings as settings_module
        cfg = settings_module.get_settings()
        cli_config = {k: v for k, v in cfg.items() if k.startswith("cli_monitor_")}
        return jsonify(cli_config)

    # ── Provider Models endpoints ──────────────────────────────────

    @app.route("/api/cli/providers/models", methods=["GET"])
    def cli_provider_models_all():
        """Get models for ALL providers (Ollama auto-detected live)."""
        daemon = _get_daemon()
        if not daemon:
            # Fallback: create a standalone ranker
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
            return jsonify({
                "providers": ranker.get_all_provider_models(),
                "selected": ranker.get_selected_models(),
            })
        return jsonify({
            "providers": daemon.ranker.get_all_provider_models(),
            "selected": daemon.ranker.get_selected_models(),
        })

    @app.route("/api/cli/providers/<name>/models", methods=["GET"])
    def cli_provider_models(name):
        """Get models for a specific provider."""
        daemon = _get_daemon()
        if not daemon:
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
            return jsonify({"provider": name, "models": ranker.get_provider_models(name)})
        return jsonify({
            "provider": name,
            "models": daemon.ranker.get_provider_models(name),
        })

    @app.route("/api/cli/providers/models/select", methods=["POST"])
    def cli_provider_models_select():
        """Save selected models per provider. Body: {provider: [model_id, ...]}"""
        from python.helpers import settings as settings_module
        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({"success": False, "error": "No selection data"}), 400
        # Merge with existing selections
        cfg = settings_module.get_settings()
        current = cfg.get("cli_monitor_selected_models", {})
        if not isinstance(current, dict):
            current = {}
        for provider, model_ids in data.items():
            if isinstance(model_ids, list):
                current[provider] = model_ids
        settings_module.set_settings_delta({"cli_monitor_selected_models": current})
        return jsonify({"success": True, "selected": current})

    @app.route("/api/cli/providers/models/selected", methods=["GET"])
    def cli_provider_models_selected():
        """Get currently selected models."""
        from python.helpers import settings as settings_module
        cfg = settings_module.get_settings()
        return jsonify(cfg.get("cli_monitor_selected_models", {}))

    @app.route("/api/cli/providers/ollama/refresh", methods=["POST"])
    def cli_ollama_refresh():
        """Force refresh Ollama model list."""
        daemon = _get_daemon()
        if daemon:
            daemon.ranker.invalidate_ollama_cache()
            models = daemon.ranker.get_provider_models("ollama")
        else:
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
            ranker.invalidate_ollama_cache()
            models = ranker.get_provider_models("ollama")
        return jsonify({"success": True, "count": len(models), "models": models})

    @app.route("/api/cli/providers/fallback", methods=["GET"])
    def cli_fallback_chain():
        """Get the full fallback chain for a task type."""
        task_type = request.args.get("task", "chat")
        daemon = _get_daemon()
        if not daemon:
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
            return jsonify({"chain": ranker.get_fallback_chain(task_type)})
        return jsonify({"chain": daemon.ranker.get_fallback_chain(task_type)})

    @app.route("/api/cli/ollama/status", methods=["GET"])
    def cli_ollama_status():
        """Proxy Ollama status for sidebar (avoids CORS)."""
        import urllib.request
        try:
            host = request.args.get("host", "http://localhost:11434")
            r = urllib.request.urlopen(f"{host}/api/tags", timeout=3)
            data = json.loads(r.read())
            models = data.get("models", [])
            return jsonify({"ok": True, "count": len(models), "models": [m["name"] for m in models]})
        except Exception:
            return jsonify({"ok": False, "count": 0, "models": []})

    # ── Anti-Gaming / Collusion Detection endpoints ────────────

    @app.route("/api/cli/anti-gaming/status", methods=["GET"])
    def cli_anti_gaming_status():
        """Get anti-gaming system status and summary."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"enabled": False, "error": "CLI Monitor not started"}), 200
        return jsonify(daemon.anti_gaming.get_status())

    @app.route("/api/cli/anti-gaming/violations", methods=["GET"])
    def cli_anti_gaming_violations():
        """Get recent violations list."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"violations": []}), 200
        limit = request.args.get("limit", 50, type=int)
        return jsonify({"violations": daemon.anti_gaming.get_recent_violations(limit)})

    @app.route("/api/cli/anti-gaming/risk-scores", methods=["GET"])
    def cli_anti_gaming_risk_scores():
        """Get risk assessment for all tracked agents."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"agents": []}), 200
        return jsonify({"agents": daemon.anti_gaming.get_agent_risk_scores()})

    @app.route("/api/cli/anti-gaming/rules", methods=["GET"])
    def cli_anti_gaming_rules():
        """Get all 16 anti-gaming rules and their details."""
        from python.cli_monitor.anti_gaming import RULES
        rules_list = [
            {"id": rule_id, **rule_data}
            for rule_id, rule_data in RULES.items()
        ]
        return jsonify({"rules": rules_list, "total": len(rules_list)})

    @app.route("/api/cli/anti-gaming/scan", methods=["POST"])
    def cli_anti_gaming_scan():
        """Trigger a manual anti-gaming scan."""
        daemon = _get_daemon()
        if not daemon:
            return jsonify({"success": False, "error": "CLI Monitor not started"}), 200
        violations = daemon.anti_gaming.run_full_scan()
        # Feed into Book
        for v in violations:
            daemon.book.add_problem(
                f"[{v.rule_id}] {v.description}",
                context="manual_anti_gaming_scan"
            )
        return jsonify({
            "success": True,
            "violations_found": len(violations),
            "violations": daemon.anti_gaming.get_recent_violations(len(violations)),
        })
