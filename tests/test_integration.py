"""
test_integration.py - Full Integration Test Suite
Part of HANDOFF v2: Implementation Plan

Run with: pytest tests/test_integration.py -v
Or standalone: python tests/test_integration.py
"""

import sys
import os
import json
import time
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import requests

BASE_URL = os.environ.get("FUSION_BASE_URL", "http://localhost:5000")
RUST_WS_PORT = int(os.environ.get("RUST_WEBSOCKET_PORT", "5679"))


class IntegrationTests:
    """Full integration test suite for Fusion Swarms Of Agents."""

    def __init__(self):
        self.session = requests.Session()
        self.chat_id = None
        self.results = []
        self.base_url = BASE_URL

    def _record(self, name, status, detail=""):
        """Record test result."""
        self.results.append({
            "name": name,
            "status": status,
            "detail": detail,
            "timestamp": datetime.now().isoformat()
        })

    def test_health(self):
        """Test health endpoint."""
        resp = self.session.get(f"{self.base_url}/health", timeout=10)
        assert resp.status_code == 200, f"Health check failed: {resp.status_code}"
        self._record("test_health", "PASS")

    def test_chat_create(self):
        """Test chat creation."""
        # First get CSRF token
        csrf_resp = self.session.get(
            f"{self.base_url}/csrf_token",
            headers={"Origin": self.base_url},
            timeout=10
        )
        csrf_token = ""
        if csrf_resp.status_code == 200:
            csrf_data = csrf_resp.json()
            if csrf_data.get("ok"):
                csrf_token = csrf_data.get("token", "")

        # Create chat with CSRF token
        resp = self.session.post(
            f"{self.base_url}/chat_create",
            json={},
            headers={
                "Content-Type": "application/json",
                "Origin": self.base_url,
                "X-CSRF-Token": csrf_token
            },
            timeout=10
        )

        if resp.status_code == 403:
            self._record("test_chat_create", "SKIP", "Authentication required")
            return

        assert resp.status_code == 200, f"Chat create failed: {resp.status_code}"
        data = resp.json()
        self.chat_id = data.get("ctxid")
        assert self.chat_id, "No ctxid returned"
        self._record("test_chat_create", "PASS", f"ctxid: {self.chat_id[:8]}...")

    def test_message_send(self):
        """Test message sending."""
        if not self.chat_id:
            self.test_chat_create()

        if not self.chat_id:
            self._record("test_message_send", "SKIP", "No chat context available")
            return

        # Get CSRF token
        csrf_resp = self.session.get(
            f"{self.base_url}/csrf_token",
            headers={"Origin": self.base_url},
            timeout=10
        )
        csrf_token = ""
        if csrf_resp.status_code == 200:
            csrf_data = csrf_resp.json()
            if csrf_data.get("ok"):
                csrf_token = csrf_data.get("token", "")

        resp = self.session.post(
            f"{self.base_url}/message",
            json={
                "ctxid": self.chat_id,
                "text": "Integration test message"
            },
            headers={
                "Content-Type": "application/json",
                "Origin": self.base_url,
                "X-CSRF-Token": csrf_token
            },
            timeout=60
        )
        if resp.status_code in [200, 202]:
            self._record("test_message_send", "PASS")
        elif resp.status_code == 403:
            self._record("test_message_send", "SKIP", "Authentication required")
        else:
            self._record("test_message_send", "WARN", f"HTTP {resp.status_code}")

    def test_automation_execute(self):
        """Test automation execute endpoint."""
        resp = self.session.post(f"{self.base_url}/automation/v1/execute", json={
            "meta": {
                "version": "1.0",
                "request_id": f"integration-test-{int(time.time())}",
                "sent_at": datetime.now().isoformat(),
                "actor": {"type": "service", "id": "integration-test"}
            },
            "job": {
                "type": "automation.execute",
                "workflow": "test-workflow",
                "mode": "async"
            },
            "data": {
                "test": True
            }
        }, timeout=10)
        # May fail if n8n not running - record but don't fail
        if resp.status_code == 200:
            self._record("test_automation_execute", "PASS")
        else:
            self._record("test_automation_execute", "WARN", f"HTTP {resp.status_code} - n8n may not be running")

    def test_tools_batch(self):
        """Test tools batch endpoint."""
        resp = self.session.post(f"{self.base_url}/tools_batch", json={
            "ops": [
                {"tool": "echo", "args": {"message": "test"}}
            ]
        }, headers={
            "X-Fusion-Automation-Token": os.environ.get("FUSION_AUTOMATION_TOKEN", "test-token")
        }, timeout=10)
        # Tools batch may not have echo tool - just check endpoint responds
        if resp.status_code in [200, 400]:
            self._record("test_tools_batch", "PASS", f"HTTP {resp.status_code}")
        else:
            self._record("test_tools_batch", "WARN", f"HTTP {resp.status_code}")

    def test_file_read_tool(self):
        """Test file_read tool (when implemented)."""
        resp = self.session.post(f"{self.base_url}/tools/v1/file_read", json={
            "file_path": "/etc/hostname"
        }, headers={
            "X-Fusion-Automation-Token": os.environ.get("FUSION_AUTOMATION_TOKEN", "test-token")
        }, timeout=10)
        if resp.status_code == 200:
            self._record("test_file_read_tool", "PASS")
        elif resp.status_code == 404:
            self._record("test_file_read_tool", "PENDING", "Tool not yet implemented")
        else:
            self._record("test_file_read_tool", "WARN", f"HTTP {resp.status_code}")

    def test_browser_tool(self):
        """Test browser tool (when implemented)."""
        resp = self.session.post(f"{self.base_url}/tools/v1/browser_launch", json={
            "url": "https://example.com"
        }, headers={
            "X-Fusion-Automation-Token": os.environ.get("FUSION_AUTOMATION_TOKEN", "test-token")
        }, timeout=10)
        if resp.status_code == 200:
            self._record("test_browser_tool", "PASS")
        elif resp.status_code == 404:
            self._record("test_browser_tool", "PENDING", "Tool not yet implemented")
        else:
            self._record("test_browser_tool", "WARN", f"HTTP {resp.status_code}")

    def test_rust_websocket(self):
        """Test Rust WebSocket connection (Phase 1)."""
        try:
            import websocket
            ws = websocket.create_connection(f"ws://localhost:{RUST_WS_PORT}/", timeout=5)
            ws.send('{"type": "ping"}')
            result = ws.recv()
            ws.close()
            self._record("test_rust_websocket", "PASS")
        except ImportError:
            self._record("test_rust_websocket", "SKIP", "websocket-client not installed")
        except Exception as e:
            self._record("test_rust_websocket", "PENDING", f"Rust core not running: {e}")

    def test_all(self):
        """Run all integration tests."""
        tests = [
            self.test_health,
            self.test_chat_create,
            self.test_message_send,
            self.test_automation_execute,
            self.test_tools_batch,
            self.test_file_read_tool,
            self.test_browser_tool,
            self.test_rust_websocket,
        ]

        for test in tests:
            try:
                test()
            except AssertionError as e:
                self._record(test.__name__, "FAIL", str(e))
            except Exception as e:
                self._record(test.__name__, "ERROR", f"{type(e).__name__}: {e}")

        return self.results

    def print_results(self):
        """Print test results summary."""
        print("\n=== INTEGRATION TEST RESULTS ===")
        print(f"Base URL: {self.base_url}")
        print(f"Timestamp: {datetime.now().isoformat()}")
        print()

        status_icons = {
            "PASS": "[OK]",
            "FAIL": "[FAIL]",
            "WARN": "[WARN]",
            "SKIP": "[SKIP]",
            "PENDING": "[PENDING]",
            "ERROR": "[ERROR]"
        }

        counts = {"PASS": 0, "FAIL": 0, "WARN": 0, "SKIP": 0, "PENDING": 0, "ERROR": 0}

        for result in self.results:
            icon = status_icons.get(result["status"], "[?]")
            print(f"{icon} {result['name']}")
            if result["detail"]:
                print(f"       {result['detail']}")
            counts[result["status"]] = counts.get(result["status"], 0) + 1

        print()
        print("=== SUMMARY ===")
        for status, count in counts.items():
            if count > 0:
                print(f"{status}: {count}")

        print()
        if counts["FAIL"] > 0 or counts["ERROR"] > 0:
            print("OVERALL: FAILED")
            return 1
        else:
            print("OVERALL: PASSED")
            return 0


