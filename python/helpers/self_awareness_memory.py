"""Store self-awareness insights in the memory system."""
import time, json, os

async def store_performance_insight(insight: str, metadata: dict = None):
    """Store a performance insight in the memory system."""
    try:
        from python.helpers.memory import Memory
        memory = Memory()

        entry = {
            "type": "performance_insight",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "insight": insight,
            "metadata": metadata or {},
        }

        await memory.insert(
            text=f"Performance insight: {insight}",
            metadata=entry,
            area="solutions",
        )
    except Exception as e:
        # Silently fail — memory integration is best-effort
        pass

async def recall_performance_insights(task_description: str, limit: int = 5) -> list:
    """Search memory for past performance insights relevant to a task."""
    try:
        from python.helpers.memory import Memory
        memory = Memory()

        results = await memory.search(
            query=f"performance insight for: {task_description}",
            area="solutions",
            limit=limit,
        )
        return [r for r in results if r.get("metadata", {}).get("type") == "performance_insight"]
    except Exception:
        return []

async def store_auto_tune_action(action: str, parameter: str, old_value, new_value, reason: str):
    """Store an auto-tune action in memory for future reference."""
    insight = f"Auto-tuned {parameter}: {old_value} -> {new_value}. Reason: {reason}. Action: {action}"
    await store_performance_insight(insight, {
        "action": action,
        "parameter": parameter,
        "old_value": str(old_value),
        "new_value": str(new_value),
        "reason": reason,
    })
