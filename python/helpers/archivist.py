"""
Memory Archivist — tri-model fallback for reliable memory archival.

Replaces the single-model call_utility_model() path that was timing out
on kimi-k2-turbo-preview, causing zero memories to be saved.

Fallback chain (speed-first):
  1. ollama/gemma3:4b       — local, 3.3GB, no network latency
  2. ollama/gemini-3-flash-preview:cloud — cloud via Ollama proxy, fast
  3. deepseek/deepseek-chat — API backup, different provider

Each tier gets a short timeout (default 3s). Worst case: 9s total.
"""

import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from python.helpers import settings as settings_module
from python.helpers.print_style import PrintStyle

_printer = PrintStyle(font_color="#FFD700", bold=True, padding=False)

# Singleton instance
_archivist: Optional["MemoryArchivist"] = None


@dataclass
class ModelStats:
    calls: int = 0
    successes: int = 0
    failures: int = 0
    total_latency_ms: float = 0.0

    @property
    def avg_latency_ms(self) -> float:
        return self.total_latency_ms / self.successes if self.successes else 0.0


class MemoryArchivist:
    """Singleton that handles all memory extraction LLM calls with fallback."""

    def __init__(self):
        self._stats: dict[str, ModelStats] = {}
        self._last_provider: str = ""
        self._last_model: str = ""

    def _build_fallback_chain(self) -> list[dict]:
        """Build the fallback chain from settings, with hardcoded defaults."""
        try:
            s = settings_module.get_settings()
            if not s.get("archivist_enabled", True):
                return []
            chain = []
            for tier in ("primary", "secondary", "tertiary"):
                provider = s.get(f"archivist_{tier}_provider", "")
                model = s.get(f"archivist_{tier}_model", "")
                if provider and model:
                    chain.append({"provider": provider, "model": model})
            if chain:
                return chain
        except Exception:
            pass

        # Hardcoded fallback if settings unavailable
        return [
            {"provider": "ollama", "model": "gemma3:4b"},
            {"provider": "ollama", "model": "gemini-3-flash-preview:cloud"},
            {"provider": "deepseek", "model": "deepseek-chat"},
        ]

    def _get_timeout(self) -> float:
        """Per-tier timeout in seconds."""
        try:
            s = settings_module.get_settings()
            return float(s.get("archivist_timeout", 3))
        except Exception:
            return 3.0

    def _record_result(self, provider: str, model: str, success: bool, latency_ms: float):
        key = f"{provider}/{model}"
        if key not in self._stats:
            self._stats[key] = ModelStats()
        stats = self._stats[key]
        stats.calls += 1
        if success:
            stats.successes += 1
            stats.total_latency_ms += latency_ms
        else:
            stats.failures += 1

    async def extract_memories(
        self,
        system: str,
        message: str,
        callback: Optional[Callable] = None,
    ) -> Optional[str]:
        """Extract memories using the tri-model fallback chain.

        Args:
            system: System prompt for the LLM.
            message: User/chat message to extract memories from.
            callback: Optional callback for streaming content (called once with full result).

        Returns:
            The LLM response string, or None if all tiers failed.
        """
        from python.cli_monitor.llm_dispatch import call_with_fallback

        chain = self._build_fallback_chain()
        if not chain:
            _printer.print("[Archivist] Disabled or no providers configured.")
            return None

        timeout = self._get_timeout()
        start = time.monotonic()

        result = await call_with_fallback(
            fallback_chain=chain,
            system=system,
            prompt=message,
            timeout=timeout,
        )

        elapsed_ms = (time.monotonic() - start) * 1000
        self._last_provider = result.provider
        self._last_model = result.model

        if result.success:
            content = result.content if isinstance(result.content, str) else str(result.content)
            self._record_result(result.provider, result.model, True, result.elapsed_ms)
            _printer.print(
                f"[Archivist] Success via {result.provider}/{result.model} "
                f"in {result.elapsed_ms:.0f}ms"
            )
            if callback and content:
                await callback(content)
            return content
        else:
            self._record_result(result.provider, result.model, False, result.elapsed_ms)
            _printer.print(
                f"[Archivist] All {len(chain)} tiers failed in {elapsed_ms:.0f}ms. "
                f"Last error: {result.error[:120]}"
            )
            return None

    def get_status(self) -> dict:
        """Return health/performance dict for monitoring."""
        chain = self._build_fallback_chain()
        return {
            "enabled": bool(chain),
            "chain": chain,
            "timeout_per_tier_s": self._get_timeout(),
            "last_provider": self._last_provider,
            "last_model": self._last_model,
            "stats": {
                key: {
                    "calls": s.calls,
                    "successes": s.successes,
                    "failures": s.failures,
                    "avg_latency_ms": round(s.avg_latency_ms, 1),
                }
                for key, s in self._stats.items()
            },
        }


def get_archivist() -> MemoryArchivist:
    """Module-level singleton getter."""
    global _archivist
    if _archivist is None:
        _archivist = MemoryArchivist()
    return _archivist
