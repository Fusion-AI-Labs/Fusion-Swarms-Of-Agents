"""V1 API helpers for chat continuation and message handling."""
from python.helpers.api import ApiHandler
from agent import AgentContext
import asyncio


def _ensure_chat(chat_id):
    """Ensure a chat context exists, creating one if needed.
    
    Returns: (chat_id, context, agent)
    """
    if chat_id:
        ctx = AgentContext.get(chat_id)
        if not ctx:
            ctx = AgentContext.create(chat_id)
    else:
        ctx = AgentContext.create()
        chat_id = ctx.id
    
    agent = ctx.root_agent
    return chat_id, ctx, agent


async def _get_agent_response_sync(ctx, agent, timeout=300):
    """Wait for agent to complete processing and return response.
    
    This polls the agent state until a response is available or timeout.
    """
    import time
    start_time = time.time()
    
    # Poll for response with short intervals
    while time.time() - start_time < timeout:
        # Check if there are new messages from assistant
        messages = ctx.get_messages()
        if messages:
            last_msg = messages[-1]
            if last_msg.get('role') == 'assistant':
                return last_msg
        
        # Wait before next poll
        await asyncio.sleep(0.1)
    
    # Timeout reached
    return {'timeout': True, 'error': 'Response timeout'}


def _extract_response_data(response_data, chat_id):
    """Extract and format response data for API output.
    
    Returns standardized response dict.
    """
    if isinstance(response_data, dict):
        if 'timeout' in response_data:
            return {
                'chat': chat_id,
                'error': response_data.get('error', 'Timeout waiting for response'),
                'timeout': True
            }
        
        # Extract text content
        content = response_data.get('content', '')
        if not content and 'response' in response_data:
            content = response_data['response']
        
        return {
            'chat': chat_id,
            'response': content,
            'role': response_data.get('role', 'assistant')
        }
    
    # Fallback for string responses
    return {
        'chat': chat_id,
        'response': str(response_data) if response_data else ''
    }


class continue_v1(ApiHandler):
    """Continue processing a chat - v1 API."""
    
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
        return False

    async def handle_request(self, request):
        data = request.get_json()
        chat_id = data.get("chat", "")
        timeout = data.get("timeout", 300)
        
        # Ensure chat context
        chat_id, ctx, agent = _ensure_chat(chat_id)
        
        # Continue processing (send empty message to trigger continuation)
        await agent.send_message("")
        
        # Wait for response
        response_data = await _get_agent_response_sync(ctx, agent, timeout)
        
        return _extract_response_data(response_data, chat_id)
