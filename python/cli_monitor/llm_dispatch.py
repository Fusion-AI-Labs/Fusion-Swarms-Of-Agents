"""
LLM Dispatch — centralized LLM calling for the CLI Monitor daemon.
Provides async functions for diagnosing errors, generating fixes,
and analyzing TODOs using the provider fallback chain.
"""

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Optional

import models
from python.helpers.print_style import PrintStyle

_printer = PrintStyle(font_color="#00BFFF", bold=True, padding=False)


@dataclass
class DispatchResult:
    success: bool
    content: dict | str
    provider: str = ""
    model: str = ""
    elapsed_ms: float = 0.0
    error: str = ""
    cost_estimate: float = 0.0


async def _call_llm(
    provider: str,
    model_name: str,
    system: str,
    prompt: str,
    timeout: float = 30.0,
) -> DispatchResult:
    """Single LLM call via models.get_chat_model() + unified_call()."""
    start = time.monotonic()
    try:
        cfg = models.ModelConfig(
            type=models.ModelType.CHAT,
            provider=provider,
            name=model_name,
            limit_requests=5,
            limit_input=15000,
            limit_output=2000,
        )
        chat_model = models.get_chat_model(
            provider=provider,
            name=model_name,
            model_config=cfg,
            **cfg.build_kwargs(),
        )

        response, _reasoning = await asyncio.wait_for(
            chat_model.unified_call(
                system_message=system,
                user_message=prompt,
            ),
            timeout=timeout,
        )

        elapsed = (time.monotonic() - start) * 1000
        return DispatchResult(
            success=True,
            content=response,
            provider=provider,
            model=model_name,
            elapsed_ms=elapsed,
        )
    except asyncio.TimeoutError:
        elapsed = (time.monotonic() - start) * 1000
        return DispatchResult(
            success=False,
            content="",
            provider=provider,
            model=model_name,
            elapsed_ms=elapsed,
            error=f"Timeout after {timeout}s",
        )
    except Exception as e:
        elapsed = (time.monotonic() - start) * 1000
        return DispatchResult(
            success=False,
            content="",
            provider=provider,
            model=model_name,
            elapsed_ms=elapsed,
            error=str(e)[:300],
        )


async def call_with_fallback(
    fallback_chain: list[dict],
    system: str,
    prompt: str,
    timeout: float = 30.0,
) -> DispatchResult:
    """Try each provider in the fallback chain until one succeeds.

    Respects api_monitor_agent circuit breaker and throttle states:
    - Providers with open circuit breakers are skipped.
    - Throttled providers get a delay before the call.
    """
    last_result = DispatchResult(success=False, content="", error="No providers in chain")

    # Load monitor agent once (may not be available)
    monitor = None
    try:
        from python.cli_monitor.api_monitor_agent import get_api_monitor_agent
        monitor = get_api_monitor_agent()
    except Exception:
        pass

    for entry in fallback_chain:
        provider = entry.get("provider", "")
        model_name = entry.get("model", "")
        if not provider or not model_name:
            continue

        # Skip providers with open circuit breakers
        if monitor and monitor.is_circuit_open(provider):
            _printer.print(
                f"[CLI Dispatch] Skipping {provider} (circuit breaker open), trying next..."
            )
            continue

        # Respect throttle — apply delay if provider is rate-throttled
        if monitor:
            throttle = monitor.is_throttled(provider)
            if throttle:
                delay = throttle.get("min_interval_s", 0)
                if delay > 0:
                    await asyncio.sleep(delay)

        result = await _call_llm(provider, model_name, system, prompt, timeout)
        if result.success:
            return result

        last_result = result
        _printer.print(
            f"[CLI Dispatch] {provider}/{model_name} failed: {result.error[:100]}, trying next..."
        )

    return last_result


def _parse_json_response(text: str) -> dict:
    """Try to parse JSON from an LLM response, handling markdown fences."""
    text = text.strip()
    # Strip markdown code fences
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last fence lines
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    return {}


