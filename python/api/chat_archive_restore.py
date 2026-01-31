from python.helpers.api import ApiHandler, Input, Output, Request, Response
from python.helpers import chat_archive


class ChatArchiveRestore(ApiHandler):
    async def process(self, input: Input, request: Request) -> Output:
        ctxid = input.get("ctxid", "")
        from_trash = input.get("from_trash", False)

        if not ctxid:
            raise Exception("No context id provided")

        ok = chat_archive.restore_chat(ctxid, from_trash=from_trash)
        if not ok:
            raise Exception(f"Chat {ctxid} not found in {'trash' if from_trash else 'archive'}")

        return {
            "message": "Chat restored successfully.",
            "ctxid": ctxid,
        }
