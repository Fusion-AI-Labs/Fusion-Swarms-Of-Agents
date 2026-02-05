from python.helpers.extension import Extension
from python.helpers import settings
from python.helpers.log import Log


class AutoModelSelector(Extension):
    """
    Auto-selects optimal models based on provider health and performance.
    Runs on agent 0 only. Checks every N iterations (configurable).
    When a provider's error rate exceeds threshold, switches to the next-best.
    """

    CHECK_INTERVAL = 5  # Check every 5 message loop iterations
    ERROR_RATE_THRESHOLD = 0.3  # 30% error rate triggers switch

    async def execute(self, loop_data=None, **kwargs):
        # Only run on agent 0
        if self.agent.number != 0:
            return

        # Periodic check
        counter = self.agent.get_data("_auto_model_counter", 0)
        self.agent.set_data("_auto_model_counter", counter + 1)
        if counter % self.CHECK_INTERVAL != 0:
            return

        cfg = settings.get_settings()
        if not cfg.get("cli_monitor_auto_fix", True):
            return  # Auto-fix disabled by user

        try:
            from python.helpers.model_router import get_model_router
            router = get_model_router()
        except Exception:
            return  # Router not available

        changes = {}

        # Roles to check: (label, provider_setting_key, model_setting_key)
        roles = [
            ("chat", "chat_model_provider", "chat_model_name"),
            ("utility", "util_model_provider", "util_model_name"),
            ("browser", "browser_model_provider", "browser_model_name"),
        ]

        for role_label, prov_key, model_key in roles:
            current_provider = cfg.get(prov_key, "")
            current_model = cfg.get(model_key, "")

            if not current_model:
                continue

            # Check current model's health via router metrics
            full_model_name = f"{current_provider}/{current_model}" if current_provider else current_model
            metrics = router.get_model_metrics(full_model_name) if hasattr(router, "get_model_metrics") else None

            needs_switch = False
            if metrics:
                error_rate = getattr(metrics, "error_rate", 0)
                if error_rate > self.ERROR_RATE_THRESHOLD:
                    needs_switch = True
                    Log.info(f"[AutoModelSelector] {role_label} model {current_model} error rate {error_rate:.0%} > threshold")

            if not needs_switch:
                continue

            # Try to find a better provider via the CLI monitor ranker
            try:
                from python.cli_monitor.provider_ranker import ProviderRanker
                ranker = ProviderRanker()
                best = ranker.get_best_provider(role_label)
                if best and best.get("provider") and best["provider"] != current_provider:
                    changes[prov_key] = best["provider"]
                    if best.get("model"):
                        changes[model_key] = best["model"]
                    Log.info(f"[AutoModelSelector] Switching {role_label}: {current_provider}/{current_model} -> {best['provider']}/{best.get('model', '?')}")
            except Exception as e:
                Log.warning(f"[AutoModelSelector] Could not rank providers for {role_label}: {e}")

        if changes:
            settings.set_settings_delta(changes)
            # Emitter is called from _apply_settings automatically