async def diagnose_error(
    error, fallback_chain: list[dict]
) -> DispatchResult:
    """One-shot error diagnosis using fast models.

    Returns DispatchResult with content as a dict:
    {root_cause, severity_assessment, immediate_action, prevention}
    """
    description = getattr(error, "description", str(error))
    raw_text = getattr(error, "raw_text", "")[:500]
    suggestion = getattr(error, "suggestion", "")
    severity = getattr(error, "severity", "medium")
    category = getattr(error, "category", "unknown")

    system = (
        "You are a senior systems engineer diagnosing errors in a multi-agent AI system. "
        "Respond ONLY with a JSON object, no other text."
    )
    prompt = (
        f"Diagnose this error and return JSON:\n\n"
        f"Error: {description}\n"
        f"Category: {category}\n"
        f"Severity: {severity}\n"
        f"Raw output: {raw_text}\n"
        f"Built-in suggestion: {suggestion}\n\n"
        f"Return JSON with these exact keys:\n"
        f'{{"root_cause": "...", "severity_assessment": "critical|high|medium|low", '
        f'"immediate_action": "...", "prevention": "..."}}'
    )

    # Prefer fast models for diagnosis
    fast_chain = [e for e in fallback_chain if e.get("provider") != "ollama"][:3]
    if not fast_chain:
        fast_chain = fallback_chain[:2]

    result = await call_with_fallback(fast_chain, system, prompt, timeout=20.0)

    if result.success and isinstance(result.content, str):
        parsed = _parse_json_response(result.content)
        if parsed:
            result.content = parsed
        else:
            # Fallback: wrap raw text as structured response
            result.content = {
                "root_cause": result.content[:300],
                "severity_assessment": severity,
                "immediate_action": suggestion,
                "prevention": "Monitor for recurrence.",
            }

    return result


async def generate_fix(
    error, diagnosis: dict, fallback_chain: list[dict]
) -> DispatchResult:
    """Generate a concrete fix using coding-capable models.

    Returns DispatchResult with content as a dict:
    {fix_description, commands, code_changes, safe_to_auto_apply, risk_level}
    """
    description = getattr(error, "description", str(error))
    raw_text = getattr(error, "raw_text", "")[:500]
    root_cause = diagnosis.get("root_cause", "Unknown")
    immediate_action = diagnosis.get("immediate_action", "")

    system = (
        "You are a senior engineer generating fixes for a Python-based multi-agent AI system "
        "(Flask backend, LiteLLM models, FAISS memory, Docker infrastructure). "
        "Respond ONLY with a JSON object, no other text."
    )
    prompt = (
        f"Generate a fix for this error:\n\n"
        f"Error: {description}\n"
        f"Root cause: {root_cause}\n"
        f"Suggested action: {immediate_action}\n"
        f"Raw output: {raw_text}\n\n"
        f"Return JSON with these exact keys:\n"
        f'{{"fix_description": "...", "commands": ["cmd1", "cmd2"], '
        f'"code_changes": "...", "safe_to_auto_apply": true/false, '
        f'"risk_level": "low|medium|high"}}'
    )

    # Prefer coding models
    coding_chain = fallback_chain[:3]

    result = await call_with_fallback(coding_chain, system, prompt, timeout=30.0)

    if result.success and isinstance(result.content, str):
        parsed = _parse_json_response(result.content)
        if parsed:
            result.content = parsed
        else:
            result.content = {
                "fix_description": result.content[:500],
                "commands": [],
                "code_changes": "",
                "safe_to_auto_apply": False,
                "risk_level": "high",
            }

    return result


async def analyze_todo(
    todo: dict, fallback_chain: list[dict]
) -> DispatchResult:
    """Classify a TODO and generate an action plan.

    Returns DispatchResult with content as a dict:
    {task_type, complexity, safe_to_auto_execute, action_plan, directive_for_agent}
    """
    description = todo.get("description", "")
    priority = todo.get("priority", "medium")
    chapter = todo.get("chapter", "ch8")

    system = (
        "You are a task analyst for a multi-agent AI system. "
        "Classify this TODO and generate an action plan. "
        "Respond ONLY with a JSON object, no other text."
    )
    prompt = (
        f"Analyze this TODO item:\n\n"
        f"Description: {description}\n"
        f"Priority: {priority}\n"
        f"Category: {chapter}\n\n"
        f"Return JSON with these exact keys:\n"
        f'{{"task_type": "docs|config|code|infra|investigation", '
        f'"complexity": "trivial|simple|moderate|complex", '
        f'"safe_to_auto_execute": true/false, '
        f'"action_plan": "step-by-step plan...", '
        f'"directive_for_agent": "instruction for the main agent..."}}'
    )

    fast_chain = [e for e in fallback_chain if e.get("provider") != "ollama"][:2]
    if not fast_chain:
        fast_chain = fallback_chain[:2]

    result = await call_with_fallback(fast_chain, system, prompt, timeout=20.0)

    if result.success and isinstance(result.content, str):
        parsed = _parse_json_response(result.content)
        if parsed:
            result.content = parsed
        else:
            result.content = {
                "task_type": "investigation",
                "complexity": "moderate",
                "safe_to_auto_execute": False,
                "action_plan": result.content[:500],
                "directive_for_agent": f"Handle TODO: {description[:200]}",
            }

    return result
