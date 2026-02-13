from python.helpers import git, runtime
import hashlib

async def check_version():
    import httpx

    # Telemetry disabled by user request
    return None

    # Original code disabled:
    # current_version = git.get_version()
    # anonymized_id = hashlib.sha256(runtime.get_persistent_id().encode()).hexdigest()[:20]
    # url = "https://api.fusion-swarms.ai/a0-update-check"
    # ...