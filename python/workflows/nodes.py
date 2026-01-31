"""
Workflow Nodes - Executable node types for workflow automation.

Provides code execution, HTTP request, and AI agent nodes.
"""

import asyncio
import json
import logging
from typing import Any, Dict

logger = logging.getLogger("FusionWorkflowNodes")


async def execute_code_node(config: Dict[str, Any], context: Dict[str, Any]) -> Dict:
    """
    Execute a code node (sandboxed Python/JS).

    Config:
        language: "python" or "javascript"
        code: str - code to execute
        timeout: int - timeout in seconds (default 30)
    """
    language = config.get("language", "python")
    code = config.get("code", "")
    timeout = config.get("timeout", 30)

    if not code:
        return {"success": False, "error": "No code provided"}

    try:
        from python.security.sandbox import get_sandbox, SandboxConfig

        sandbox = get_sandbox()
        sandbox_config = SandboxConfig(
            timeout_seconds=timeout,
            network_enabled=config.get("network", False),
        )

        if language == "python":
            # Inject context as JSON env var
            context_json = json.dumps(context, default=str)
            cmd = f"WORKFLOW_CONTEXT='{context_json}' python3 -c \"{code}\""
        elif language == "javascript":
            cmd = f"node -e \"{code}\""
        else:
            return {"success": False, "error": f"Unsupported language: {language}"}

        result = await sandbox.execute(cmd, sandbox_config)
        return {
            "success": result.success,
            "output": result.stdout,
            "error": result.stderr if not result.success else None,
            "exit_code": result.exit_code,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def execute_http_node(config: Dict[str, Any], context: Dict[str, Any]) -> Dict:
    """
    Execute an HTTP request node.

    Config:
        url: str - request URL
        method: str - HTTP method (GET, POST, etc.)
        headers: dict - request headers
        body: dict - request body (for POST/PUT)
        timeout: int - timeout in seconds
    """
    url = config.get("url", "")
    method = config.get("method", "GET").upper()
    headers = config.get("headers", {})
    body = config.get("body")
    timeout = config.get("timeout", 30)

    if not url:
        return {"success": False, "error": "No URL provided"}

    # Interpolate context variables in URL
    for key, value in context.items():
        if isinstance(value, str):
            url = url.replace(f"{{{key}}}", value)

    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            kwargs = {
                "headers": headers,
                "timeout": aiohttp.ClientTimeout(total=timeout),
            }
            if body and method in ("POST", "PUT", "PATCH"):
                kwargs["json"] = body

            http_method = getattr(session, method.lower(), session.get)
            async with http_method(url, **kwargs) as resp:
                response_text = await resp.text()
                try:
                    response_data = json.loads(response_text)
                except (json.JSONDecodeError, ValueError):
                    response_data = response_text

                return {
                    "success": resp.status < 400,
                    "output": response_data,
                    "status_code": resp.status,
                    "headers": dict(resp.headers),
                }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def execute_agent_node(config: Dict[str, Any], context: Dict[str, Any]) -> Dict:
    """
    Execute an AI agent node (subagent wrapper).

    Config:
        agent: str - subagent name (e.g., "verifier", "explorer")
        task: str - task description for the agent
        config: dict - agent-specific configuration
    """
    agent_name = config.get("agent", "")
    task = config.get("task", "")

    if not agent_name or not task:
        return {"success": False, "error": "agent and task required"}

    # Interpolate context into task
    for key, value in context.items():
        if isinstance(value, str):
            task = task.replace(f"{{{key}}}", value)

    try:
        from python.subagents.base_subagent import get_subagent
        agent = get_subagent(agent_name, config=config.get("config"))
        if not agent:
            return {"success": False, "error": f"Unknown agent: {agent_name}"}

        result = await agent.execute(task)
        return {
            "success": result.success,
            "output": result.summary,
            "details": result.details,
            "issues": result.issues,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def execute_condition_node(config: Dict[str, Any], context: Dict[str, Any]) -> Dict:
    """
    Execute a condition node (branching logic).

    Config:
        expression: str - Python expression to evaluate
        true_value: any - value if true
        false_value: any - value if false
    """
    expression = config.get("expression", "True")
    try:
        result = eval(expression, {"__builtins__": {}}, context)
        return {
            "success": True,
            "output": bool(result),
            "branch": "true" if result else "false",
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def execute_transform_node(config: Dict[str, Any], context: Dict[str, Any]) -> Dict:
    """
    Execute a data transform node.

    Config:
        input_key: str - context key to read from
        transform: str - "json_parse", "json_stringify", "split", "join", "filter"
        params: dict - transform-specific params
    """
    input_key = config.get("input_key", "")
    transform = config.get("transform", "")
    params = config.get("params", {})

    data = context.get(input_key)
    if data is None:
        return {"success": False, "error": f"Input key '{input_key}' not found in context"}

    try:
        if transform == "json_parse":
            output = json.loads(data) if isinstance(data, str) else data
        elif transform == "json_stringify":
            output = json.dumps(data, default=str)
        elif transform == "split":
            output = data.split(params.get("delimiter", "\n"))
        elif transform == "join":
            output = params.get("delimiter", "\n").join(data)
        elif transform == "filter":
            key = params.get("key", "")
            value = params.get("value", "")
            if isinstance(data, list):
                output = [item for item in data if item.get(key) == value]
            else:
                output = data
        else:
            output = data

        return {"success": True, "output": output}
    except Exception as e:
        return {"success": False, "error": str(e)}
