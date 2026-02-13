import logging
import json
import os
import socket
from urllib.parse import urlparse
import sys
import subprocess

# Setup logging
logger = logging.getLogger("Security.Egress")
logger.setLevel(logging.INFO)

POLICY_FILE = os.path.join(os.path.dirname(__file__), "egress_policy.json")
LOG_FILE = "logs/egress_audit.log"

# Ensure logs dir exists
os.makedirs("logs", exist_ok=True)

# File handler for audit log
file_handler = logging.FileHandler(LOG_FILE)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

class SecurityViolation(Exception):
    pass

class EgressGuard:
    _instance = None

    def __init__(self):
        self.policy = self._load_policy()
        self.enabled = True

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load_policy(self):
        try:
            if os.path.exists(POLICY_FILE):
                with open(POLICY_FILE, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load egress policy: {e}")
        
        # Default fallback policy
        return {
            "mode": "strict",
            "allowed_domains": ["localhost", "127.0.0.1"],
            "blocked_domains": [],
            "log_egress": True
        }

    def reload_policy(self):
        self.policy = self._load_policy()
        logger.info("Egress policy reloaded")

    def check_url(self, url, method="UNKNOWN"):
        if not self.enabled:
            return

        try:
            parsed = urlparse(url)
            hostname = parsed.hostname
            
            if not hostname:
                # Relative URL or unable to parse
                return

            # Check Blocklist first
            if any(blocked in hostname for blocked in self.policy.get("blocked_domains", [])):
                self._log_violation(url, method, "Explicitly Blocked Domain")
                raise SecurityViolation(f"Egress Blocked: Access to {hostname} is explicitly denied.")

            # Check Allowlist
            allowed = False
            for allowed_domain in self.policy.get("allowed_domains", []):
                if hostname == allowed_domain or hostname.endswith("." + allowed_domain):
                    allowed = True
                    break
            
            if allowed:
                if self.policy.get("log_egress"):
                    logger.info(f"ALLOWED (Whitelist): {method} {url}")
                return

            # If not in allowlist, check mode
            mode = self.policy.get("mode", "strict")
            
            if mode == "strict":
                self._log_violation(url, method, "Not in Allowlist (Strict Mode)")
                raise SecurityViolation(f"Egress Blocked: Access to {hostname} is not in the allowlist.")
            
            elif mode == "permissive":
                # In permissive mode, if it wasn't blocked above, it is allowed
                if self.policy.get("log_egress"):
                    logger.info(f"ALLOWED (Permissive): {method} {url}")
                return

            else:
                # Fallback / Monitor mode
                logger.warning(f"Egress Warning: Access to {hostname} allowed but monitored (Monitor Mode).")

        except SecurityViolation:
            raise
        except Exception as e:
            logger.error(f"Error checking URL {url}: {e}")
            # Fail closed in strict mode
            if self.policy.get("mode") == "strict":
                raise SecurityViolation(f"Egress Blocked: Error validating URL {url}")

    def _log_violation(self, url, method, reason):
        msg = f"BLOCKED: {method} {url} - Reason: {reason}"
        logger.critical(msg)
        print(f"\n[SECURITY ALERT] {msg}", file=sys.stderr)
        
        # --- TRIGGER OFFENSIVE/DEFENSIVE ALERT ---
        try:
            # 1. Launch Visual Scare (Subprocess to avoid blocking)
            # Message to display
            alert_msg = "UNAUTHORIZED NETWORK ACCESS DETECTED\n" + msg
            
            subprocess.Popen(
                [sys.executable, "python/security/visual_alert.py", alert_msg],
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
            
            # 2. Send Notification (Async requires loop, best effort hook)
            # Future expansion
            
        except Exception as e:
            logger.error(f"Failed to trigger visual alert: {e}")


# --- Monkey Patching Hooks ---

original_requests_request = None
original_httpx_request = None
original_aiohttp_request = None

def patch_all():
    """Activate the firewall by monkey-patching common libraries."""
    global original_requests_request, original_httpx_request, original_aiohttp_request
    
    guard = EgressGuard.get_instance()
    logger.info("Activating Network Egress Guard...")

    # 1. Patch requests
    try:
        import requests
        if not original_requests_request:
            original_requests_request = requests.Session.request
            
            def guarded_requests_request(self, method, url, *args, **kwargs):
                guard.check_url(url, method=method)
                return original_requests_request(self, method, url, *args, **kwargs)
            
            requests.Session.request = guarded_requests_request
            requests.request = guarded_requests_request 
            logger.info("Patched: requests")
    except ImportError:
        pass

    # 2. Patch httpx
    try:
        import httpx
        if not original_httpx_request:
            original_httpx_request = httpx.Client.request
            original_httpx_async_request = httpx.AsyncClient.request

            def guarded_httpx_request(self, method, url, *args, **kwargs):
                url_str = str(url)
                guard.check_url(url_str, method=method)
                return original_httpx_request(self, method, url, *args, **kwargs)

            async def guarded_httpx_async_request(self, method, url, *args, **kwargs):
                url_str = str(url)
                guard.check_url(url_str, method=method)
                return await original_httpx_async_request(self, method, url, *args, **kwargs)

            httpx.Client.request = guarded_httpx_request
            httpx.AsyncClient.request = guarded_httpx_async_request
            logger.info("Patched: httpx")
    except ImportError:
        pass

    # 3. Patch aiohttp
    try:
        import aiohttp
        if not original_aiohttp_request:
            original_aiohttp_request = aiohttp.ClientSession._request

            async def guarded_aiohttp_request(self, method, url, *args, **kwargs):
                url_str = str(url)
                guard.check_url(url_str, method=method)
                return await original_aiohttp_request(self, method, url, *args, **kwargs)

            aiohttp.ClientSession._request = guarded_aiohttp_request
            logger.info("Patched: aiohttp")
    except ImportError:
        pass

    # 4. Patch urllib (used by some standard library calls)
    try:
        import urllib.request
        # This is harder to patch cleanly due to openers, but we can try patching urlopen
        original_urlopen = urllib.request.urlopen

        def guarded_urlopen(url, *args, **kwargs):
            # url can be string or Request object
            url_str = url.full_url if hasattr(url, 'full_url') else str(url)
            guard.check_url(url_str, method="GET") # Assume GET for simple urlopen
            return original_urlopen(url, *args, **kwargs)

        urllib.request.urlopen = guarded_urlopen
        logger.info("Patched: urllib")
    except ImportError:
        pass

if __name__ == "__main__":
    patch_all()
    import requests
    try:
        requests.get("https://google.com")
    except Exception as e:
        print(f"Caught expected: {e}")