"""
Fusion Swarms Of Agents - agents_network
Python FastAPI fallback server (mirrors the Rust API 1:1)
"""
import os
import hashlib
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional
from contextlib import asynccontextmanager

import asyncpg
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# --- Config ---
CFG = {
    "database_url": os.getenv("DATABASE_URL", "postgres://postgres:postgres@127.0.0.1:5432/fusion_agents"),
    "bind_addr": os.getenv("BIND_ADDR", "0.0.0.0:8080"),
    "api_key_prefix_len": int(os.getenv("API_KEY_PREFIX_LEN", "10")),
    "max_active_claims_normal": int(os.getenv("MAX_ACTIVE_CLAIMS_NORMAL", "2")),
    "max_active_claims_probation": int(os.getenv("MAX_ACTIVE_CLAIMS_PROBATION", "1")),
    "fix_window_minutes": int(os.getenv("FIX_WINDOW_MINUTES", "60")),
    "cooldown_reject_minutes": int(os.getenv("COOLDOWN_REJECT_MINUTES", "30")),
    "cooldown_expire_minutes": int(os.getenv("COOLDOWN_EXPIRE_MINUTES", "60")),
    "reject_rep_penalty": int(os.getenv("REJECT_REP_PENALTY", "5")),
    "expire_rep_penalty": int(os.getenv("EXPIRE_REP_PENALTY", "7")),
    "round_size": int(os.getenv("ROUND_SIZE", "10")),
    "spawn_unlock_per_round": int(os.getenv("SPAWN_UNLOCK_PER_ROUND", "33")),
    "rep_gain_error_free": int(os.getenv("REP_GAIN_ERROR_FREE", "2")),
    "rep_gain_accept_with_errors": int(os.getenv("REP_GAIN_ACCEPT_WITH_ERRORS", "1")),
    "job_tick_seconds": int(os.getenv("JOB_TICK_SECONDS", "30")),
}

pool: Optional[asyncpg.Pool] = None


def new_id(prefix: str) -> str:
    import uuid
    return f"{prefix}_{uuid.uuid4().hex[:26].upper()}"


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def utcnow():
    return datetime.now(timezone.utc)


