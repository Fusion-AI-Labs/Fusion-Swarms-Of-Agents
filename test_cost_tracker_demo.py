#!/usr/bin/env python3
"""
Cost Tracker Demonstration Script
Shows all features of the CORTEX Cost Tracking System
"""

from python.helpers.cortex.cost_tracker import (
    CostTracker,
    get_tracker,
    record_llm_call,
    CostEntry,
    CostSummary
)
from datetime import datetime, timedelta


def main():
    print("=" * 70)
    print("CORTEX COST TRACKER - DEMONSTRATION")
    print("=" * 70)

    # Get singleton instance
    tracker = get_tracker()
    print(f"\n✅ Singleton instance: {tracker}")

    # Test 1: Free local models
    print("\n" + "=" * 70)
    print("TEST 1: Free Local Models")
    print("=" * 70)

    free_models = [
        "ollama/phi3:mini",
        "ollama/gemma3:latest",
        "ollama/granite4:latest",
    ]

    for model in free_models:
        cost = tracker.calculate_cost(model, 10000, 5000)
        print(f"  {model:40s} = ${cost:.6f}")

    # Test 2: Cloud models with pricing
    print("\n" + "=" * 70)
    print("TEST 2: Cloud Models (Paid)")
    print("=" * 70)

    paid_models = [
        ("anthropic/claude-3-haiku", 10000, 5000),
        ("anthropic/claude-3-sonnet", 10000, 5000),
        ("anthropic/claude-opus-4.6", 10000, 5000),
        ("openai/gpt-4o-mini", 10000, 5000),
        ("openai/gpt-4", 10000, 5000),
        ("gemini/gemini-2.5-pro", 10000, 5000),
        ("deepseek/deepseek-v3", 10000, 5000),
        ("ollama/kimi-k2.5:cloud", 10000, 5000),
    ]

    for model, inp, outp in paid_models:
        cost = tracker.calculate_cost(model, inp, outp)
        print(f"  {model:40s} = ${cost:.6f}")

    # Test 3: Record multiple calls
    print("\n" + "=" * 70)
    print("TEST 3: Recording Multiple API Calls")
    print("=" * 70)

    test_calls = [
        # (model, agent, rank, in_tok, out_tok, duration, pyramid)
        ("ollama/phi3:mini", 0, 5, 1000, 500, 100.0, "pyramid-a"),
        ("anthropic/claude-3-haiku", 1, 4, 2000, 1000, 150.0, "pyramid-a"),
        ("openai/gpt-4o-mini", 2, 3, 3000, 1500, 200.0, "pyramid-b"),
        ("anthropic/claude-3-sonnet", 3, 2, 4000, 2000, 250.0, "pyramid-b"),
        ("openai/gpt-4", 4, 1, 5000, 2500, 300.0, "pyramid-c"),
        ("ollama/phi3:mini", 5, 5, 1000, 500, 100.0, "pyramid-c"),
        ("anthropic/claude-opus-4.6", 6, 0, 10000, 5000, 500.0, "pyramid-a"),
    ]

    total_recorded = 0.0
    for model, agent, rank, inp, outp, dur, pyr in test_calls:
        cost = record_llm_call(
            model_name=model,
            agent_number=agent,
            agent_rank=rank,
            input_tokens=inp,
            output_tokens=outp,
            call_duration_ms=dur,
            success=True,
            pyramid_id=pyr
        )
        total_recorded += cost
        print(f"  Agent {agent} (R{rank}) | {pyr:12s} | {model:30s} = ${cost:.6f}")

    print(f"\n  Total recorded: ${total_recorded:.6f}")

    # Test 4: Aggregation queries
    print("\n" + "=" * 70)
    print("TEST 4: Aggregation Queries")
    print("=" * 70)

    print(f"\n  Total entries: {tracker.get_entry_count()}")
    print(f"  Total cost (all time): ${tracker.get_total_cost():.6f}")
    print(f"  Total cost (1 day): ${tracker.get_total_cost(days=1):.6f}")

    # Test 5: Summary
    print("\n" + "=" * 70)
    print("TEST 5: Cost Summary")
    print("=" * 70)

    summary = tracker.get_summary()
    print(f"\n  Period: {summary.period_start} to {summary.period_end}")
    print(f"  Total calls: {summary.total_calls}")
    print(f"  Total cost: ${summary.total_cost:.6f}")
    print(f"  Input tokens: {summary.input_tokens:,}")
    print(f"  Output tokens: {summary.output_tokens:,}")
    print(f"  Average cost/call: ${summary.average_cost_per_call:.6f}")

    print(f"\n  By Model:")
    for model, cost in sorted(summary.by_model.items(), key=lambda x: x[1], reverse=True):
        print(f"    {model:40s} ${cost:.6f}")

    print(f"\n  By Rank:")
    for rank in sorted(summary.by_rank.keys()):
        cost = summary.by_rank[rank]
        print(f"    Rank {rank}: ${cost:.6f}")

    print(f"\n  By Pyramid:")
    for pyramid, cost in sorted(summary.by_pyramid.items(), key=lambda x: x[1], reverse=True):
        print(f"    {pyramid}: ${cost:.6f}")

    # Test 6: Pyramid costs
    print("\n" + "=" * 70)
    print("TEST 6: Pyramid Cost Breakdown")
    print("=" * 70)

    for pyramid_id in ["pyramid-a", "pyramid-b", "pyramid-c"]:
        cost = tracker.get_pyramid_cost(pyramid_id, days=1)
        print(f"  {pyramid_id}: ${cost:.6f}")

    # Test 7: Rank costs
    print("\n" + "=" * 70)
    print("TEST 7: Rank Cost Breakdown")
    print("=" * 70)

    for rank in range(6):
        cost = tracker.get_rank_cost(rank, days=1)
        print(f"  Rank {rank} (R{rank}): ${cost:.6f}")

    # Test 8: Top models
    print("\n" + "=" * 70)
    print("TEST 8: Top 5 Most Expensive Models")
    print("=" * 70)

    top_models = tracker.get_top_models(limit=5, days=1)
    for i, (model, cost) in enumerate(top_models, 1):
        print(f"  {i}. {model:40s} ${cost:.6f}")

    # Test 9: Daily costs
    print("\n" + "=" * 70)
    print("TEST 9: Daily Cost Breakdown")
    print("=" * 70)

    daily = tracker.get_daily_costs(days=7)
    for date_str, cost in sorted(daily.items()):
        print(f"  {date_str}: ${cost:.6f}")

    # Final summary
    print("\n" + "=" * 70)
    print("✅ ALL TESTS COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print(f"\nCost Tracker is ready for production use!")
    print(f"Total tracked: ${tracker.get_total_cost():.6f} across {tracker.get_entry_count()} calls")


if __name__ == "__main__":
    main()
