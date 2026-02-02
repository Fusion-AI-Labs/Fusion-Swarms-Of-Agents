import asyncio
from python.helpers.tool import Tool, Response


class SwarmOrchestrate(Tool):
    """Agent tool: create and execute a swarm plan from a task description.

    Args expected in self.args:
        task (str): Task description.
        priority (str): "low", "medium", "high", or "critical". Default "medium".
    """

    async def execute(self, **kwargs) -> Response:
        task = self.args.get("task", "").strip()
        priority = self.args.get("priority", "medium").strip().lower()

        if not task:
            return Response(message="Error: 'task' argument is required.", break_loop=False)

        if priority not in ("low", "medium", "high", "critical"):
            priority = "medium"

        try:
            from python.swarms.planner import SwarmPlanner
            from python.swarms.executor import SwarmExecutor
            from python.swarms.review import SwarmReviewer
            from python.swarms.storage import SwarmStorage

            # Create plan
            planner = SwarmPlanner()
            plan = await planner.create_plan(task=task, priority=priority)
            SwarmStorage.get_instance().save_plan(plan)

            # Set up SocketIO callback
            def on_update(data):
                try:
                    from python.helpers.socket_handler import get_socketio
                    sio = get_socketio()
                    if sio:
                        sio.emit("swarm_update", data)
                except Exception:
                    pass

            # Execute plan
            executor = SwarmExecutor(on_update=on_update)
            execution = await executor.execute_plan(plan)

            # Review
            reviewer = SwarmReviewer()
            review_result = await reviewer.review_execution(execution)

            # If review failed and there are fixable issues, attempt fixes
            if not review_result.get("passed") and review_result.get("issues"):
                fixed = await reviewer.fix_issues(execution, review_result["issues"])
                if fixed:
                    review_result = await reviewer.review_execution(execution)

            # Build response
            lines = [
                f"Swarm Execution: {execution.status.value}",
                f"Plan ID: {plan.id}",
                f"Execution ID: {execution.id}",
                f"Steps: {len(plan.steps)}",
                "",
            ]

            for step in plan.steps:
                status_icon = {
                    "completed": "[OK]",
                    "failed": "[FAIL]",
                    "skipped": "[SKIP]",
                    "running": "[...]",
                    "pending": "[ ]",
                }.get(step.status.value, "[?]")
                lines.append(f"  {status_icon} {step.description[:60]} ({step.worker_type.value}:{step.model or 'default'})")
                if step.error:
                    lines.append(f"       Error: {step.error[:100]}")

            lines.append("")
            lines.append(f"Review: {'PASSED' if review_result.get('passed') else 'ISSUES FOUND'}")

            # Include the last step's result as the main output
            completed_steps = [s for s in plan.steps if s.status.value == "completed" and s.result]
            if completed_steps:
                last_result = completed_steps[-1].result
                lines.append("")
                lines.append("--- Result ---")
                lines.append(last_result[:3000])

            return Response(message="\n".join(lines), break_loop=False)

        except Exception as e:
            return Response(message=f"Swarm orchestration error: {e}", break_loop=False)