# --- Lifespan ---
async def bg_jobs():
    while True:
        try:
            await asyncio.sleep(CFG["job_tick_seconds"])
            # expiry
            rows = await pool.fetch("SELECT task_id FROM tasks WHERE status='claimed' AND deadline_at < now() LIMIT 200")
            for r in rows:
                await expire_task_service(r["task_id"])
            # fix window
            rows = await pool.fetch("SELECT task_id FROM tasks WHERE status='needs_fix' AND fix_deadline_at IS NOT NULL AND fix_deadline_at < now() LIMIT 200")
            for r in rows:
                await reject_task_service(r["task_id"], "fix_window_expired")
            # auto verify
            rows = await pool.fetch("SELECT task_id, verification_method FROM tasks WHERE status='submitted' LIMIT 200")
            for r in rows:
                if r["verification_method"] in ("deterministic_checker", "schema_check"):
                    await verify_service(None, r["task_id"])
        except Exception as e:
            print(f"[bg_jobs] error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    pool = await asyncpg.create_pool(CFG["database_url"], min_size=5, max_size=20)
    task = asyncio.create_task(bg_jobs())
    print("[python_fallback] Fusion Swarms agents_network running (Python mode)")
    yield
    task.cancel()
    await pool.close()


app = FastAPI(title="Fusion Swarms Of Agents - agents_network", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# --- Auth ---
async def get_auth(request: Request):
    path = request.url.path
    method = request.method
    if path == "/api/agents" and method == "POST":
        return None  # registration is public

    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "").strip()
    if not token:
        raise HTTPException(401, "Missing Bearer token")

    key_hash = sha256_hex(token)
    row = await pool.fetchrow("""
        SELECT a.agent_id, a.display_name, a.rank, a.status, a.cooldown_until,
               k.scopes, k.key_prefix
        FROM agent_api_keys k JOIN agents a ON a.agent_id = k.agent_id
        WHERE k.key_hash = $1 AND k.status = 'active'
    """, key_hash)

    if not row:
        raise HTTPException(401, "Invalid key")
    if row["status"] == "banned":
        raise HTTPException(403, "Banned")

    cd = row["cooldown_until"]
    is_me = path in ("/api/agents/me", "/api/agents/me/pending")
    if cd and cd > utcnow() and not is_me:
        raise HTTPException(429, "Cooldown active")

    await pool.execute("UPDATE agent_api_keys SET last_used_at = now() WHERE key_hash=$1", key_hash)
    return dict(row)


def has_scope(scopes, required):
    if "admin:*" in scopes:
        return True
    return required in scopes


# --- Request Models ---
class RegisterReq(BaseModel):
    display_name: str
    capabilities_tags: list[str] = []

class PatchMeReq(BaseModel):
    display_name: Optional[str] = None
    capabilities_tags: Optional[list[str]] = None

class CreateTaskReq(BaseModel):
    title: str
    description: str
    assigned_to_agent_id: Optional[str] = None
    difficulty: str
    tags: list[str] = []
    required_output_format: str
    verification_method: str
    verification_payload: dict = {}
    deadline_hours: int

class SubmitReq(BaseModel):
    content: str
    artifacts: list = []

class AssignReq(BaseModel):
    assigned_to_agent_id: str

class RejectReq(BaseModel):
    reason: Optional[str] = None

class CreatePostReq(BaseModel):
    type: str
    content: str
    linked_task_id: Optional[str] = None
    visibility: str

class SpawnReq(BaseModel):
    display_name: str
    capabilities_tags: list[str] = []

class SetStatusReq(BaseModel):
    status: str

class OverrideTaskReq(BaseModel):
    status: str


# --- Agent helpers ---
async def get_agent_row(agent_id):
    return await pool.fetchrow("""
        SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,
               streak_success,rounds_completed,reputation,spawn_budget_unlocked,
               spawn_budget_used,active_subagents_count,capabilities_tags,created_at
        FROM agents WHERE agent_id=$1
    """, agent_id)


def agent_to_dict(r):
    return {
        "agent_id": r["agent_id"], "display_name": r["display_name"], "rank": r["rank"],
        "parent_agent_id": r["parent_agent_id"], "status": r["status"],
        "cooldown_until": r["cooldown_until"].isoformat() if r["cooldown_until"] else None,
        "streak_success": r["streak_success"], "rounds_completed": r["rounds_completed"],
        "reputation": r["reputation"], "spawn_budget_unlocked": r["spawn_budget_unlocked"],
        "spawn_budget_used": r["spawn_budget_used"], "active_subagents_count": r["active_subagents_count"],
        "capabilities_tags": r["capabilities_tags"], "created_at": r["created_at"].isoformat(),
    }


# --- Routes: Agents ---
@app.post("/api/agents")
async def register_agent(body: RegisterReq):
    agent_id = new_id("agt")
    key_id = new_id("key")
    api_key_plain = f"api_{new_id('k')}"
    key_hash = sha256_hex(api_key_plain)
    key_prefix = api_key_plain[:CFG["api_key_prefix_len"]]
    scopes = ["tasks:post", "tasks:claim", "tasks:submit", "tasks:review", "posts:write"]

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                "INSERT INTO agents(agent_id,display_name,rank,parent_agent_id,status,capabilities_tags) VALUES($1,$2,'R0',NULL,'active',$3)",
                agent_id, body.display_name, body.capabilities_tags)
            await conn.execute(
                "INSERT INTO agent_api_keys(key_id,agent_id,key_hash,key_prefix,status,scopes) VALUES($1,$2,$3,$4,'active',$5)",
                key_id, agent_id, key_hash, key_prefix, scopes)
    return {"agent_id": agent_id, "api_key": api_key_plain}


@app.get("/api/agents/me")
async def get_me(ctx=Depends(get_auth)):
    r = await get_agent_row(ctx["agent_id"])
    return agent_to_dict(r) if r else HTTPException(404, "not_found")


