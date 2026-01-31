"""
AUTONOMOUS Provider Fallback System for Fusion Swarms Of Agents

Automatically handles:
- Token limit errors (switches to higher-context provider)
- Rate limit errors (switches to next available provider)
- API errors (retries then switches provider)
- Provider unavailability (skips to next)

NO MANUAL INTERVENTION REQUIRED
"""

import json
import logging
import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Awaitable
from pathlib import Path
from functools import wraps
from python.helpers.api_key_store import ApiKeyStore

logger = logging.getLogger(__name__)

# =============================================================================
# ERROR PATTERNS
# =============================================================================
TOKEN_LIMIT_ERRORS = [
    "prompt too long",
    "token limit",
    "context length exceeded",
    "maximum context length",
    "too many tokens",
    "input too long",
    "request too large",
    "exceeds the model's maximum",
    "context window",
    "max_tokens",
]

RATE_LIMIT_ERRORS = [
    "rate limit",
    "too many requests",
    "quota exceeded",
    "capacity",
    "overloaded",
    "throttl",
    "429",
]

API_ERRORS = [
    "api error",
    "service unavailable",
    "internal server error",
    "bad gateway",
    "gateway timeout",
    "connection error",
    "timeout",
    "500",
    "502",
    "503",
    "504",
]

AUTH_ERRORS = [
    "invalid api key",
    "unauthorized",
    "authentication",
    "forbidden",
    "401",
    "403",
]


@dataclass
class FallbackState:
    """Tracks fallback state across requests"""
    current_provider: str = ""
    current_model: str = ""
    failed_providers: list = field(default_factory=list)
    retry_count: int = 0
    last_error: str = ""
    last_error_type: str = ""


@dataclass
class FallbackResult:
    """Result of a fallback decision"""
    should_fallback: bool
    next_provider: Optional[str]
    next_model: Optional[str]
    error_type: str
    original_error: str
    is_final: bool = False  # True if no more fallbacks available


# Global fallback state
_fallback_states: dict[str, FallbackState] = {}


def get_settings_path() -> Path:
    """Get settings.json path"""
    from python.helpers.files import get_abs_path
    return Path(get_abs_path("tmp/settings.json"))


def load_settings() -> dict:
    """Load settings"""
    path = get_settings_path()
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return {}


def save_settings(settings: dict):
    """Save settings"""
    path = get_settings_path()
    with open(path, "w") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)


def classify_error(error_message: str) -> str:
    """Classify error type from message"""
    error_lower = error_message.lower()

    for pattern in TOKEN_LIMIT_ERRORS:
        if pattern in error_lower:
            return "token_limit"

    for pattern in RATE_LIMIT_ERRORS:
        if pattern in error_lower:
            return "rate_limit"

    for pattern in AUTH_ERRORS:
        if pattern in error_lower:
            return "auth_error"

    for pattern in API_ERRORS:
        if pattern in error_lower:
            return "api_error"

    return "unknown"


def get_fallback_order() -> list[str]:
    """Get provider fallback order"""
    return load_settings().get("provider_fallback_order", [])


def get_provider_models(provider: str) -> list[str]:
    """Get models for a provider"""
    return load_settings().get("provider_models", {}).get(provider, [])


def get_model_context_limit(model: str) -> int:
    """Get context limit for a model"""
    # Import from auto_config to avoid duplication
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
        from auto_config import get_model_context_limit as get_ctx
        return get_ctx(model)
    except:
        # Fallback estimates
        if ":cloud" in model.lower():
            return 128000
        if any(x in model.lower() for x in ["gpt-4", "claude", "gemini"]):
            return 128000
        return 32000


def get_fallback_state(model_type: str) -> FallbackState:
    """Get or create fallback state for a model type"""
    if model_type not in _fallback_states:
        _fallback_states[model_type] = FallbackState()
    return _fallback_states[model_type]


def reset_fallback_state(model_type: str):
    """Reset fallback state after successful operation"""
    if model_type in _fallback_states:
        state = _fallback_states[model_type]
        state.retry_count = 0
        state.last_error = ""
        state.last_error_type = ""
        # Keep failed_providers for a while to avoid rapid cycling


