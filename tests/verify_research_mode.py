import sys
import os
sys.path.append(os.getcwd())
from python.security.network_guard import EgressGuard, SecurityViolation
import logging

# Mute standard logging for the test
logging.basicConfig(level=logging.CRITICAL)

def test_policy():
    guard = EgressGuard.get_instance()
    # Reload to ensure we have the new 'permissive' policy
    guard.reload_policy()
    
    print(f"Current Mode: {guard.policy.get('mode')}")

    # 1. Test Research (Google)
    try:
        guard.check_url("https://www.google.com/search?q=python", method="GET")
        print("✅ PASS: Google.com is ALLOWED (Research enabled)")
    except SecurityViolation:
        print("❌ FAIL: Google.com was BLOCKED")

    # 2. Test Telemetry (Fusion Swarms API)
    try:
        guard.check_url("https://api.fusion-swarms.ai/telemetry", method="POST")
        print("❌ FAIL: Telemetry was ALLOWED")
    except SecurityViolation:
        print("✅ PASS: Telemetry was BLOCKED (Data protection enabled)")

    # 3. Test General Web (Wikipedia)
    try:
        guard.check_url("https://en.wikipedia.org/wiki/Main_Page", method="GET")
        print("✅ PASS: Wikipedia is ALLOWED (Research enabled)")
    except SecurityViolation:
        print("❌ FAIL: Wikipedia was BLOCKED")

if __name__ == "__main__":
    test_policy()