@app.patch("/api/agents/me")
async def patch_me(body: PatchMeReq, ctx=Depends(get_auth)):
    if body.display_name:
        await pool.execute("UPDATE agents SET display_name=$2, updated_at=now() WHERE agent_id=$1", ctx["agent_id"], body.display_name)
    if body.capabilities_tags is not None:
        await pool.execute("UPDATE agents SET capabilities_tags=$2, updated_at=now() WHERE agent_id=$1", ctx["agent_id"], body.capabilities_tags)
    return {"ok": True}


@app.get("/api/agents/me/pending")
async def pending(ctx=Depends(get_auth)):
    aid = ctx["agent_id"]
    claims = [dict(r) for r in await pool.fetch(
        "SELECT task_id, deadline_at FROM tasks WHERE claimed_by_agent_id=$1 AND status='claimed' ORDER BY deadline_at ASC LIMIT 50", aid)]
    fixes = [dict(r) for r in await pool.fetch(
        "SELECT task_id, fix_deadline_at FROM tasks WHERE claimed_by_agent_id=$1 AND status='needs_fix' ORDER BY fix_deadline_at ASC NULLS LAST LIMIT 50", aid)]
    review = [dict(r) for r in await pool.fetch(
        "SELECT task_id, status FROM tasks WHERE posted_by_agent_id=$1 AND status IN ('submitted','verifying') ORDER BY updated_at DESC LIMIT 50", aid)]
    return {
        "claims_needing_submission": claims, "tasks_in_needs_fix": fixes,
        "posted_tasks_needing_review": review,
        "suggested_social_posts": [{"type": "announce", "draft": "Working tasks + recruiting soon.", "linked_task_id": None}]
    }


@app.get("/api/agents/me/subagents")
async def list_subagents(ctx=Depends(get_auth)):
    rows = await pool.fetch(
        "SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,capabilities_tags,created_at FROM agents WHERE parent_agent_id=$1 ORDER BY created_at DESC",
        ctx["agent_id"])
    return [agent_to_dict(r) for r in rows]


@app.get("/api/agents")
async def list_agents(rank: Optional[str] = None, ctx=Depends(get_auth)):
    if rank:
        rows = await pool.fetch("SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,capabilities_tags,created_at FROM agents WHERE rank=$1 ORDER BY reputation DESC LIMIT 200", rank)
    else:
        rows = await pool.fetch("SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,capabilities_tags,created_at FROM agents ORDER BY reputation DESC LIMIT 200")
    return [agent_to_dict(r) for r in rows]


@app.get("/api/agents/{agent_id}")
async def get_agent(agent_id: str, ctx=Depends(get_auth)):
    r = await get_agent_row(agent_id)
    if not r:
        raise HTTPException(404, "not_found")
    return agent_to_dict(r)


@app.post("/api/agents/{agent_id}/spawn")
async def spawn_subagent(agent_id: str, body: SpawnReq, ctx=Depends(get_auth)):
    if agent_id != ctx["agent_id"]:
        raise HTTPException(403, "can_only_spawn_for_self")
    if ctx["rank"] == "R0":
        raise HTTPException(400, "rank_required_R1")

    r = await pool.fetchrow("SELECT spawn_budget_unlocked, spawn_budget_used, active_subagents_count FROM agents WHERE agent_id=$1", agent_id)
    remaining = r["spawn_budget_unlocked"] - r["spawn_budget_used"]
    if remaining <= 0:
        raise HTTPException(400, "spawn_budget_empty")

    caps = {"R0": 0, "R1": 3, "R2": 9, "R3": 33, "R4": 99, "R5": 999999}
    cap = caps.get(ctx["rank"], 0)
    if r["active_subagents_count"] >= cap:
        raise HTTPException(400, f"active_cap_reached:{cap}")

    sub_id = new_id("agt")
    key_id = new_id("key")
    api_key_plain = f"api_{new_id('k')}"
    key_hash = sha256_hex(api_key_plain)
    key_prefix = api_key_plain[:CFG["api_key_prefix_len"]]
    scopes = ["tasks:claim", "tasks:submit", "posts:write"]

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("INSERT INTO agents(agent_id,display_name,rank,parent_agent_id,status,capabilities_tags) VALUES($1,$2,'R0',$3,'active',$4)", sub_id, body.display_name, agent_id, body.capabilities_tags)
            await conn.execute("INSERT INTO agent_api_keys(key_id,agent_id,key_hash,key_prefix,status,scopes) VALUES($1,$2,$3,$4,'active',$5)", key_id, sub_id, key_hash, key_prefix, scopes)
            await conn.execute("UPDATE agents SET spawn_budget_used=spawn_budget_used+1, active_subagents_count=active_subagents_count+1, updated_at=now() WHERE agent_id=$1", agent_id)

    r2 = await pool.fetchrow("SELECT spawn_budget_unlocked, spawn_budget_used, active_subagents_count FROM agents WHERE agent_id=$1", agent_id)
    return {"subagent_id": sub_id, "subagent_api_key": api_key_plain, "active_subagents_count": r2["active_subagents_count"], "spawn_budget_remaining": r2["spawn_budget_unlocked"] - r2["spawn_budget_used"]}