def get_next_provider(
    current_provider: str,
    error_type: str,
    failed_providers: list[str] = None
) -> Optional[tuple[str, str]]:
    """
    Get next provider/model based on error type.

    For token_limit: prefer providers with higher context limits
    For rate_limit: skip to next available provider
    For auth_error: skip provider entirely
    """
    failed = failed_providers or []
    fallback_order = get_fallback_order()

    # For token limit errors, sort by context limit
    if error_type == "token_limit":
        # Reorder by max context
        provider_contexts = []
        for provider in fallback_order:
            if provider in failed or provider == current_provider:
                continue
            models = get_provider_models(provider)
            if models:
                max_ctx = max(get_model_context_limit(m) for m in models)
                provider_contexts.append((provider, max_ctx, models))

        # Sort by context limit descending
        provider_contexts.sort(key=lambda x: x[1], reverse=True)

        for provider, ctx, models in provider_contexts:
            # Pick the model with highest context
            best_model = max(models, key=get_model_context_limit)
            return provider, best_model

    else:
        # For other errors, just go to next in fallback order
        try:
            current_idx = fallback_order.index(current_provider)
        except ValueError:
            current_idx = -1

        for i in range(current_idx + 1, len(fallback_order)):
            provider = fallback_order[i]
            if provider not in failed:
                models = get_provider_models(provider)
                if models:
                    return provider, models[0]

        # Wrap around to beginning
        for i in range(0, current_idx):
            provider = fallback_order[i]
            if provider not in failed:
                models = get_provider_models(provider)
                if models:
                    return provider, models[0]

    return None


def determine_fallback(
    current_provider: str,
    current_model: str,
    error_message: str,
    model_type: str = "chat"
) -> FallbackResult:
    """
    Determine if and how to fallback.

    Returns FallbackResult with recommendation.
    """
    error_type = classify_error(error_message)
    state = get_fallback_state(model_type)

    # Update state
    state.current_provider = current_provider
    state.current_model = current_model
    state.last_error = error_message
    state.last_error_type = error_type
    state.retry_count += 1

    # Auth errors - skip provider permanently for this session
    if error_type == "auth_error":
        if current_provider not in state.failed_providers:
            state.failed_providers.append(current_provider)
        
        # Request API key from user
        if current_provider:
            print(f"Requesting API key for {current_provider}")
            ApiKeyStore.request_key(current_provider)
            # We return false for fallback here to allow the UI to handle it
            # The next poll will pick up the request
            return FallbackResult(
                should_fallback=False,
                next_provider=None,
                next_model=None,
                error_type=error_type,
                original_error=error_message,
                is_final=True # Stop retrying until key is provided
            )

    # Check if we should fallback
    settings = load_settings()
    max_retries = settings.get("autonomous_retry_count", 3)

    # Don't fallback for unknown errors unless we've retried enough
    if error_type == "unknown" and state.retry_count < max_retries:
        return FallbackResult(
            should_fallback=False,
            next_provider=None,
            next_model=None,
            error_type=error_type,
            original_error=error_message
        )

    # Get next provider
    result = get_next_provider(current_provider, error_type, state.failed_providers)

    if result:
        next_provider, next_model = result
        return FallbackResult(
            should_fallback=True,
            next_provider=next_provider,
            next_model=next_model,
            error_type=error_type,
            original_error=error_message
        )

    # No more fallbacks available
    return FallbackResult(
        should_fallback=False,
        next_provider=None,
        next_model=None,
        error_type=error_type,
        original_error=error_message,
        is_final=True
    )


