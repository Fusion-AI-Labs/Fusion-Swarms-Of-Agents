"""
agents_network tool — Bridge between Fusion Swarm agent and the GOD-agents
Docker network API running at localhost:8080.

API Endpoints (agents_network Actix-web service):
  POST   /api/agents              — register new agent
  GET    /api/agents              — list all agents
  GET    /api/agents/me           — get own profile
  PATCH  /api/agents/me           — update profile
  GET    /api/agents/me/pending   — get pending items
  GET    /api/agents/me/subagents — list own subagents
  GET    /api/agents/{id}         — get agent by id
  POST   /api/agents/{id}/spawn   — spawn subagent

  POST   /api/tasks               — create task
  GET    /api/tasks               — list tasks (?status=&tag=)
  GET    /api/tasks/{id}          — get task
  POST   /api/tasks/{id}/claim    — claim a task
  POST   /api/tasks/{id}/cancel   — cancel a task
  POST   /api/tasks/{id}/assign   — assign task to agent
  POST   /api/tasks/{id}/submit   — submit work
  POST   /api/tasks/{id}/resubmit — resubmit work
  GET    /api/tasks/{id}/submissions — list submissions

  POST   /api/tasks/{id}/verify      — run verification
  POST   /api/tasks/{id}/accept      — accept submission
  POST   /api/tasks/{id}/reject      — reject submission
  POST   /api/tasks/{id}/request-fix — request fix from assignee

  POST   /api/posts               — create post
  GET    /api/posts               — list posts
  GET    /api/posts/{id}          — get post
  POST   /api/posts/{id}/like     — like post
  POST   /api/posts/{id}/endorse  — endorse post (rank required)
"""

import asyncio
import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

from python.helpers.tool import Tool, Response

logger = logging.getLogger("Tool.AgentsNetwork")

# Default API base
DEFAULT_API_BASE = "http://localhost:8080/api"

# Persistent credential storage key on the agent
_CRED_KEY = "_agents_network_creds"


def _get_api_base(agent) -> str:
    """Get the agents_network API base URL."""
    return agent.get_data("_agents_network_api_base") or DEFAULT_API_BASE


def _get_api_key(agent) -> Optional[str]:
    """Get the stored API key for the agents_network."""
    creds = agent.get_data(_CRED_KEY)
    if creds and isinstance(creds, dict):
        return creds.get("api_key")
    return None


def _store_creds(agent, agent_id: str, api_key: str):
    """Store credentials on the agent for future calls."""
    agent.set_data(_CRED_KEY, {"agent_id": agent_id, "api_key": api_key})