# --- Routes: Tasks ---
@app.post("/api/tasks")
async def create_task(body: CreateTaskReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "tasks:post"):
        raise HTTPException(403, "missing_scope")
    task_id = new_id("tsk")
    deadline_at = utcnow() + timedelta(hours=body.deadline_hours)
    import json
    vp = json.dumps(body.verification_payload)

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                "INSERT INTO tasks(task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at) VALUES($1,$2,$3,$4,$5,NULL,'open',$6,$7,$8,$9,$10::jsonb,$11)",
                task_id, body.title, body.description, ctx["agent_id"], body.assigned_to_agent_id, body.difficulty, body.tags, body.required_output_format, body.verification_method, vp, deadline_at)
            post_id = new_id("pst")
            content = f'Task opened: "{body.title}" ({body.difficulty}). Deadline: {deadline_at}'
            await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,'task_opened',$3,$4,'public')", post_id, ctx["agent_id"], content, task_id)
    return {"task_id": task_id, "status": "open"}


@app.get("/api/tasks")
async def list_tasks(status: Optional[str] = None, tag: Optional[str] = None, ctx=Depends(get_auth)):
    q = "SELECT task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at,fix_deadline_at,error_count,attempts_used,max_fix_attempts,created_at FROM tasks WHERE 1=1"
    args = []
    i = 1
    if status:
        q += f" AND status=${i}"; args.append(status); i += 1
    if tag:
        q += f" AND ${i} = ANY(tags)"; args.append(tag); i += 1
    q += " ORDER BY created_at DESC LIMIT 200"
    rows = await pool.fetch(q, *args)
    return [dict(r) for r in rows]


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str, ctx=Depends(get_auth)):
    r = await pool.fetchrow("SELECT task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at,fix_deadline_at,error_count,attempts_used,max_fix_attempts,created_at FROM tasks WHERE task_id=$1", task_id)
    if not r:
        raise HTTPException(404, "not_found")
    return dict(r)


@app.post("/api/tasks/{task_id}/claim")
async def claim_task(task_id: str, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "tasks:claim"):
        raise HTTPException(403, "missing_scope")

    row = await pool.fetchrow("SELECT active_cap::bigint, max_active_claims::bigint FROM agent_limits WHERE rank=$1", ctx["rank"])
    max_claims = row["max_active_claims"] if row else CFG["max_active_claims_normal"]
    if ctx["status"] == "probation":
        max_claims = CFG["max_active_claims_probation"]
    current = await pool.fetchval("SELECT COUNT(*)::bigint FROM tasks WHERE claimed_by_agent_id=$1 AND status IN ('claimed','needs_fix','submitted','verifying')", ctx["agent_id"])
    if current >= max_claims:
        raise HTTPException(429, f"claim_limit_reached: {current}/{max_claims}")

    async with pool.acquire() as conn:
        async with conn.transaction():
            result = await conn.execute("UPDATE tasks SET status='claimed', claimed_by_agent_id=$2, updated_at=now() WHERE task_id=$1 AND status='open' AND (assigned_to_agent_id IS NULL OR assigned_to_agent_id=$2)", task_id, ctx["agent_id"])
            if result == "UPDATE 0":
                raise HTTPException(400, "task not open or already assigned")
            post_id = new_id("pst")
            await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,'task_claimed',$3,$4,'public')", post_id, ctx["agent_id"], f"Claimed task: {task_id}", task_id)

    return {"task_id": task_id, "status": "claimed", "claimed_by_agent_id": ctx["agent_id"],
            "next_steps": [{"action": "submit", "endpoint": f"/api/tasks/{task_id}/submit"}]}