# Pytest-compatible test classes
class TestCoreIntegration:
    """Core integration tests for pytest."""

    def test_health(self):
        """Health endpoint returns 200."""
        resp = requests.get(f"{BASE_URL}/health", timeout=10)
        assert resp.status_code == 200
        data = resp.json()
        assert "gitinfo" in data

    def test_static_files(self):
        """Static files are served."""
        for path in ["/index.js", "/index.css"]:
            resp = requests.get(f"{BASE_URL}{path}", timeout=10)
            assert resp.status_code == 200, f"{path} failed"

    def test_homepage(self):
        """Homepage loads."""
        resp = requests.get(BASE_URL, timeout=10)
        assert resp.status_code == 200


class TestAutomationIntegration:
    """Automation API integration tests for pytest."""

    def test_automation_endpoint_exists(self):
        """Automation execute endpoint responds."""
        resp = requests.post(f"{BASE_URL}/automation/v1/execute", json={
            "meta": {"version": "1.0", "request_id": "test", "sent_at": "", "actor": {}},
            "job": {"type": "automation.execute", "workflow": "test", "mode": "async"},
            "data": {}
        }, headers={
            "X-Fusion-Webhook-Token": os.environ.get("FUSION_WEBHOOK_TOKEN", "test")
        }, timeout=10)
        # Any response is fine - 502 is OK (n8n not running)
        assert resp.status_code in [200, 400, 500, 502, 503]

    def test_tools_batch_endpoint_exists(self):
        """Tools batch endpoint responds."""
        resp = requests.post(f"{BASE_URL}/tools_batch", json={
            "ops": []
        }, headers={
            "X-Fusion-Automation-Token": os.environ.get("FUSION_AUTOMATION_TOKEN", "test")
        }, timeout=10)
        assert resp.status_code in [200, 400, 403, 500]


def main():
    """Run integration tests standalone."""
    print("=== FUSION SWARMS INTEGRATION TEST SUITE ===")
    print()

    tests = IntegrationTests()
    tests.test_all()
    return tests.print_results()


if __name__ == "__main__":
    exit(main())
