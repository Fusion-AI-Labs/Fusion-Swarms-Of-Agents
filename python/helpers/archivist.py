"""
Memory Archivist — tri-model fallback for reliable memory archival.

Extracts memories from agent conversations using fast LLM models, then
persists them to the Rust memory DB (SQLite + FTS5 on port 37778).

FAISS is disabled (SIGSEGV crashes from MKL threading). The Rust memory
system is the PRIMARY persistence layer. All extracted memories MUST be
written to Rust before any optional FAISS/consolidation path.

Fallback chain (speed-first, benchmarked 2026-02-07):
  1. ollama/phi3:mini                   — local, 2.2GB, ~316ms warm
  2. ollama/llama3.2:latest             — local, ~439ms
  3. ollama/devstral-small-2:24b-cloud  — cloud backup, ~660ms

Each tier gets a short timeout (default 5s). Worst case: ~1.4s total.
"""

import os
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from python.helpers import settings as settings_module
from python.helpers.print_style import PrintStyle

# Rust memory API config (same as _50_recall_memories.py)
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"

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

        # Hardcoded fallback if settings unavailable (benchmarked 2026-02-07)
        return [
            {"provider": "ollama", "model": "phi3:mini"},
            {"provider": "ollama", "model": "llama3.2:latest"},
            {"provider": "ollama", "model": "devstral-small-2:24b-cloud"},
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

    @staticmethod
    async def save_to_rust(
        text: str,
        obs_type: str = "discovery",
        title: str = "",
        session_id: str = "",
        concepts: Optional[list[str]] = None,
    ) -> bool:
        """Save a memory observation to the Rust memory DB (port 37778).

        This is the GUARANTEED persistence path. Called after extraction,
        before any optional FAISS/consolidation branch.

        Returns True if saved successfully, False otherwise.
        """
        try:
            import aiohttp
            payload = {
                "session_id": session_id or "archivist",
                "project": "fusion-swarms",
                "obs_type": obs_type,
                "text": text,
            }
            if title:
                payload["title"] = title[:120]
            if concepts:
                payload["concepts"] = concepts
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/save", json=payload
                ) as resp:
                    ok = resp.status == 200
                    if ok:
                        _printer.print(f"[Archivist] Rust save OK: {title[:60] or text[:60]}")
                    return ok
        except Exception as e:
            _printer.print(f"[Archivist] Rust save failed: {str(e)[:80]}")
            return False

    @staticmethod
    async def check_rust_available() -> bool:
        """Check if Rust memory API is reachable."""
        try:
            import aiohttp
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=1)
            ) as session:
                async with session.get(f"{_RUST_API_BASE}/api/memory/health") as resp:
                    return resp.status == 200
        except Exception:
            return False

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