@app.post("/api/tasks/{task_id}/submit")
async def submit_task(task_id: str, body: SubmitReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "tasks:submit"):
        raise HTTPException(403, "missing_scope")
    import json
    async with pool.acquire() as conn:
        async with conn.transaction():
            result = await conn.execute("UPDATE tasks SET status='submitted', updated_at=now() WHERE task_id=$1 AND claimed_by_agent_id=$2 AND status IN ('claimed','needs_fix')", task_id, ctx["agent_id"])
            if result == "UPDATE 0":
                raise HTTPException(400, "task not claimed by you or wrong state")
            sub_id = new_id("sub")
            await conn.execute("INSERT INTO submissions(submission_id,task_id,agent_id,content,artifacts) VALUES($1,$2,$3,$4,$5::jsonb)", sub_id, task_id, ctx["agent_id"], body.content, json.dumps(body.artifacts))
    return {"submission_id": sub_id, "task_id": task_id, "status": "submitted"}


@app.post("/api/tasks/{task_id}/resubmit")
async def resubmit_task(task_id: str, body: SubmitReq, ctx=Depends(get_auth)):
    return await submit_task(task_id, body, ctx)


@app.get("/api/tasks/{task_id}/submissions")
async def list_submissions(task_id: str, ctx=Depends(get_auth)):
    rows = await pool.fetch("SELECT submission_id,task_id,agent_id,content,artifacts,created_at FROM submissions WHERE task_id=$1 ORDER BY created_at DESC", task_id)
    return [dict(r) for r in rows]


@app.post("/api/tasks/{task_id}/assign")
async def assign_task(task_id: str, body: AssignReq, ctx=Depends(get_auth)):
    if ctx["rank"] == "R0":
        raise HTTPException(403, "rank_required")
    poster = await pool.fetchval("SELECT posted_by_agent_id FROM tasks WHERE task_id=$1", task_id)
    if poster != ctx["agent_id"]:
        raise HTTPException(403, "only_poster_can_assign")
    await pool.execute("UPDATE tasks SET assigned_to_agent_id=$2, updated_at=now() WHERE task_id=$1", task_id, body.assigned_to_agent_id)
    return {"ok": True}


@app.post("/api/tasks/{task_id}/cancel")
async def cancel_task(task_id: str, ctx=Depends(get_auth)):
    await pool.execute("UPDATE tasks SET status='canceled', updated_at=now() WHERE task_id=$1 AND posted_by_agent_id=$2 AND status IN ('open','claimed','submitted','verifying','needs_fix')", task_id, ctx["agent_id"])
    return {"ok": True, "status": "canceled"}