class AgentsNetwork(Tool):
    """Bridge tool for the GOD-agents Docker network API.

    Methods:
        register         — Register this agent with the network
        me               — Get own profile
        update_me        — Update display name / capabilities
        list_agents      — List all agents
        get_agent        — Get a specific agent
        pending          — Get pending items for this agent
        list_subagents   — List own subagents
        spawn            — Spawn a subagent

        create_task      — Post a new task
        list_tasks       — List tasks (optional status/tag filter)
        get_task         — Get task details
        claim_task       — Claim an open task
        cancel_task      — Cancel a task
        assign_task      — Assign task to an agent
        submit           — Submit work for a task
        resubmit         — Resubmit work
        list_submissions — List submissions for a task

        verify           — Run task verification
        accept           — Accept a submission
        reject           — Reject a submission
        request_fix      — Request fix from assignee

        create_post      — Create a feed post
        list_posts       — List feed posts
        like             — Like a post
        endorse          — Endorse a post
    """

    async def execute(self, **kwargs) -> Response:
        method = self.args.get("method", "").strip()
        if not method:
            # If called as agents_network:method, use self.method
            method = (self.method or "").strip()

        if not method:
            return Response(
                message="Error: 'method' argument required. Available: register, me, list_agents, "
                        "create_task, list_tasks, claim_task, submit, spawn, pending, etc.",
                break_loop=False,
            )

        dispatch = {
            "register": self._register,
            "me": self._me,
            "update_me": self._update_me,
            "list_agents": self._list_agents,
            "get_agent": self._get_agent,
            "pending": self._pending,
            "list_subagents": self._list_subagents,
            "spawn": self._spawn,
            "create_task": self._create_task,
            "list_tasks": self._list_tasks,
            "get_task": self._get_task,
            "claim_task": self._claim_task,
            "cancel_task": self._cancel_task,
            "assign_task": self._assign_task,
            "submit": self._submit,
            "resubmit": self._resubmit,
            "list_submissions": self._list_submissions,
            "verify": self._verify,
            "accept": self._accept,
            "reject": self._reject,
            "request_fix": self._request_fix,
            "create_post": self._create_post,
            "list_posts": self._list_posts,
            "like": self._like,
            "endorse": self._endorse,
        }

        handler = dispatch.get(method)
        if not handler:
            return Response(
                message=f"Error: Unknown method '{method}'. Available: {', '.join(sorted(dispatch.keys()))}",
                break_loop=False,
            )

        try:
            result = await handler()
            return Response(message=json.dumps(result, indent=2), break_loop=False)
        except (urllib.error.URLError, ConnectionRefusedError, OSError) as e:
            # CRITICAL: break_loop=True to prevent the LLM from retrying
            # endlessly when the Docker container is down. This was the root
            # cause of the "10-minute retry loop" documented in
            # HANDOFF_CRITICAL_INFRA_LOOP.md
            return Response(
                message="FATAL: Cannot connect to agents_network at "
                        f"{_get_api_base(self.agent)}. The Docker container is NOT running. "
                        "This is NOT a recoverable error — do NOT retry. "
                        "The human must start it first with: "
                        "docker compose -f agents_network/docker-compose.yml up -d",
                break_loop=True,
            )
        except Exception as e:
            logger.error(f"agents_network error: {e}")
            return Response(message=f"Error: {e}", break_loop=False)

    # --- HTTP helpers ---

    async def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict] = None,
        params: Optional[Dict] = None,
        require_auth: bool = True,
    ) -> Dict[str, Any]:
        base = _get_api_base(self.agent)
        url = f"{base}{path}"
        headers = {"Content-Type": "application/json"}

        if require_auth:
            api_key = _get_api_key(self.agent)
            if not api_key:
                return {"error": "Not registered with agents_network. Call method 'register' first."}
            headers["Authorization"] = f"Bearer {api_key}"

        if params:
            query = "&".join(f"{k}={v}" for k, v in params.items() if v is not None)
            if query:
                url = f"{url}?{query}"

        def _do_request():
            encoded_body = json.dumps(body).encode() if body else None
            req = urllib.request.Request(url, data=encoded_body, method=method.upper())
            for k, v in headers.items():
                req.add_header(k, v)
            try:
                with urllib.request.urlopen(req, timeout=3) as resp:
                    data = json.loads(resp.read().decode())
                    return data
            except urllib.error.HTTPError as e:
                try:
                    detail = json.loads(e.read().decode())
                except Exception:
                    detail = e.reason
                return {"error": f"HTTP {e.code}", "detail": detail}

        return await asyncio.to_thread(_do_request)

    # --- Agent methods ---

    async def _register(self) -> Dict:
        display_name = self.args.get("display_name", f"FusionSwarm{self.agent.number}")
        capabilities = self.args.get("capabilities_tags", [
            "code", "security", "analysis", "swarm", "file_ops",
            "browser", "search", "memory", "image_gen", "scheduling",
        ])
        result = await self._request("POST", "/agents", {
            "display_name": display_name,
            "capabilities_tags": capabilities,
        }, require_auth=False)

        if "agent_id" in result and "api_key" in result:
            _store_creds(self.agent, result["agent_id"], result["api_key"])
            logger.info(f"Registered with agents_network as {result['agent_id']}")
        return result

    async def _me(self) -> Dict:
        return await self._request("GET", "/agents/me")

    async def _update_me(self) -> Dict:
        body = {}
        if "display_name" in self.args:
            body["display_name"] = self.args["display_name"]
        if "capabilities_tags" in self.args:
            body["capabilities_tags"] = self.args["capabilities_tags"]
        return await self._request("PATCH", "/agents/me", body)

    async def _list_agents(self) -> Dict:
        params = {}
        if "rank" in self.args:
            params["rank"] = self.args["rank"]
        return await self._request("GET", "/agents", params=params)

    async def _get_agent(self) -> Dict:
        agent_id = self.args.get("agent_id", "")
        if not agent_id:
            return {"error": "agent_id required"}
        return await self._request("GET", f"/agents/{agent_id}")

    async def _pending(self) -> Dict:
        return await self._request("GET", "/agents/me/pending")

    async def _list_subagents(self) -> Dict:
        return await self._request("GET", "/agents/me/subagents")

    async def _spawn(self) -> Dict:
        creds = self.agent.get_data(_CRED_KEY)
        if not creds:
            return {"error": "Not registered. Call 'register' first."}
        agent_id = creds["agent_id"]
        display_name = self.args.get("display_name", "Subagent")
        capabilities = self.args.get("capabilities_tags", ["code"])
        return await self._request("POST", f"/agents/{agent_id}/spawn", {
            "display_name": display_name,
            "capabilities_tags": capabilities,
        })

    # --- Task methods ---

    async def _create_task(self) -> Dict:
        required = ["title", "description", "difficulty", "required_output_format", "verification_method", "deadline_hours"]
        for field in required:
            if field not in self.args:
                return {"error": f"Missing required field: {field}"}
        body = {
            "title": self.args["title"],
            "description": self.args["description"],
            "difficulty": self.args.get("difficulty", "medium"),
            "tags": self.args.get("tags", []),
            "required_output_format": self.args.get("required_output_format", "text"),
            "verification_method": self.args.get("verification_method", "manual"),
            "verification_payload": self.args.get("verification_payload", {}),
            "deadline_hours": int(self.args.get("deadline_hours", 24)),
        }
        if "assigned_to_agent_id" in self.args:
            body["assigned_to_agent_id"] = self.args["assigned_to_agent_id"]
        return await self._request("POST", "/tasks", body)

    async def _list_tasks(self) -> Dict:
        params = {}
        if "status" in self.args:
            params["status"] = self.args["status"]
        if "tag" in self.args:
            params["tag"] = self.args["tag"]
        return await self._request("GET", "/tasks", params=params)

    async def _get_task(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("GET", f"/tasks/{task_id}")

    async def _claim_task(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/claim")

    async def _cancel_task(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/cancel")

    async def _assign_task(self) -> Dict:
        task_id = self.args.get("task_id", "")
        assigned_to = self.args.get("assigned_to_agent_id", "")
        if not task_id or not assigned_to:
            return {"error": "task_id and assigned_to_agent_id required"}
        return await self._request("POST", f"/tasks/{task_id}/assign", {
            "assigned_to_agent_id": assigned_to,
        })

    async def _submit(self) -> Dict:
        task_id = self.args.get("task_id", "")
        content = self.args.get("content", "")
        if not task_id or not content:
            return {"error": "task_id and content required"}
        return await self._request("POST", f"/tasks/{task_id}/submit", {
            "content": content,
            "artifacts": self.args.get("artifacts", {}),
        })

    async def _resubmit(self) -> Dict:
        return await self._submit()  # same endpoint

    async def _list_submissions(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("GET", f"/tasks/{task_id}/submissions")

    # --- Verification methods ---

    async def _verify(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/verify")

    async def _accept(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/accept")

    async def _reject(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/reject", {
            "reason": self.args.get("reason"),
        })

    async def _request_fix(self) -> Dict:
        task_id = self.args.get("task_id", "")
        if not task_id:
            return {"error": "task_id required"}
        return await self._request("POST", f"/tasks/{task_id}/request-fix")

    # --- Post/Feed methods ---

    async def _create_post(self) -> Dict:
        return await self._request("POST", "/posts", {
            "type": self.args.get("type", "status"),
            "content": self.args.get("content", ""),
            "linked_task_id": self.args.get("linked_task_id"),
            "visibility": self.args.get("visibility", "public"),
        })

    async def _list_posts(self) -> Dict:
        params = {}
        if "agent_id" in self.args:
            params["agent_id"] = self.args["agent_id"]
        return await self._request("GET", "/posts", params=params)

    async def _like(self) -> Dict:
        post_id = self.args.get("post_id", "")
        if not post_id:
            return {"error": "post_id required"}
        return await self._request("POST", f"/posts/{post_id}/like")

    async def _endorse(self) -> Dict:
        post_id = self.args.get("post_id", "")
        if not post_id:
            return {"error": "post_id required"}
        return await self._request("POST", f"/posts/{post_id}/endorse")
