from python.helpers.extension import Extension
from python.helpers import settings
from python.helpers.log import Log
from python.helpers.types import LoopData


class AutoModelSelector(Extension):
    """
    Auto-selects optimal models based on provider rankings and live error metrics.
    Runs on agent 0 only. On first iteration sets best models immediately,
    then re-evaluates every CHECK_INTERVAL iterations.

    Two modes:
    1. PROACTIVE — on startup, pick the highest-ranked provider that has an API key
    2. REACTIVE — on subsequent checks, switch away from providers with high error rates
    """

    CHECK_INTERVAL = 5
    ERROR_RATE_THRESHOLD = 0.3  # 30% error rate triggers reactive switch

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        if self.agent.number != 0:
            return

        counter = self.agent.get_data("_auto_model_counter") or 0
        self.agent.set_data("_auto_model_counter", counter + 1)

        cfg = settings.get_settings()
        if not cfg.get("cli_monitor_auto_fix", True):
            return

        first_run = counter == 0
        periodic = counter > 0 and counter % self.CHECK_INTERVAL == 0

        if not first_run and not periodic:
            return

        try:
            from python.cli_monitor.provider_ranker import ProviderRanker
            ranker = ProviderRanker()
        except Exception:
            return

        # Map: (task_type for ranker, provider key, model key)
        roles = [
            ("chat",   "chat_model_provider",    "chat_model_name"),
            ("coding", "util_model_provider",     "util_model_name"),
            ("vision", "browser_model_provider",  "browser_model_name"),
        ]

        changes = {}

        for task_type, prov_key, model_key in roles:
            current_provider = cfg.get(prov_key, "")
            current_model = cfg.get(model_key, "")

            # --- Check if current provider has errors (reactive) ---
            needs_switch = False
            if not first_run and current_model:
                try:
                    from python.helpers.model_router import get_model_router
                    router = get_model_router()
                    full_name = f"{current_provider}/{current_model}" if current_provider else current_model
                    metrics = router._model_metrics.get(full_name)
                    if metrics and metrics.error_rate > self.ERROR_RATE_THRESHOLD:
                        needs_switch = True
                        Log.info(
                            f"[AutoModel] {task_type} error rate "
                            f"{metrics.error_rate:.0%} on {current_provider}/{current_model}"
                        )
                except Exception:
                    pass

            # --- Proactive: on first run always evaluate best ---
            if first_run or needs_switch:
                best = ranker.get_best_provider(task_type)
                if not best:
                    continue

                new_provider = best.get("provider", "")
                new_model = best.get("model", "")

                # Only change if actually different
                if new_provider and new_model and (
                    new_provider != current_provider or new_model != current_model
                ):
                    changes[prov_key] = new_provider
                    changes[model_key] = new_model
                    Log.info(
                        f"[AutoModel] {task_type}: "
                        f"{current_provider}/{current_model} -> {new_provider}/{new_model}"
                    )

        if changes:
            settings.set_settings_delta(changes)
            Log.info(f"[AutoModel] Applied {len(changes)//2} model change(s)")