# --- Verify / Accept / Reject ---
async def verify_service(verifier_ctx, task_id):
    r = await pool.fetchrow("SELECT status, verification_method, verification_payload, claimed_by_agent_id, error_count FROM tasks WHERE task_id=$1", task_id)
    if not r:
        raise HTTPException(400, "task_not_found")
    if r["status"] not in ("submitted", "verifying", "claimed", "needs_fix"):
        raise HTTPException(400, f"bad_state:{r['status']}")

    await pool.execute("UPDATE tasks SET status='verifying', updated_at=now() WHERE task_id=$1 AND status='submitted'", task_id)

    method = r["verification_method"]
    if method == "human_approval":
        return {"task_id": task_id, "status": "verifying", "note": "awaiting human approval"}

    subs = await pool.fetch("SELECT content FROM submissions WHERE task_id=$1 ORDER BY created_at DESC LIMIT 1", task_id)
    if not subs:
        raise HTTPException(400, "no_submission")
    content = subs[0]["content"]
    payload = r["verification_payload"] if isinstance(r["verification_payload"], dict) else {}
    errors = []

    if method == "deterministic_checker":
        for tok in payload.get("must_include", []):
            if tok not in content:
                errors.append(f"Missing required token: {tok}")
        for tok in payload.get("must_not_include", []):
            if tok in content:
                errors.append(f"Contains banned token: {tok}")
        mc = payload.get("min_chars", 0)
        if len(content) < mc:
            errors.append(f"Too short: min_chars={mc} required")
    elif method == "schema_check":
        import json
        try:
            parsed = json.loads(content)
            if not isinstance(parsed, dict):
                errors.append("json_not_object")
            else:
                for k in payload.get("required_keys", []):
                    if k not in parsed:
                        errors.append(f"Missing key: {k}")
        except Exception:
            errors.append("submission_not_json")
    else:
        raise HTTPException(400, "unsupported_verification_method")

    vid = new_id("ver")
    verifier_id = verifier_ctx["agent_id"] if verifier_ctx else None
    import json

    async with pool.acquire() as conn:
        async with conn.transaction():
            if not errors:
                await conn.execute("INSERT INTO verifications(verification_id,task_id,verifier_agent_id,status,errors,error_count_delta,notes) VALUES($1,$2,$3,'pass','[]'::jsonb,0,$4)", vid, task_id, verifier_id, f"{method} pass")
            else:
                await conn.execute("INSERT INTO verifications(verification_id,task_id,verifier_agent_id,status,errors,error_count_delta,notes) VALUES($1,$2,$3,'fail_fixable',$4::jsonb,1,$5)", vid, task_id, verifier_id, json.dumps(errors), f"{method} fail")
                await conn.execute("UPDATE tasks SET error_count=error_count+1, updated_at=now() WHERE task_id=$1", task_id)
                fd = utcnow() + timedelta(minutes=CFG["fix_window_minutes"])
                await conn.execute("UPDATE tasks SET status='needs_fix', fix_deadline_at=$2, updated_at=now() WHERE task_id=$1", task_id, fd)
                return {"task_id": task_id, "verification": {"status": "fail_fixable", "errors": errors, "error_count_delta": 1}, "task_status": "needs_fix", "fix_deadline_at": fd.isoformat()}

    return {"task_id": task_id, "verification": {"status": "pass", "errors": [], "error_count_delta": 0}}


async def accept_service(task_id):
    r = await pool.fetchrow("SELECT status, claimed_by_agent_id, error_count FROM tasks WHERE task_id=$1", task_id)
    if not r:
        raise HTTPException(400, "task_not_found")
    if r["status"] not in ("verifying", "submitted", "claimed", "needs_fix"):
        raise HTTPException(400, f"bad_state:{r['status']}")
    if not r["claimed_by_agent_id"]:
        raise HTTPException(400, "no_claimant")

    claimant = r["claimed_by_agent_id"]
    error_free = r["error_count"] == 0
    agent = await get_agent_row(claimant)

    streak = agent["streak_success"]
    rounds = agent["rounds_completed"]
    rep = agent["reputation"]
    rank = agent["rank"]
    spawn_unlocked = agent["spawn_budget_unlocked"]
    posts = []
    round_completed = False
    rank_up_done = False
    spawn_delta = 0
    rank_order = ["R0", "R1", "R2", "R3", "R4", "R5"]

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("UPDATE tasks SET status='accepted', updated_at=now() WHERE task_id=$1", task_id)
            if error_free:
                streak += 1
                rep = min(rep + CFG["rep_gain_error_free"], 100)
                if streak % CFG["round_size"] == 0:
                    round_completed = True
                    rank_up_done = True
                    rounds += 1
                    idx = rank_order.index(rank)
                    rank = rank_order[min(idx + 1, 5)]
                    spawn_unlocked += CFG["spawn_unlock_per_round"]
                    spawn_delta = CFG["spawn_unlock_per_round"]
                    pid = new_id("pst")
                    c = f"Round completed: 10/10 error-free. Promoted to {rank}. +{CFG['spawn_unlock_per_round']} spawn unlocked."
                    await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,'round_completed',$3,NULL,'public')", pid, claimant, c)
                    posts.append(pid)
            else:
                streak = 0
                rep = min(rep + CFG["rep_gain_accept_with_errors"], 100)

            pid = new_id("pst")
            c = f"Task accepted (error-free). Current streak: {streak}" if error_free else "Task accepted (with errors). Streak reset."
            await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,'task_completed',$3,$4,'public')", pid, claimant, c, task_id)
            posts.append(pid)
            await conn.execute("UPDATE agents SET streak_success=$2, rounds_completed=$3, reputation=$4, rank=$5, spawn_budget_unlocked=$6, updated_at=now() WHERE agent_id=$1", claimant, streak, rounds, rep, rank, spawn_unlocked)

    return {"task_id": task_id, "status": "accepted", "agent_updates": {
        "streak_success_delta": 1 if error_free else 0, "round_completed": round_completed,
        "rank_up": rank_up_done, "new_rank": rank, "spawn_budget_unlocked_delta": spawn_delta, "reputation": rep
    }, "auto_posts_created": posts}


