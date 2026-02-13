import unittest
import os
import json
import logging
import sys
from unittest.mock import MagicMock, patch

# Ensure the module can be imported
sys.path.append(os.getcwd())
from python.security.network_guard import EgressGuard, SecurityViolation, patch_all

class TestEgressGuard(unittest.TestCase):
    
    def setUp(self):
        # Reset the singleton for each test
        EgressGuard._instance = None
        self.test_policy_file = "python/security/egress_policy_test.json"
        
        # Create a temporary test policy
        self.policy_data = {
            "mode": "strict",
            "allowed_domains": ["localhost", "127.0.0.1", "allowed.com"],
            "blocked_domains": ["blocked.com", "evil.ai"],
            "log_egress": False
        }
        with open(self.test_policy_file, 'w') as f:
            json.dump(self.policy_data, f)
            
        # Patch the POLICY_FILE constant in the module to point to our test file
        self.patcher = patch('python.security.network_guard.POLICY_FILE', self.test_policy_file)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        if os.path.exists(self.test_policy_file):
            os.remove(self.test_policy_file)
        EgressGuard._instance = None

    def test_singleton(self):
        guard1 = EgressGuard.get_instance()
        guard2 = EgressGuard.get_instance()
        self.assertIs(guard1, guard2)

    def test_allowed_domain(self):
        guard = EgressGuard.get_instance()
        # Should not raise exception
        guard.check_url("http://localhost:8080")
        guard.check_url("https://allowed.com/api/v1")
        guard.check_url("https://sub.allowed.com/resource")

    def test_blocked_domain_explicit(self):
        guard = EgressGuard.get_instance()
        with self.assertRaises(SecurityViolation) as cm:
            guard.check_url("https://blocked.com")
        self.assertIn("explicitly denied", str(cm.exception))
        
        with self.assertRaises(SecurityViolation):
            guard.check_url("http://evil.ai/malware")

    def test_blocked_domain_implicit(self):
        guard = EgressGuard.get_instance()
        with self.assertRaises(SecurityViolation) as cm:
            guard.check_url("https://unknown-site.org")
        self.assertIn("not in the allowlist", str(cm.exception))

    def test_monitor_mode(self):
        # Update policy to monitor mode
        self.policy_data["mode"] = "monitor"
        with open(self.test_policy_file, 'w') as f:
            json.dump(self.policy_data, f)
        
        guard = EgressGuard.get_instance()
        guard.reload_policy()
        
        # Should NOT raise exception for unknown sites
        try:
            guard.check_url("https://unknown-site.org")
        except SecurityViolation:
            self.fail("SecurityViolation raised in monitor mode")
            
        # BUT should still block explicitly blocked sites? 
        # The code implementation says: check Blocklist first -> raise SecurityViolation.
        # Let's verify that behavior. Explicit blocks should usually block even in monitor mode 
        # unless logic is strictly "log everything". 
        # Looking at implementation: 
        # if blocked in hostname: raise SecurityViolation ... 
        # if not allowed: log... if mode == strict: raise... else: warning.
        # So Explicit Block IS respected in Monitor Mode.
        with self.assertRaises(SecurityViolation):
            guard.check_url("https://blocked.com")

    def test_reload_policy(self):
        guard = EgressGuard.get_instance()
        guard.check_url("https://allowed.com")
        
        # Remove allowed.com from policy
        self.policy_data["allowed_domains"] = ["localhost"]
        with open(self.test_policy_file, 'w') as f:
            json.dump(self.policy_data, f)
            
        guard.reload_policy()
        
        with self.assertRaises(SecurityViolation):
            guard.check_url("https://allowed.com")

class TestIntegrationPatches(unittest.TestCase):
    
    def setUp(self):
        EgressGuard._instance = None
        self.test_policy_file = "python/security/egress_policy_test.json"
        self.policy_data = {
            "mode": "strict",
            "allowed_domains": ["localhost"],
            "blocked_domains": ["blocked.com"],
            "log_egress": False
        }
        with open(self.test_policy_file, 'w') as f:
            json.dump(self.policy_data, f)
        
        self.patcher = patch('python.security.network_guard.POLICY_FILE', self.test_policy_file)
        self.patcher.start()
        
        # We need to unpatch/restore original libraries if they were patched by previous runs
        # But for this test, we assume we can just patch over.
        # In a real environment, we'd want to be careful not to break other tests.
        patch_all()

    def tearDown(self):
        self.patcher.stop()
        if os.path.exists(self.test_policy_file):
            os.remove(self.test_policy_file)

    def test_requests_integration(self):
        import requests
        # We don't want to actually make network calls, so we mock the inner request
        # But we need to ensure the guard IS called before the mock.
        
        # We can test this by trying a BLOCKED url.
        # It should fail BEFORE trying to connect.
        try:
            requests.get("https://blocked.com", timeout=0.1)
            self.fail("Should have been blocked")
        except Exception as e:
            self.assertIn("Egress Blocked", str(e))

    def test_httpx_integration(self):
        import httpx
        import asyncio
        
        async def run_test():
            async with httpx.AsyncClient() as client:
                try:
                    await client.get("https://blocked.com")
                    self.fail("Should have been blocked")
                except Exception as e:
                    self.assertIn("Egress Blocked", str(e))
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run_test())
        loop.close()

if __name__ == '__main__':
    unittest.main()
