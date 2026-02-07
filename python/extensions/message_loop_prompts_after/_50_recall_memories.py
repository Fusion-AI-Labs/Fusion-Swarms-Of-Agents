import asyncio
import os
from python.helpers.extension import Extension
from python.helpers.memory import Memory
from agent import LoopData
from python.tools.memory_load import DEFAULT_THRESHOLD as DEFAULT_MEMORY_THRESHOLD
from python.helpers import dirty_json, errors, settings, log

# Rust unlimited memory API config
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"
_RUST_AVAILABLE = None  # cached after first check

DATA_NAME_TASK = "_recall_memories_task"
DATA_NAME_ITER = "_recall_memories_iter"


async def _check_rust_available() -> bool:
    """Check if Rust unlimited memory API is reachable (cached)."""
    global _RUST_AVAILABLE
    if _RUST_AVAILABLE is not None:
        return _RUST_AVAILABLE
    try:
        import aiohttp
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=1)
        ) as session:
            async with session.get(f"{_RUST_API_BASE}/api/memory/health") as resp:
                _RUST_AVAILABLE = resp.status == 200
    except Exception:
        _RUST_AVAILABLE = False
    return _RUST_AVAILABLE


async def _search_rust_memory(query: str, limit: int = 20) -> dict | None:
    """Search via Rust FTS5 API — async HTTP, never blocks event loop.

    Returns dict with 'observations' and 'sessions' lists, or None on failure.
    Typical response time: <100ms.
    """
    try:
        import aiohttp
        params = {"query": query, "limit": limit}
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=2)
        ) as session:
            async with session.get(
                f"{_RUST_API_BASE}/api/memory/search", params=params
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("success") and data.get("data"):
                        return data["data"]
    except Exception:
        pass
    return None


async def _save_to_rust_memory(text: str, obs_type: str = "Memory") -> bool:
    """Save observation to Rust memory — fire-and-forget."""
    try:
        import aiohttp
        payload = {"text": text, "obs_type": obs_type}
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=2)
        ) as session:
            async with session.post(
                f"{_RUST_API_BASE}/api/memory/save", json=payload
            ) as resp:
                return resp.status == 200
    except Exception:
        return False


async def _fetch_observation_content(ids: list) -> dict:
    """Fetch full observation text for given IDs via batch API (Layer 3).

    Search (Layer 1) returns only metadata (id, title, obs_type, rank).
    This function calls /api/memory/observations/batch to get the full text.
    Returns {obs_id: text_content} mapping.
    """
    if not ids:
        return {}
    try:
        import aiohttp
        payload = {"ids": ids}
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=3)
        ) as session:
            async with session.post(
                f"{_RUST_API_BASE}/api/memory/observations/batch", json=payload
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("success") and data.get("data"):
                        return {
                            obs["id"]: obs.get("text", "")
                            for obs in data["data"]
                            if obs.get("text")
                        }
    except Exception:
        pass
    return {}


_SYSTEM_KNOWLEDGE_CACHE = None  # cached after first successful fetch


async def _fetch_system_knowledge() -> list:
    """Fetch ALL obs_type=system observations (capability knowledge), with caching.

    Called on first recall iteration to ensure agent always knows its capabilities.
    Results are cached in-process so subsequent agents/iterations don't re-fetch.
    Returns list of dicts with id, title, obs_type, text fields.
    ALL system knowledge is returned — no truncation, no budget limits.
    The Rust memory system is designed for unlimited memory.
    """
    global _SYSTEM_KNOWLEDGE_CACHE
    if _SYSTEM_KNOWLEDGE_CACHE is not None:
        return _SYSTEM_KNOWLEDGE_CACHE

    try:
        import aiohttp
        params = {"obs_type": "system", "limit": 50}
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=5)
        ) as session:
            # Step 1: Get system observation IDs
            async with session.get(
                f"{_RUST_API_BASE}/api/memory/search", params=params
            ) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
                if not data.get("success") or not data.get("data"):
                    return []
                observations = data["data"].get("observations", [])
                if not observations:
                    return []
                ids = [obs["id"] for obs in observations if "id" in obs]

            # Step 2: Fetch full content for ALL system observations
            async with session.post(
                f"{_RUST_API_BASE}/api/memory/observations/batch",
                json={"ids": ids}
            ) as resp:
                if resp.status != 200:
                    return []
                batch_data = await resp.json()
                if not batch_data.get("success") or not batch_data.get("data"):
                    return []
                all_obs = [obs for obs in batch_data["data"] if obs.get("text")]

        _SYSTEM_KNOWLEDGE_CACHE = all_obs
        return all_obs
    except Exception:
        pass
    return []