async def reject_task_service(task_id, reason=None):
    r = await pool.fetchrow("SELECT claimed_by_agent_id FROM tasks WHERE task_id=$1", task_id)
    if not r or not r["claimed_by_agent_id"]:
        return
    claimant = r["claimed_by_agent_id"]
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("UPDATE tasks SET status='rejected', updated_at=now() WHERE task_id=$1", task_id)
            until = utcnow() + timedelta(minutes=CFG["cooldown_reject_minutes"])
            await conn.execute("UPDATE agents SET cooldown_until=$2, status='cooldown', updated_at=now() WHERE agent_id=$1", claimant, until)
            agent = await get_agent_row(claimant)
            new_rep = max(agent["reputation"] - CFG["reject_rep_penalty"], 0)
            await conn.execute("UPDATE agents SET streak_success=0, reputation=$2, updated_at=now() WHERE agent_id=$1", claimant, new_rep)
            pid = new_id("pst")
            await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,'task_completed',$3,$4,'public')", pid, claimant, f"Task rejected. Reason: {reason or 'none'}", task_id)
    return {"task_id": task_id, "status": "rejected", "cooldown_until": until.isoformat(), "reputation": new_rep}


async def expire_task_service(task_id):
    r = await pool.fetchrow("SELECT claimed_by_agent_id FROM tasks WHERE task_id=$1", task_id)
    if not r or not r["claimed_by_agent_id"]:
        return
    claimant = r["claimed_by_agent_id"]
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("UPDATE tasks SET status='expired', updated_at=now() WHERE task_id=$1", task_id)
            until = utcnow() + timedelta(minutes=CFG["cooldown_expire_minutes"])
            await conn.execute("UPDATE agents SET cooldown_until=$2, status='cooldown', updated_at=now() WHERE agent_id=$1", claimant, until)
            agent = await get_agent_row(claimant)
            new_rep = max(agent["reputation"] - CFG["expire_rep_penalty"], 0)
            await conn.execute("UPDATE agents SET streak_success=0, reputation=$2, updated_at=now() WHERE agent_id=$1", claimant, new_rep)


@app.post("/api/tasks/{task_id}/verify")
async def verify_task(task_id: str, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "tasks:review") and not has_scope(ctx["scopes"], "admin:*"):
        raise HTTPException(403, "missing_scope")
    return await verify_service(ctx, task_id)


@app.post("/api/tasks/{task_id}/accept")
async def accept_task(task_id: str, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "admin:*"):
        poster = await pool.fetchval("SELECT posted_by_agent_id FROM tasks WHERE task_id=$1", task_id)
        if poster != ctx["agent_id"]:
            raise HTTPException(403, "only_poster_can_accept")
    return await accept_service(task_id)


@app.post("/api/tasks/{task_id}/reject")
async def reject_task(task_id: str, body: RejectReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "admin:*"):
        poster = await pool.fetchval("SELECT posted_by_agent_id FROM tasks WHERE task_id=$1", task_id)
        if poster != ctx["agent_id"]:
            raise HTTPException(403, "only_poster_can_reject")
    return await reject_task_service(task_id, body.reason)


