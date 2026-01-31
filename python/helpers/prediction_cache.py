"""
Predicted Outputs & Prompt Caching — CACHE-001 through CACHE-005.

Prompt prefix caching, predicted output hints, semantic caching,
TTL-based invalidation, and cache analytics.
"""

import hashlib
import json
import logging
import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("FusionCache")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class CacheEntry:
    """A cached response entry."""
    key: str = ""
    prompt_hash: str = ""
    response: str = ""
    model: str = ""
    provider: str = ""
    embedding: List[float] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    expires_at: float = 0.0  # 0 = no expiration
    hit_count: int = 0
    token_savings: int = 0


@dataclass
class CacheStats:
    """Cache analytics data."""
    total_entries: int = 0
    total_hits: int = 0
    total_misses: int = 0
    hit_rate: float = 0.0
    total_token_savings: int = 0
    estimated_cost_savings: float = 0.0
    avg_latency_saved_ms: float = 0.0
    entries_by_model: Dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# CACHE-001: Prompt Prefix Cache
# ---------------------------------------------------------------------------

class PrefixCache:
    """
    Cache tokenized prompt prefixes for repeated prompts.

    When the same system prompt or prefix is used across multiple
    requests, the cached prefix avoids re-tokenization and allows
    providers that support prefix caching to skip processing.
    """

    def __init__(self, max_entries: int = 1000):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._max_entries = max_entries

    def get_prefix(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Check if a prompt prefix is cached."""
        key = self._hash_prefix(prompt)
        entry = self._cache.get(key)
        if entry:
            if entry.get("expires_at", 0) and time.time() > entry["expires_at"]:
                del self._cache[key]
                return None
            entry["hits"] = entry.get("hits", 0) + 1
            return entry
        return None

    def cache_prefix(self, prompt: str, token_ids: List[int],
                     model: str = "", ttl_seconds: int = 3600):
        """Cache a tokenized prompt prefix."""
        key = self._hash_prefix(prompt)
        self._cache[key] = {
            "key": key,
            "prompt_preview": prompt[:100],
            "token_ids": token_ids,
            "token_count": len(token_ids),
            "model": model,
            "created_at": time.time(),
            "expires_at": time.time() + ttl_seconds if ttl_seconds > 0 else 0,
            "hits": 0,
        }
        self._evict_if_needed()

    def invalidate(self, prompt: str) -> bool:
        key = self._hash_prefix(prompt)
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self):
        self._cache.clear()

    def stats(self) -> Dict[str, Any]:
        total_hits = sum(e.get("hits", 0) for e in self._cache.values())
        return {
            "entries": len(self._cache),
            "total_hits": total_hits,
            "total_tokens_cached": sum(e.get("token_count", 0) for e in self._cache.values()),
        }

    def _hash_prefix(self, prompt: str) -> str:
        return hashlib.sha256(prompt.encode()).hexdigest()[:16]

    def _evict_if_needed(self):
        if len(self._cache) > self._max_entries:
            # Remove least-hit entries
            sorted_entries = sorted(self._cache.items(), key=lambda x: x[1].get("hits", 0))
            to_remove = len(self._cache) - self._max_entries
            for key, _ in sorted_entries[:to_remove]:
                del self._cache[key]


# ---------------------------------------------------------------------------
# CACHE-002: Predicted Output Hints
# ---------------------------------------------------------------------------

class PredictedOutputManager:
    """
    Send expected output patterns for faster generation.

    When the expected response structure is known (e.g., JSON schema,
    code refactoring), providing a prediction hint allows compatible
    providers to generate tokens faster using speculative decoding.
    """

    def __init__(self):
        self._predictions: Dict[str, str] = {}

    def set_prediction(self, prompt_hash: str, predicted_output: str):
        """Set a predicted output for a prompt."""
        self._predictions[prompt_hash] = predicted_output

    def get_prediction(self, prompt: str) -> Optional[str]:
        """Get predicted output for a prompt."""
        key = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        return self._predictions.get(key)

    def build_prediction_from_schema(self, schema: Dict[str, Any]) -> str:
        """Generate a predicted output from a JSON schema."""
        return json.dumps(self._schema_to_example(schema), indent=2)

    def _schema_to_example(self, schema: Dict[str, Any]) -> Any:
        """Convert JSON schema to example output."""
        schema_type = schema.get("type", "string")
        if schema_type == "object":
            props = schema.get("properties", {})
            return {k: self._schema_to_example(v) for k, v in props.items()}
        elif schema_type == "array":
            items = schema.get("items", {"type": "string"})
            return [self._schema_to_example(items)]
        elif schema_type == "string":
            return schema.get("example", "string_value")
        elif schema_type == "number":
            return schema.get("example", 0.0)
        elif schema_type == "integer":
            return schema.get("example", 0)
        elif schema_type == "boolean":
            return schema.get("example", True)
        return None

    def clear(self):
        self._predictions.clear()


# ---------------------------------------------------------------------------
# CACHE-003: Semantic Cache
# ---------------------------------------------------------------------------

class SemanticCache:
    """
    Cache responses by semantic similarity of inputs.

    Uses embeddings to find semantically similar previous prompts
    and returns cached responses when similarity exceeds threshold.
    """

    def __init__(self, similarity_threshold: float = 0.92, max_entries: int = 5000,
                 default_ttl: int = 3600):
        self._entries: Dict[str, CacheEntry] = {}
        self._threshold = similarity_threshold
        self._max_entries = max_entries
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0

    def get(self, prompt: str, embedding: List[float],
            model: str = "") -> Optional[CacheEntry]:
        """Look up a semantically similar cached response."""
        self._cleanup_expired()

        best_entry = None
        best_score = 0.0

        for entry in self._entries.values():
            if model and entry.model and entry.model != model:
                continue
            if not entry.embedding:
                continue
            score = self._cosine_similarity(embedding, entry.embedding)
            if score > best_score and score >= self._threshold:
                best_score = score
                best_entry = entry

        if best_entry:
            best_entry.hit_count += 1
            self._hits += 1
            return best_entry

        self._misses += 1
        return None

    def put(self, prompt: str, response: str, embedding: List[float],
            model: str = "", provider: str = "",
            token_count: int = 0, ttl: Optional[int] = None):
        """Cache a response with its embedding."""
        key = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        ttl_seconds = ttl if ttl is not None else self._default_ttl

        entry = CacheEntry(
            key=key,
            prompt_hash=key,
            response=response,
            model=model,
            provider=provider,
            embedding=embedding,
            created_at=time.time(),
            expires_at=time.time() + ttl_seconds if ttl_seconds > 0 else 0,
            token_savings=token_count,
        )
        self._entries[key] = entry
        self._evict_if_needed()

    def invalidate(self, prompt: str) -> bool:
        """Invalidate a specific cached entry (CACHE-004)."""
        key = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        if key in self._entries:
            del self._entries[key]
            return True
        return False

    def invalidate_by_model(self, model: str) -> int:
        """Invalidate all entries for a specific model."""
        to_remove = [k for k, v in self._entries.items() if v.model == model]
        for k in to_remove:
            del self._entries[k]
        return len(to_remove)

    def invalidate_by_tag(self, tag: str) -> int:
        """Invalidate entries with a specific metadata tag."""
        to_remove = [
            k for k, v in self._entries.items()
            if tag in v.metadata.get("tags", [])
        ]
        for k in to_remove:
            del self._entries[k]
        return len(to_remove)

    def clear(self):
        self._entries.clear()

    # --- CACHE-005: Analytics ---

    def get_stats(self) -> CacheStats:
        """Get cache analytics."""
        total = self._hits + self._misses
        entries_by_model: Dict[str, int] = {}
        total_token_savings = 0

        for entry in self._entries.values():
            model = entry.model or "unknown"
            entries_by_model[model] = entries_by_model.get(model, 0) + 1
            total_token_savings += entry.token_savings * entry.hit_count

        # Estimate cost savings (rough: $0.002/1K tokens average)
        cost_savings = (total_token_savings / 1000) * 0.002

        return CacheStats(
            total_entries=len(self._entries),
            total_hits=self._hits,
            total_misses=self._misses,
            hit_rate=round(self._hits / max(total, 1), 3),
            total_token_savings=total_token_savings,
            estimated_cost_savings=round(cost_savings, 4),
            entries_by_model=entries_by_model,
        )

    # --- Internal ---

    def _cleanup_expired(self):
        now = time.time()
        expired = [k for k, v in self._entries.items()
                   if v.expires_at > 0 and now > v.expires_at]
        for k in expired:
            del self._entries[k]

    def _evict_if_needed(self):
        if len(self._entries) > self._max_entries:
            sorted_entries = sorted(
                self._entries.items(),
                key=lambda x: x[1].hit_count
            )
            to_remove = len(self._entries) - self._max_entries
            for key, _ in sorted_entries[:to_remove]:
                del self._entries[key]

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)


# ---------------------------------------------------------------------------
# Unified Cache Manager
# ---------------------------------------------------------------------------

class CacheManager:
    """Unified cache manager combining prefix, semantic, and predicted caches."""

    def __init__(self):
        self.prefix = PrefixCache()
        self.semantic = SemanticCache()
        self.predicted = PredictedOutputManager()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "prefix": self.prefix.stats(),
            "semantic": self.semantic.get_stats().__dict__,
        }

    def clear_all(self):
        self.prefix.clear()
        self.semantic.clear()
        self.predicted.clear()


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    global _manager
    if _manager is None:
        _manager = CacheManager()
    return _manager