def _rust_results_to_text(results: dict, content_map: dict) -> tuple:
    """Convert Rust search results to memories_txt and solutions_txt.

    Args:
        results: Search API response with observations metadata
        content_map: {obs_id: full_text} from batch fetch (Layer 3)
    """
    memories_parts = []
    solutions_parts = []
    observations = results.get("observations", [])
    for obs in observations:
        obs_id = obs.get("id")
        content = content_map.get(obs_id, "")
        if not content:
            continue
        obs_type = obs.get("obs_type", "").lower()
        if obs_type in ("bugfix", "discovery", "feature", "refactor"):
            solutions_parts.append(content)
        else:
            memories_parts.append(content)
    # Also include session summaries as memories
    for sess in results.get("sessions", []):
        summary = sess.get("summary", "")
        if summary:
            memories_parts.append(summary)
    return "\n\n".join(memories_parts), "\n\n".join(solutions_parts)


class RecallMemories(Extension):

    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):

        set = settings.get_settings()

        # turned off in settings?
        if not set["memory_recall_enabled"]:
            return

        # every X iterations (or the first one) recall memories
        if loop_data.iteration % set["memory_recall_interval"] == 0:

            # show util message right away
            log_item = self.agent.context.log.log(
                type="util",
                heading="Searching memories...",
            )

            task = asyncio.create_task(
                self.search_memories(loop_data=loop_data, log_item=log_item, **kwargs)
            )
        else:
            task = None

        # set to agent to be able to wait for it
        self.agent.set_data(DATA_NAME_TASK, task)
        self.agent.set_data(DATA_NAME_ITER, loop_data.iteration)

    async def search_memories(self, log_item: log.LogItem, loop_data: LoopData, **kwargs):

        # cleanup
        extras = loop_data.extras_persistent
        if "memories" in extras:
            del extras["memories"]
        if "solutions" in extras:
            del extras["solutions"]

        set = settings.get_settings()

        # Wrap entire search in a timeout to prevent infinite hangs
        try:
            return await asyncio.wait_for(
                self._do_search(log_item, loop_data, set, extras),
                timeout=15.0,  # 15s for full recall pipeline (system knowledge + search + batch)
            )
        except asyncio.TimeoutError:
            log_item.update(heading="Memory search timed out (15s limit)")
            return
        except Exception as e:
            err = errors.format_error(e)
            self.agent.context.log.log(
                type="error", heading="Memory recall error:", content=err
            )
            return

    async def _do_search(self, log_item: log.LogItem, loop_data: LoopData, set, extras):

        # Build the search query
        user_instruction = (
            loop_data.user_message.output_text() if loop_data.user_message else "None"
        )

        # ── Strategy 1: Rust Unlimited Memory (instant, non-blocking) ──
        rust_available = await _check_rust_available()
        if rust_available:
            query = user_instruction[:500] if user_instruction else ""

            # ── System Knowledge Injection (first iteration only) ──
            # Always inject system/capability knowledge on the first message
            # so the agent can answer "what can you do?" and similar questions.
            system_knowledge_txt = ""
            system_obs_ids = []
            if loop_data.iteration == 0:
                system_obs = await _fetch_system_knowledge()
                if system_obs:
                    system_obs_ids = [obs.get("id") for obs in system_obs if obs.get("id")]
                    system_knowledge_txt = "\n\n".join(
                        obs.get("text", "") for obs in system_obs if obs.get("text")
                    )

            if query and len(query) > 3:
                rust_results = await _search_rust_memory(
                    query=query,
                    limit=set["memory_recall_memories_max_search"],
                )
                if rust_results:
                    # Layer 3: Fetch full content for matched observations
                    # Exclude IDs already in system knowledge to avoid duplicates
                    obs_ids = [
                        obs["id"] for obs in rust_results.get("observations", [])
                        if "id" in obs and obs["id"] not in system_obs_ids
                    ]
                    content_map = await _fetch_observation_content(obs_ids)
                    memories_txt, solutions_txt = _rust_results_to_text(
                        rust_results, content_map
                    )
                    total_obs = rust_results.get("total_count", 0)
                    strategy = rust_results.get("strategy", "fts5")

                    # Prepend system knowledge to memories (avoid duplicates)
                    if system_knowledge_txt and memories_txt:
                        # System knowledge first, then query-matched memories
                        memories_txt = system_knowledge_txt + "\n\n" + memories_txt
                    elif system_knowledge_txt:
                        memories_txt = system_knowledge_txt

                    log_item.update(
                        heading=f"Found {total_obs} memories via {strategy} (instant)"
                    )
                    # Set results into extras
                    if memories_txt:
                        log_item.update(memories=memories_txt)
                        extras["memories"] = self.agent.parse_prompt(
                            "agent.system.memories.md", memories=memories_txt
                        )
                    if solutions_txt:
                        log_item.update(solutions=solutions_txt)
                        extras["solutions"] = self.agent.parse_prompt(
                            "agent.system.solutions.md", solutions=solutions_txt
                        )
                    return  # Done — instant search succeeded

            # If no query but we have system knowledge, still inject it
            if system_knowledge_txt:
                log_item.update(
                    heading=f"Injected system knowledge ({len(system_knowledge_txt)} chars)"
                )
                extras["memories"] = self.agent.parse_prompt(
                    "agent.system.memories.md", memories=system_knowledge_txt
                )
                return

        # ── Strategy 2: FAISS (fallback, run in thread to avoid blocking) ──
        log_item.update(heading="Searching memories (FAISS fallback)...")

        history = self.agent.history.output_text()[-set["memory_recall_history_len"]:]

        # Build query — skip LLM query prep for speed, use raw instruction
        if set["memory_recall_query_prep"]:
            system = self.agent.read_prompt("memory.memories_query.sys.md")
            message = self.agent.read_prompt(
                "memory.memories_query.msg.md", history=history, message=user_instruction
            )

            async def log_callback(content):
                log_item.stream(query=content)

            try:
                query = await asyncio.wait_for(
                    self.agent.call_utility_model(
                        system=system,
                        message=message,
                        callback=log_callback,
                    ),
                    timeout=4.0,  # tighter timeout (was 8s)
                )
                query = query.strip()
            except asyncio.TimeoutError:
                log_item.update(heading="Query generation timed out, using raw query")
                query = user_instruction[:500] if user_instruction else ""
            except Exception:
                query = user_instruction[:500] if user_instruction else ""
        else:
            query = user_instruction + "\n\n" + history

        if not query or len(query) <= 3:
            log_item.update(query="No relevant query, skipping search")
            return

        # Run FAISS in thread pool to avoid blocking the event loop
        db = await Memory.get(self.agent)

        try:
            memories = await asyncio.wait_for(
                asyncio.to_thread(
                    self._faiss_search_sync, db, query,
                    set["memory_recall_memories_max_search"],
                    set["memory_recall_similarity_threshold"],
                    f"area == '{Memory.Area.MAIN.value}' or area == '{Memory.Area.FRAGMENTS.value}'",
                ),
                timeout=3.0,  # 3s max for FAISS (was 5s, now in thread so timeout works)
            )
        except (asyncio.TimeoutError, Exception):
            memories = []

        try:
            solutions = await asyncio.wait_for(
                asyncio.to_thread(
                    self._faiss_search_sync, db, query,
                    set["memory_recall_solutions_max_search"],
                    set["memory_recall_similarity_threshold"],
                    f"area == '{Memory.Area.SOLUTIONS.value}'",
                ),
                timeout=3.0,
            )
        except (asyncio.TimeoutError, Exception):
            solutions = []

        if not memories and not solutions:
            log_item.update(heading="No memories or solutions found")
            return

        # Post filtering (optional, skip for speed by default)
        if set["memory_recall_post_filter"]:
            memories, solutions = await self._post_filter(
                memories, solutions, history, user_instruction, log_item
            )

        # Limit results
        memories = memories[: set["memory_recall_memories_max_result"]]
        solutions = solutions[: set["memory_recall_solutions_max_result"]]

        # Log results
        new_heading = f"{len(memories)} memories and {len(solutions)} relevant solutions found"
        prev_heading = self.agent.get_data("_recall_last_heading")
        if new_heading != prev_heading:
            log_item.update(heading=new_heading)
            self.agent.set_data("_recall_last_heading", new_heading)
        else:
            log_item.update(heading=f"{new_heading} (unchanged)")

        memories_txt = "\n\n".join([mem.page_content for mem in memories]) if memories else ""
        solutions_txt = "\n\n".join([sol.page_content for sol in solutions]) if solutions else ""

        if memories_txt:
            log_item.update(memories=memories_txt)
        if solutions_txt:
            log_item.update(solutions=solutions_txt)

        if memories_txt:
            extras["memories"] = self.agent.parse_prompt(
                "agent.system.memories.md", memories=memories_txt
            )
        if solutions_txt:
            extras["solutions"] = self.agent.parse_prompt(
                "agent.system.solutions.md", solutions=solutions_txt
            )

    def _faiss_search_sync(self, db, query, limit, threshold, filter_str):
        """Synchronous FAISS search — runs in thread pool via asyncio.to_thread().

        This prevents FAISS native C calls from blocking the event loop.
        """
        import asyncio
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(
                db.search_similarity_threshold(
                    query=query,
                    limit=limit,
                    threshold=threshold,
                    filter=filter_str,
                )
            )
        finally:
            loop.close()

    async def _post_filter(self, memories, solutions, history, user_instruction, log_item):
        """LLM-based post-filtering of search results."""
        mems_list = {i: memory.page_content for i, memory in enumerate(memories + solutions)}
        try:
            filter_resp = await asyncio.wait_for(
                self.agent.call_utility_model(
                    system=self.agent.read_prompt("memory.memories_filter.sys.md"),
                    message=self.agent.read_prompt(
                        "memory.memories_filter.msg.md",
                        memories=mems_list,
                        history=history,
                        message=user_instruction,
                    ),
                ),
                timeout=4.0,
            )
            filter_inds = dirty_json.try_parse(filter_resp)

            filtered_memories = []
            filtered_solutions = []
            mem_len = len(memories)

            if isinstance(filter_inds, list):
                for idx in filter_inds:
                    if isinstance(idx, int):
                        if idx < mem_len:
                            filtered_memories.append(memories[idx])
                        else:
                            sol_idx = idx - mem_len
                            if sol_idx < len(solutions):
                                filtered_solutions.append(solutions[sol_idx])

            return filtered_memories, filtered_solutions

        except Exception as e:
            err = errors.format_error(e)
            self.agent.context.log.log(
                type="error", heading="Failed to filter relevant memories", content=err
            )
            return memories, solutions
