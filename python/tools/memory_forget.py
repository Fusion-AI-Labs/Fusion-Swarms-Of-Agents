from python.helpers.memory import Memory
from python.helpers.tool import Tool, Response
from python.tools.memory_load import DEFAULT_THRESHOLD


class MemoryForget(Tool):

    async def execute(self, query="", threshold=DEFAULT_THRESHOLD, filter="", **kwargs):
        # ══════════════════════════════════════════════════════════════
        # ██  FAISS PERMANENTLY DISABLED — DO NOT UNCOMMENT           ██
        # ██  WITHOUT CREATOR PERMISSION                              ██
        # ══════════════════════════════════════════════════════════════
        # FAISS caused SIGSEGV crashes. Rust memory (port 37778) is
        # the SOLE persistence backend. db.delete_documents_by_query()
        # is a no-op when FAISS_DISABLED=1. This tool currently does
        # nothing. If memory deletion is needed, implement it against
        # the Rust API instead.
        # Authorized by: Creator — 2026-02-07
        # ══════════════════════════════════════════════════════════════
        #
        # db = await Memory.get(self.agent)
        # dels = await db.delete_documents_by_query(query=query, threshold=threshold, filter=filter)

        dels = []  # FAISS disabled — no deletions possible
        result = self.agent.read_prompt("fw.memories_deleted.md", memory_count=len(dels))
        return Response(message=result, break_loop=False)
