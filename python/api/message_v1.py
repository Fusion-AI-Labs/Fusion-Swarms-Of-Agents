"""V1 API for synchronous message handling with agent response."""
from python.helpers.api import ApiHandler
from agent import AgentContext
from python.api.continue_v1 import _ensure_chat, _get_agent_response_sync, _extract_response_data


class message_v1(ApiHandler):
    """Send a message and wait for agent response synchronously."""
    
    @classmethod
    def get_methods(cls):
        return ["POST"]

    @classmethod
    def requires_auth(cls):
        return True

    @classmethod
    def requires_loopback(cls):
        return False

    @classmethod
    def requires_api_key(cls):
        return False

    @classmethod
    def requires_csrf(cls):
        return False  # v1 API uses bearer tokens

    async def handle_request(self, request):
        data = request.get_json()
        msg = data.get("message", "")
        chat_id = data.get("chat", "")
        subordinate = data.get("subordinate", False)
        timeout = data.get("timeout", 300)  # default 5 min timeout for sync response

        # Ensure chat context
        chat_id, ctx, agent = _ensure_chat(chat_id)

        # Send message
        if subordinate:
            await agent.send_subordinate_message(msg)
        else:
            await agent.send_message(msg)

        # Wait for and return the agent response (synchronous)
        response_data = await _get_agent_response_sync(ctx, agent, timeout)

        return _extract_response_data(response_data, chat_id)