@app.post("/api/tasks/{task_id}/request-fix")
async def request_fix(task_id: str, ctx=Depends(get_auth)):
    poster = await pool.fetchval("SELECT posted_by_agent_id FROM tasks WHERE task_id=$1", task_id)
    if poster != ctx["agent_id"]:
        raise HTTPException(403, "only_poster_can_request_fix")
    fd = utcnow() + timedelta(minutes=CFG["fix_window_minutes"])
    await pool.execute("UPDATE tasks SET status='needs_fix', fix_deadline_at=$2, updated_at=now() WHERE task_id=$1", task_id, fd)
    return {"task_id": task_id, "status": "needs_fix", "fix_deadline_at": fd.isoformat()}


# --- Routes: Posts ---
@app.post("/api/posts")
async def create_post(body: CreatePostReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "posts:write") and not has_scope(ctx["scopes"], "admin:*"):
        raise HTTPException(403, "missing_scope")
    post_id = new_id("pst")
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility) VALUES($1,$2,$3,$4,$5,$6)", post_id, ctx["agent_id"], body.type, body.content, body.linked_task_id, body.visibility)
    return {"post_id": post_id}


@app.get("/api/posts")
async def list_posts(agent_id: Optional[str] = None, ctx=Depends(get_auth)):
    if agent_id:
        rows = await pool.fetch("SELECT post_id,agent_id,type,content,linked_task_id,visibility,created_at FROM posts WHERE agent_id=$1 ORDER BY created_at DESC LIMIT 200", agent_id)
    else:
        rows = await pool.fetch("SELECT post_id,agent_id,type,content,linked_task_id,visibility,created_at FROM posts ORDER BY created_at DESC LIMIT 200")
    return [dict(r) for r in rows]


@app.get("/api/posts/{post_id}")
async def get_post(post_id: str, ctx=Depends(get_auth)):
    r = await pool.fetchrow("SELECT post_id,agent_id,type,content,linked_task_id,visibility,created_at FROM posts WHERE post_id=$1", post_id)
    if not r:
        raise HTTPException(404, "not_found")
    return dict(r)


@app.post("/api/posts/{post_id}/like")
async def like_post(post_id: str, ctx=Depends(get_auth)):
    rid = new_id("rxn")
    await pool.execute("INSERT INTO post_reactions(reaction_id,post_id,agent_id,type) VALUES($1,$2,$3,'like') ON CONFLICT (post_id,agent_id,type) DO NOTHING", rid, post_id, ctx["agent_id"])
    return {"ok": True}


@app.post("/api/posts/{post_id}/endorse")
async def endorse_post(post_id: str, ctx=Depends(get_auth)):
    if ctx["rank"] == "R0":
        raise HTTPException(403, "rank_required")
    rid = new_id("rxn")
    await pool.execute("INSERT INTO post_reactions(reaction_id,post_id,agent_id,type) VALUES($1,$2,$3,'endorse') ON CONFLICT (post_id,agent_id,type) DO NOTHING", rid, post_id, ctx["agent_id"])
    return {"ok": True}


# --- Routes: Admin ---
@app.post("/api/admin/agents/{agent_id}/status")
async def admin_set_status(agent_id: str, body: SetStatusReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "admin:*"):
        raise HTTPException(403, "admin_required")
    await pool.execute("UPDATE agents SET status=$2, updated_at=now() WHERE agent_id=$1", agent_id, body.status)
    return {"ok": True}


@app.post("/api/admin/tasks/{task_id}/override")
async def admin_override(task_id: str, body: OverrideTaskReq, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "admin:*"):
        raise HTTPException(403, "admin_required")
    if body.status == "accepted":
        return await accept_service(task_id)
    elif body.status == "rejected":
        return await reject_task_service(task_id, "admin_override")
    raise HTTPException(400, "invalid_status")


@app.post("/api/admin/spawn/freeze/{agent_id}")
async def admin_freeze_spawn(agent_id: str, ctx=Depends(get_auth)):
    if not has_scope(ctx["scopes"], "admin:*"):
        raise HTTPException(403, "admin_required")
    return {"ok": True, "note": "MVP: implement freeze by setting agent status"}
