from python.helpers.memory import Memory
from python.helpers.tool import Tool, Response

DEFAULT_THRESHOLD = 0.7
DEFAULT_LIMIT = 10


class MemoryLoad(Tool):

    async def execute(self, query="", threshold=DEFAULT_THRESHOLD, limit=DEFAULT_LIMIT, filter="", **kwargs):
        # Try Rust unlimited memory first (instant FTS5 search, <100ms)
        rust_results = await self._search_rust(query, limit)
        if rust_results:
            return Response(message=rust_results, break_loop=False)

        # Fallback to FAISS semantic search
        db = await Memory.get(self.agent)
        docs = await db.search_similarity_threshold(query=query, limit=limit, threshold=threshold, filter=filter)

        if len(docs) == 0:
            result = self.agent.read_prompt("fw.memories_not_found.md", query=query)
        else:
            text = "\n\n".join(Memory.format_docs_plain(docs))
            result = str(text)

        return Response(message=result, break_loop=False)

    async def _search_rust(self, query: str, limit: int) -> str | None:
        """Search Rust unlimited memory via FTS5 (instant, non-blocking)."""
        try:
            from python.extensions.message_loop_prompts_after._50_recall_memories import (
                _check_rust_available, _search_rust_memory, _rust_results_to_text,
            )
            if not await _check_rust_available():
                return None

            if not query or len(query) <= 3:
                return None

            results = await _search_rust_memory(query=query, limit=limit)
            if results:
                memories_txt, solutions_txt = _rust_results_to_text(results)
                combined = ""
                if memories_txt:
                    combined += memories_txt
                if solutions_txt:
                    if combined:
                        combined += "\n\n---\n\n"
                    combined += solutions_txt
                if combined:
                    return combined
        except Exception:
            pass
        return None
