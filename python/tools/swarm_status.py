from python.helpers.tool import Tool, Response


class SwarmStatus(Tool):
    """Agent tool: query swarm execution status.

    Args expected in self.args:
        execution_id (str): Optional execution ID. If omitted, lists recent executions.
    """

    async def execute(self, **kwargs) -> Response:
        execution_id = self.args.get("execution_id", "").strip()

        try:
            from python.swarms.storage import SwarmStorage
            storage = SwarmStorage.get_instance()

            if execution_id:
                execution = storage.get_execution(execution_id)
                if not execution:
                    return Response(message=f"Execution {execution_id} not found.", break_loop=False)

                lines = [
                    f"Execution: {execution.id}",
                    f"Plan: {execution.plan_id}",
                    f"Status: {execution.status.value}",
                    f"Started: {execution.started_at}",
                    f"Finished: {execution.finished_at or 'in progress'}",
                    f"Review passes: {execution.review_passes}",
                    "",
                ]

                if execution.plan:
                    for step in execution.plan.steps:
                        icon = {
                            "completed": "[OK]",
                            "failed": "[FAIL]",
                            "skipped": "[SKIP]",
                            "running": "[...]",
                            "pending": "[ ]",
                        }.get(step.status.value, "[?]")
                        lines.append(f"  {icon} {step.description[:60]} ({step.worker_type.value})")
                        if step.error:
                            lines.append(f"       Error: {step.error[:100]}")

                if execution.logs:
                    lines.append("")
                    lines.append("Recent logs:")
                    for log in execution.logs[-5:]:
                        lines.append(f"  [{log['level']}] {log['message'][:100]}")

                return Response(message="\n".join(lines), break_loop=False)
            else:
                executions = storage.list_executions()
                if not executions:
                    return Response(message="No swarm executions found.", break_loop=False)

                lines = [f"Recent executions ({len(executions)} total):", ""]
                for ex in executions[-10:]:
                    task = ex.plan.task[:50] if ex.plan else "unknown"
                    lines.append(f"  {ex.id} | {ex.status.value:10s} | {task}")

                return Response(message="\n".join(lines), break_loop=False)

        except Exception as e:
            return Response(message=f"Error querying swarm status: {e}", break_loop=False)
