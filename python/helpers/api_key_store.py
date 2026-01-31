
class ApiKeyStore:
    """
    Simple in-memory store for pending API key requests.
    This allows the backend to signal the frontend (via poll) that an API key is needed.
    """
    _pending_requests = set()

    @classmethod
    def request_key(cls, provider: str):
        """Register a request for an API key"""
        cls._pending_requests.add(provider)

    @classmethod
    def get_pending_requests(cls) -> list[str]:
        """Get list of pending providers"""
        return list(cls._pending_requests)

    @classmethod
    def clear_request(cls, provider: str):
        """Clear a request (e.g. after sending to frontend)"""
        if provider in cls._pending_requests:
            cls._pending_requests.remove(provider)
