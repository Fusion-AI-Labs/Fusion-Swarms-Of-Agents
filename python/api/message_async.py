from agent import AgentContext
from python.helpers.defer import DeferredTask
from python.api.message import Message


class MessageAsync(Message):
    @classmethod
    def requires_auth(cls) -> bool:
        return False

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    async def respond(self, task: DeferredTask, context: AgentContext):
        return {
            "message": "Message received.",
            "context": context.id,
        }
