"""Token cost estimation for performance tracking."""

# Costs per 1M tokens (input/output) in USD — updated 2026-01
COST_TABLE = {
    "claude-opus-4-5":     {"input": 15.00, "output": 75.00},
    "claude-sonnet-4":     {"input": 3.00,  "output": 15.00},
    "claude-haiku-3.5":    {"input": 0.80,  "output": 4.00},
    "gpt-5":               {"input": 5.00,  "output": 15.00},
    "gpt-5-mini":          {"input": 0.40,  "output": 1.60},
    "gpt-4.1":             {"input": 2.00,  "output": 8.00},
    "gpt-4.1-mini":        {"input": 0.40,  "output": 1.60},
    "gpt-4.1-nano":        {"input": 0.10,  "output": 0.40},
    "gemini-2.5-pro":      {"input": 1.25,  "output": 10.00},
    "gemini-2.5-flash":    {"input": 0.15,  "output": 0.60},
    "gemini-3-pro":        {"input": 2.00,  "output": 12.00},
    "deepseek-v3":         {"input": 0.27,  "output": 1.10},
    "deepseek-r1":         {"input": 0.55,  "output": 2.19},
    "qwen-3":              {"input": 0.30,  "output": 1.20},
    "llama-4-maverick":    {"input": 0.20,  "output": 0.60},
    "grok-4":              {"input": 3.00,  "output": 15.00},
    "mistral-large-3":     {"input": 2.00,  "output": 6.00},
}

def estimate_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    """Estimate cost in USD for a model call."""
    # Try exact match first
    costs = COST_TABLE.get(model)

    # Fuzzy match: check if model name contains a known key
    if not costs:
        model_lower = model.lower()
        for key, val in COST_TABLE.items():
            if key in model_lower or model_lower in key:
                costs = val
                break

    if not costs:
        # Default estimate for unknown models
        costs = {"input": 1.00, "output": 3.00}

    cost = (tokens_in / 1_000_000) * costs["input"] + (tokens_out / 1_000_000) * costs["output"]
    return round(cost, 6)

def get_cost_summary(entries: list) -> dict:
    """Compute cost summary from a list of performance entries."""
    total = 0.0
    by_model = {}
    for e in entries:
        model = e.get("model", "unknown")
        cost = e.get("cost_estimate", 0) or estimate_cost(
            model, e.get("tokens_in", 0), e.get("tokens_out", 0)
        )
        total += cost
        by_model[model] = by_model.get(model, 0) + cost

    return {
        "total_usd": round(total, 4),
        "by_model": {k: round(v, 4) for k, v in sorted(by_model.items(), key=lambda x: -x[1])},
        "entry_count": len(entries),
    }
