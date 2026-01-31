"""
test_dashboard.py - Dashboard Verification Tests
Part of HANDOFF v2: Implementation Plan

Run with: pytest tests/test_dashboard.py -v
Or standalone: python tests/test_dashboard.py
"""

import sys
import os
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import requests

BASE_URL = os.environ.get("FUSION_BASE_URL", "http://localhost:5000")


class FusionTestClient:
    """HTTP client that handles CSRF tokens for Fusion Swarms API."""

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.csrf_token = None
        self.origin = base_url

    def get_csrf_token(self) -> str:
        """Get CSRF token from API."""
        resp = self.session.get(
            f"{self.base_url}/csrf_token",
            headers={"Origin": self.origin},
            timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("ok"):
                self.csrf_token = data.get("token")
        return self.csrf_token or ""

    def get_headers(self) -> dict:
        """Get headers with CSRF token."""
        headers = {
            "Content-Type": "application/json",
            "Origin": self.origin,
        }
        if self.csrf_token:
            headers["X-CSRF-Token"] = self.csrf_token
        return headers

    def post(self, path: str, json: dict = None, **kwargs):
        """POST with CSRF token."""
        if not self.csrf_token:
            self.get_csrf_token()
        return self.session.post(
            f"{self.base_url}{path}",
            json=json or {},
            headers=self.get_headers(),
            **kwargs
        )

    def get(self, path: str, **kwargs):
        """GET request."""
        return self.session.get(f"{self.base_url}{path}", **kwargs)


# Global test client
_client = None

def get_client() -> FusionTestClient:
    global _client
    if _client is None:
        _client = FusionTestClient(BASE_URL)
    return _client


class TestDashboard:
    """Dashboard verification tests - run after every significant change."""

    def test_homepage_loads(self):
        """Test that the homepage returns HTTP 200 and contains expected content."""
        resp = requests.get(BASE_URL, timeout=10)
        assert resp.status_code == 200, f"Homepage failed with {resp.status_code}"
        # Check for expected content markers
        content = resp.text.lower()
        assert any(marker in content for marker in [
            "fusion", "chat", "alpine", "x-data"
        ]), "Homepage missing expected content markers"

    def test_javascript_loads(self):
        """Test that index.js loads correctly."""
        resp = requests.get(f"{BASE_URL}/index.js", timeout=10)
        assert resp.status_code == 200, f"JavaScript failed with {resp.status_code}"
        assert len(resp.text) > 100, "JavaScript file appears empty"

    def test_css_loads(self):
        """Test that index.css loads correctly."""
        resp = requests.get(f"{BASE_URL}/index.css", timeout=10)
        assert resp.status_code == 200, f"CSS failed with {resp.status_code}"
        assert len(resp.text) > 100, "CSS file appears empty"

    def test_chat_create(self):
        """Test that chat creation API works."""
        client = get_client()
        resp = client.post("/chat_create", json={}, timeout=10)
        # May require auth - check for success or CSRF error
        if resp.status_code == 200:
            data = resp.json()
            assert data.get("ok"), "Chat create returned not ok"
            assert "ctxid" in data, "No ctxid returned"
            return data["ctxid"]
        elif resp.status_code == 403:
            pytest.skip("Chat create requires authentication")
        else:
            pytest.fail(f"Chat create failed with {resp.status_code}: {resp.text}")

    def test_health_endpoint(self):
        """Test health check endpoint."""
        resp = requests.get(f"{BASE_URL}/health", timeout=10)
        # Health endpoint should return 200
        assert resp.status_code == 200, f"Health failed with {resp.status_code}"
        data = resp.json()
        # Should contain git info
        assert "gitinfo" in data, "Health response missing gitinfo"

    def test_message_endpoint_exists(self):
        """Test that message endpoint exists."""
        client = get_client()
        resp = client.post("/message", json={
            "ctxid": "test",
            "text": "test"
        }, timeout=10)
        # We just want to confirm the endpoint exists (not 404)
        assert resp.status_code != 404, "Message endpoint not found"


class TestStaticAssets:
    """Tests for static file serving."""

    def test_favicon(self):
        """Test favicon is served (optional)."""
        resp = requests.get(f"{BASE_URL}/favicon.ico", timeout=10)
        # Favicon may or may not exist
        assert resp.status_code in [200, 404], f"Unexpected status {resp.status_code}"

    def test_fonts(self):
        """Test that font directory is accessible (optional)."""
        resp = requests.get(f"{BASE_URL}/fonts/", timeout=10)
        # Fonts directory may or may not exist
        assert resp.status_code in [200, 403, 404], f"Unexpected status {resp.status_code}"


class TestAutomationAPI:
    """Tests for automation API endpoints (from HANDOFF v1)."""

    def test_automation_execute(self):
        """Test automation execute endpoint exists."""
        resp = requests.post(f"{BASE_URL}/automation/v1/execute", json={
            "meta": {
                "version": "1.0",
                "request_id": "test-dashboard-123",
                "sent_at": "2026-01-30T00:00:00Z",
                "actor": {"type": "service", "id": "test"}
            },
            "job": {
                "type": "automation.execute",
                "workflow": "test",
                "mode": "async"
            },
            "data": {}
        }, headers={
            "X-Fusion-Webhook-Token": os.environ.get("FUSION_WEBHOOK_TOKEN", "test")
        }, timeout=10)
        # May fail if n8n not configured - 502 is OK (n8n not running)
        assert resp.status_code in [200, 400, 500, 502, 503], f"Unexpected status {resp.status_code}"

    def test_tools_batch_endpoint(self):
        """Test tools_batch endpoint is accessible."""
        resp = requests.post(f"{BASE_URL}/tools_batch", json={
            "ops": []
        }, headers={
            "X-Fusion-Automation-Token": os.environ.get("FUSION_AUTOMATION_TOKEN", "test")
        }, timeout=10)
        # Should get 200 or 400 (validation error) or 403 (auth error)
        assert resp.status_code in [200, 400, 403, 500], f"Unexpected status {resp.status_code}"


def run_all_tests():
    """Run all dashboard verification tests standalone."""
    print("=== FUSION SWARMS DASHBOARD VERIFICATION ===")
    print(f"Base URL: {BASE_URL}")
    print()

    tests = [
        ("Homepage loads", TestDashboard().test_homepage_loads),
        ("JavaScript loads", TestDashboard().test_javascript_loads),
        ("CSS loads", TestDashboard().test_css_loads),
        ("Health endpoint", TestDashboard().test_health_endpoint),
        ("Chat create works", TestDashboard().test_chat_create),
        ("Message endpoint exists", TestDashboard().test_message_endpoint_exists),
        ("Automation execute", TestAutomationAPI().test_automation_execute),
        ("Tools batch endpoint", TestAutomationAPI().test_tools_batch_endpoint),
    ]

    passed = 0
    failed = 0
    skipped = 0

    for name, test_func in tests:
        try:
            result = test_func()
            print(f"PASS: {name}")
            if result:
                print(f"      -> {result}")
            passed += 1
        except pytest.skip.Exception as e:
            print(f"SKIP: {name}")
            print(f"      -> {e}")
            skipped += 1
        except AssertionError as e:
            print(f"FAIL: {name}")
            print(f"      -> {e}")
            failed += 1
        except Exception as e:
            print(f"ERROR: {name}")
            print(f"      -> {type(e).__name__}: {e}")
            failed += 1

    print()
    print("=== SUMMARY ===")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Skipped: {skipped}")
    print()

    if failed > 0:
        print("STATUS: FAILED")
        return 1
    else:
        print("STATUS: PASSED")
        return 0


if __name__ == "__main__":
    exit(run_all_tests())
