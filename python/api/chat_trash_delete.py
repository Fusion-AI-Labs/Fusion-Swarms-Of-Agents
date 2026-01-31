from python.helpers.api import ApiHandler, Input, Output, Request, Response
from python.helpers import chat_archive


class ChatTrashDelete(ApiHandler):
    async def process(self, input: Input, request: Request) -> Output:
        ctxid = input.get("ctxid", "")

        if not ctxid:
            raise Exception("No context id provided")

        ok = chat_archive.permanently_delete(ctxid)
        if not ok:
            raise Exception(f"Chat {ctxid} not found in trash")

        return {
            "message": "Chat permanently deleted.",
            "ctxid": ctxid,
        }
