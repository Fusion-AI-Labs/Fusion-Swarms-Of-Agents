"""
Model Cortex — intelligence infrastructure for weak/small models.

This package implements Phase 1 (Core Cortex Hardening) of the Fusion Swarms
Cortex system, providing intelligent model routing, cost tracking, provider
health monitoring, and compliance enhancements for LLM-based agents.

Components
----------
router : CortexRouter
    Central model selection engine with confidence scoring and fallback handling.
cost_tracker : CostTracker
    Singleton cost tracker with budget enforcement and aggregation.
provider_health : ProviderHealthMonitor
    Health monitoring for LLM providers with latency/error tracking.
registry : ModelCapabilityRegistry
    Persistent model capability profiles with tier classification.
format_booster : build_fewshot_injection, should_translate
    Tier-appropriate few-shot injection for JSON compliance.
monitor : CortexMonitor
    Real-time session outcome tracking and registry updates.
response_translator : translate_response
    Fallback translation for malformed JSON responses.

Usage
-----
The Cortex system is designed to work automatically with agents. Model
selection happens transparently through the router, with costs tracked
and provider health monitored for optimal performance.

See each module's docstring for detailed API documentation.
"""