def apply_fallback(model_type: str, next_provider: str, next_model: str) -> bool:
    """
    Apply fallback by updating active settings.

    Returns True if applied successfully.
    """
    try:
        settings = load_settings()

        type_mapping = {
            "chat": ("chat_model_provider", "chat_model_name", "chat_model_api_base"),
            "util": ("util_model_provider", "util_model_name", "util_model_api_base"),
            "browser": ("browser_model_provider", "browser_model_name", "browser_model_api_base"),
            "embed": ("embed_model_provider", "embed_model_name", "embed_model_api_base"),
        }

        if model_type in type_mapping:
            provider_key, model_key, base_key = type_mapping[model_type]
            settings[provider_key] = next_provider
            settings[model_key] = next_model

            # Get API base for the new provider
            provider_models = settings.get("provider_models", {})
            # API base would need to be looked up from provider config
            # For now, clear it to use defaults
            settings[base_key] = ""

            save_settings(settings)

            logger.info(f"AUTONOMOUS FALLBACK: {model_type} -> {next_provider}/{next_model}")
            print(f"\n[AUTONOMOUS FALLBACK] {model_type}: Switched to {next_provider}/{next_model}")

            return True

    except Exception as e:
        logger.error(f"Failed to apply fallback: {e}")

    return False


async def with_fallback(
    func: Callable[..., Awaitable[Any]],
    model_type: str = "chat",
    *args,
    **kwargs
) -> Any:
    """
    Wrap an async function with automatic fallback handling.

    Usage:
        result = await with_fallback(model.unified_call, "chat", **call_args)
    """
    settings = load_settings()
    max_attempts = settings.get("autonomous_retry_count", 3) + len(get_fallback_order())

    current_provider = kwargs.get("provider") or settings.get(f"{model_type}_model_provider", "")
    current_model = kwargs.get("model") or settings.get(f"{model_type}_model_name", "")

    for attempt in range(max_attempts):
        try:
            result = await func(*args, **kwargs)
            reset_fallback_state(model_type)
            return result

        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Attempt {attempt + 1} failed: {error_msg[:100]}")

            fallback = determine_fallback(
                current_provider,
                current_model,
                error_msg,
                model_type
            )

            if fallback.should_fallback and fallback.next_provider:
                apply_fallback(model_type, fallback.next_provider, fallback.next_model)
                current_provider = fallback.next_provider
                current_model = fallback.next_model

                # Update kwargs for next attempt
                kwargs["provider"] = current_provider
                kwargs["model"] = current_model

            elif fallback.is_final:
                logger.error(f"All fallbacks exhausted. Final error: {error_msg}")
                raise

            else:
                # Retry with same provider
                await asyncio.sleep(1)

    raise RuntimeError("Max fallback attempts reached")


def handle_model_error(
    current_provider: str,
    current_model: str,
    error: Exception,
    model_type: str = "chat"
) -> FallbackResult:
    """
    Handle a model error - determine and apply fallback.

    This is the main entry point for synchronous error handling.
    """
    error_message = str(error)

    logger.warning(f"Model error [{model_type}] {current_provider}/{current_model}: {error_message[:100]}")

    result = determine_fallback(
        current_provider,
        current_model,
        error_message,
        model_type
    )

    if result.should_fallback and result.next_provider:
        apply_fallback(model_type, result.next_provider, result.next_model)

    return result


def is_fallback_configured() -> bool:
    """Check if fallback system is configured"""
    settings = load_settings()
    fallback_order = settings.get("provider_fallback_order", [])
    provider_models = settings.get("provider_models", {})

    if not fallback_order:
        return False

    for provider in fallback_order:
        if provider in provider_models and provider_models[provider]:
            return True

    return False


def get_autonomous_status() -> dict:
    """Get current autonomous system status"""
    settings = load_settings()

    return {
        "enabled": settings.get("autonomous_fallback_enabled", False),
        "fallback_order": settings.get("provider_fallback_order", [])[:5],
        "current_chat_provider": settings.get("chat_model_provider"),
        "current_chat_model": settings.get("chat_model_name"),
        "retry_count": settings.get("autonomous_retry_count", 3),
        "is_configured": is_fallback_configured(),
        "active_states": {k: v.retry_count for k, v in _fallback_states.items()},
    }


# =============================================================================
# DECORATOR FOR AUTOMATIC FALLBACK
# =============================================================================
def autonomous_fallback(model_type: str = "chat"):
    """
    Decorator to add automatic fallback to any async function.

    Usage:
        @autonomous_fallback("chat")
        async def my_model_call(...):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await with_fallback(func, model_type, *args, **kwargs)
        return wrapper
    return decorator
