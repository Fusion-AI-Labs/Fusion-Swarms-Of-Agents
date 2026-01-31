from python.helpers.api import ApiHandler, Input, Output, Request, Response
from python.helpers import chat_archive


class ChatArchiveList(ApiHandler):
    async def process(self, input: Input, request: Request) -> Output:
        tab = input.get("tab", "archive")
        search = input.get("search", "")

        if tab == "trash":
            items = chat_archive.list_trashed_chats(search)
        else:
            items = chat_archive.list_archived_chats(search)

        stats = chat_archive.get_stats()

        return {
            "tab": tab,
            "items": items,
            "stats": stats,
        }
