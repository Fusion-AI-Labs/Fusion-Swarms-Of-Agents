import asyncio
from python.helpers.memory import Memory
from python.helpers.tool import Tool, Response


class MemorySave(Tool):

    async def execute(self, text="", area="", **kwargs):

        if not area:
            area = Memory.Area.MAIN.value

        metadata = {"area": area, **kwargs}

        db = await Memory.get(self.agent)
        id = await db.insert_text(text, metadata)

        # Also save to Rust unlimited memory (fire-and-forget, non-blocking)
        asyncio.create_task(self._save_to_rust(text, area))

        result = self.agent.read_prompt("fw.memory_saved.md", memory_id=id)
        return Response(message=result, break_loop=False)

    async def _save_to_rust(self, text: str, area: str):
        """Save observation to Rust memory alongside FAISS (dual-write)."""
        try:
            from python.extensions.message_loop_prompts_after._50_recall_memories import (
                _check_rust_available, _RUST_API_BASE,
            )
            if not await _check_rust_available():
                return

            import aiohttp

            # Map FAISS area to observation type
            obs_type_map = {
                "main": "memory",
                "fragments": "discovery",
                "solutions": "bugfix",
                "instruments": "system",
            }
            obs_type = obs_type_map.get(area, "memory")
            session_id = self.agent.get_data("_rust_session_id") or "manual_save"

            payload = {
                "session_id": session_id,
                "project": "fusion-swarms",
                "type": obs_type,
                "title": text[:120] if text else "Manual memory",
                "text": text,
            }

            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/observations", json=payload
                ) as resp:
                    _ = resp.status
        except Exception:
            pass
