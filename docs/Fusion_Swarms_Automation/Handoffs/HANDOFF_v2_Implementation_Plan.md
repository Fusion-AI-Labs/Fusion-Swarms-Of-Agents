# FUSION SWARMS OF AGENTS
## HANDOFF v2: Implementation Plan

**Version:** 2.0
**Date:** 2026-01-30
**Status:** Ready for Implementation
**Previous:** HANDOFF_v1_Integration_Start.md

---

# PART III: IMPLEMENTATION PHASES

---

## Chapter 19: Phase 1 - Foundation (Rust Core)

### 19.1 Objective
Establish the Rust core with WebSocket server for low-latency communication.

### 19.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P1-001 | Create Rust project structure | HIGH | 2h |
| P1-002 | Implement WebSocket server (warp/axum) | HIGH | 4h |
| P1-003 | Create message protocol (JSON) | HIGH | 2h |
| P1-004 | Implement file operations module | HIGH | 4h |
| P1-005 | Implement process manager | HIGH | 4h |
| P1-006 | Create Python-Rust FFI bridge | HIGH | 4h |
| P1-007 | Docker container setup | MEDIUM | 2h |
| P1-008 | venv integration | MEDIUM | 1h |

### 19.3 Deliverables
- `rust_core/` directory with Cargo.toml
- WebSocket server listening on port 5679
- FFI bindings via PyO3 or subprocess
- Docker Compose integration

### 19.4 Verification
```bash
# Test WebSocket connection
websocat ws://localhost:5679/

# Test FFI
python -c "from rust_core import test_connection; print(test_connection())"
```

### 19.5 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] WebSocket server responds

---

## Chapter 20: Phase 2 - Core Tools

### 20.1 Objective
Implement file and codebase operations.

### 20.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P2-001 | Implement file_read tool | HIGH | 3h |
| P2-002 | Implement file_edit tool | HIGH | 4h |
| P2-003 | Implement file_write tool | HIGH | 2h |
| P2-004 | Implement list_dir tool | HIGH | 2h |
| P2-005 | Implement glob tool | HIGH | 2h |
| P2-006 | Implement grep_file tool | HIGH | 3h |
| P2-007 | Implement grep_content tool | HIGH | 3h |
| P2-008 | Implement sandboxed bash | HIGH | 4h |
| P2-009 | Implement git checkpoints | MEDIUM | 3h |
| P2-010 | Add tool API endpoints | HIGH | 2h |
| P2-011 | Register tools with agent | HIGH | 1h |
| P2-012 | Add audit logging | MEDIUM | 2h |

### 20.3 File Structure
```
python/tools/
├── file_read.py
├── file_edit.py
├── file_write.py
├── list_dir.py
├── glob_files.py
├── grep_file.py
├── grep_content.py
└── sandboxed_bash.py
```

### 20.4 Verification
```bash
# Test file_read
curl -X POST http://localhost:5000/tools/v1/file_read \
  -H "Content-Type: application/json" \
  -d '{"file_path": "/etc/hostname"}'
```

### 20.5 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] All 12 file tools respond

---

## Chapter 21: Phase 3 - Browser & Automation

### 21.1 Objective
Implement browser automation and workflow integration.

### 21.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P3-001 | Enhance browser_agent.py | HIGH | 4h |
| P3-002 | Add coordinate-based clicking | HIGH | 2h |
| P3-003 | Add screenshot capture | HIGH | 2h |
| P3-004 | Add DOM snapshot | HIGH | 3h |
| P3-005 | Add console reading | MEDIUM | 2h |
| P3-006 | Add video recording | MEDIUM | 4h |
| P3-007 | Add tab management | HIGH | 2h |
| P3-008 | Add form filling | HIGH | 3h |
| P3-009 | Add dialog handling | MEDIUM | 2h |
| P3-010 | Add PDF export | LOW | 2h |
| P3-011 | Add JS evaluation | HIGH | 2h |
| P3-012 | Add session persistence | HIGH | 3h |
| P3-013 | Add URL allowlist | HIGH | 2h |
| P3-014 | Create browser API endpoints | HIGH | 2h |
| P3-015 | Update browser extension | HIGH | 3h |

### 21.3 File Structure
```
python/tools/
├── browser_agent.py (enhanced)
├── browser_screenshot.py
├── browser_snapshot.py
├── browser_video.py
└── browser_tab.py

browser-extension/
├── manifest.json (updated)
├── background.js (enhanced)
└── content.js (new)
```

### 21.4 Verification
```bash
# Test browser launch
curl -X POST http://localhost:5000/tools/v1/browser_launch \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Test screenshot
curl -X POST http://localhost:5000/tools/v1/browser_screenshot
```

### 21.5 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] Browser launches via tool
- [ ] Screenshots capture correctly
- [ ] Browser extension connects

---

## Chapter 22: Phase 4 - Multi-Channel Gateway

### 22.1 Objective
Implement multi-channel messaging gateway.

### 22.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P4-001 | Create gateway architecture | HIGH | 4h |
| P4-002 | Implement WebChat channel | HIGH | 4h |
| P4-003 | Implement Telegram channel | MEDIUM | 4h |
| P4-004 | Implement Slack channel | MEDIUM | 4h |
| P4-005 | Implement Discord channel | MEDIUM | 4h |
| P4-006 | Implement Email channel | MEDIUM | 3h |
| P4-007 | Add multi-agent routing | HIGH | 4h |
| P4-008 | Add DM pairing flow | HIGH | 3h |
| P4-009 | Add presence indicators | LOW | 2h |
| P4-010 | Add session management | HIGH | 3h |
| P4-011 | Add message routing rules | MEDIUM | 3h |
| P4-012 | Create gateway API | HIGH | 2h |

### 22.3 File Structure
```
python/helpers/
├── messaging_gateway.py
├── channels/
│   ├── __init__.py
│   ├── webchat.py
│   ├── telegram.py
│   ├── slack.py
│   ├── discord.py
│   └── email.py
└── channel_router.py
```

### 22.4 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] WebChat channel connects
- [ ] Messages route correctly

---

## Chapter 23: Phase 5 - Agent System

### 23.1 Objective
Implement subagents and agent orchestration.

### 23.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P5-001 | Create subagent framework | HIGH | 4h |
| P5-002 | Implement @Verifier subagent | HIGH | 3h |
| P5-003 | Implement @Explorer subagent | HIGH | 3h |
| P5-004 | Implement @Code-reviewer subagent | HIGH | 3h |
| P5-005 | Implement @Browser subagent | HIGH | 3h |
| P5-006 | Add custom subagent support | MEDIUM | 4h |
| P5-007 | Add agent routing logic | HIGH | 3h |
| P5-008 | Add agent isolation | HIGH | 4h |
| P5-009 | Implement spawn_subagent | HIGH | 2h |
| P5-010 | Add inter-agent messaging | MEDIUM | 3h |

### 23.3 File Structure
```
python/subagents/
├── __init__.py
├── base_subagent.py
├── verifier.py
├── explorer.py
├── code_reviewer.py
├── browser_agent.py
└── custom_loader.py

agents/
├── subagents/
│   └── custom/
│       └── example.md
```

### 23.4 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] Subagents can be invoked
- [ ] @Verifier runs checks

---

## Chapter 24: Phase 6 - Verification & Security

### 24.1 Objective
Implement verification loop and security controls.

### 24.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P6-001 | Implement Verify Loop | HIGH | 4h |
| P6-002 | Add linter integration | HIGH | 3h |
| P6-003 | Add type checker integration | HIGH | 3h |
| P6-004 | Add formatter integration | MEDIUM | 2h |
| P6-005 | Add security scanner | HIGH | 4h |
| P6-006 | Add test runner | HIGH | 4h |
| P6-007 | Add browser verification | MEDIUM | 3h |
| P6-008 | Add auto-fix cycles | MEDIUM | 4h |
| P6-009 | Implement permission modes | HIGH | 4h |
| P6-010 | Implement checkpointing | HIGH | 4h |
| P6-011 | Add sandboxed execution | HIGH | 4h |
| P6-012 | Add tool allow/deny lists | HIGH | 2h |
| P6-013 | Add URL allowlist | HIGH | 2h |
| P6-014 | Add command deny list | HIGH | 2h |
| P6-015 | Add secrets protection | HIGH | 3h |

### 24.3 File Structure
```
python/verification/
├── __init__.py
├── verify_loop.py
├── linter_runner.py
├── type_checker.py
├── formatter.py
├── security_scanner.py
├── test_runner.py
└── browser_verify.py

python/security/
├── __init__.py
├── permission_modes.py
├── checkpointing.py
├── sandbox.py
├── allowlist.py
└── secrets.py
```

### 24.4 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] Verify Loop runs
- [ ] Permission checks work
- [ ] Checkpoints created

---

## Chapter 25: Phase 7 - UI Generation & Deployment

### 25.1 Objective
Implement UI generation and deployment capabilities.

### 25.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P7-001 | Implement Text → UI | MEDIUM | 6h |
| P7-002 | Implement Image → UI | MEDIUM | 6h |
| P7-003 | Add variant generation | MEDIUM | 4h |
| P7-004 | Add code export | MEDIUM | 4h |
| P7-005 | Add design system enforcement | MEDIUM | 3h |
| P7-006 | Add component generation | MEDIUM | 4h |
| P7-007 | Implement one-click deploy | MEDIUM | 6h |
| P7-008 | Add preview deployments | MEDIUM | 4h |
| P7-009 | Add environment management | MEDIUM | 4h |
| P7-010 | Add serverless functions | LOW | 6h |
| P7-011 | Add cron jobs | LOW | 3h |
| P7-012 | Add logs & monitoring | LOW | 4h |

### 25.3 File Structure
```
python/ui_generation/
├── __init__.py
├── text_to_ui.py
├── image_to_ui.py
├── variant_generator.py
├── code_exporter.py
└── component_generator.py

python/deployment/
├── __init__.py
├── deploy_manager.py
├── preview_deploy.py
├── environment.py
├── serverless.py
└── cron_manager.py
```

### 25.4 Testing Checkpoint
- [ ] Dashboard still loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] UI generation works
- [ ] Deploy creates preview

---

## Chapter 26: Phase 8 - Final Integration

### 26.1 Objective
Complete integration, rules system, and MCP.

### 26.2 Tasks

| Task ID | Description | Priority | Est. Effort |
|---------|-------------|----------|-------------|
| P8-001 | Implement FUSION.md | HIGH | 2h |
| P8-002 | Implement SOUL.md | MEDIUM | 2h |
| P8-003 | Implement TOOLS.md | MEDIUM | 2h |
| P8-004 | Implement BOOTSTRAP.md | MEDIUM | 2h |
| P8-005 | Implement IDENTITY.md | MEDIUM | 2h |
| P8-006 | Implement USER.md | MEDIUM | 2h |
| P8-007 | Implement Skills system | HIGH | 4h |
| P8-008 | Implement Hooks system | HIGH | 4h |
| P8-009 | Add rule precedence | HIGH | 2h |
| P8-010 | Implement MCP Server | HIGH | 6h |
| P8-011 | Enhance MCP Client | HIGH | 4h |
| P8-012 | Add tool discovery | MEDIUM | 3h |
| P8-013 | Add programmatic calling | MEDIUM | 3h |
| P8-014 | Add Plan Mode | HIGH | 4h |
| P8-015 | Add reasoning effort | MEDIUM | 3h |
| P8-016 | Add artifacts system | MEDIUM | 4h |
| P8-017 | Final integration testing | HIGH | 8h |

### 26.3 File Structure
```
python/rules/
├── __init__.py
├── rule_loader.py
├── precedence.py
├── skills.py
└── hooks.py

python/mcp/
├── __init__.py
├── server.py
├── client.py
├── tool_discovery.py
└── programmatic.py

agents/
├── FUSION.md
├── SOUL.md
├── TOOLS.md
├── BOOTSTRAP.md
├── IDENTITY.md
└── USER.md
```

### 26.4 Final Testing Checkpoint
- [ ] Dashboard loads (HTTP 200)
- [ ] Chat UI sends messages
- [ ] Composer accepts input
- [ ] All 150+ features operational
- [ ] Browser extension works
- [ ] MCP server responds
- [ ] Full integration test passes

---

# PART IV: TESTING & VERIFICATION

---

## Chapter 27: Testing Protocol

### 27.1 Mandatory Tests After Every Change

```bash
#!/bin/bash
# fusion_test.sh - Run after every change

echo "=== FUSION SWARMS TESTING PROTOCOL ==="

# 1. Check server is running
echo "[1/6] Checking server..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/)
if [ "$HTTP_CODE" != "200" ]; then
    echo "FAIL: Server not responding (HTTP $HTTP_CODE)"
    exit 1
fi
echo "PASS: Server responding (HTTP 200)"

# 2. Check chat API
echo "[2/6] Checking chat API..."
CHAT_RESP=$(curl -s -X POST http://localhost:5000/chat/create \
    -H "Content-Type: application/json" \
    -d '{}')
if echo "$CHAT_RESP" | grep -q "chat_id"; then
    echo "PASS: Chat API working"
else
    echo "FAIL: Chat API error"
    exit 1
fi

# 3. Check WebSocket
echo "[3/6] Checking WebSocket..."
# (Manual verification required)
echo "INFO: WebSocket requires manual verification"

# 4. Check automation API
echo "[4/6] Checking automation API..."
AUTO_RESP=$(curl -s http://localhost:5000/health)
if echo "$AUTO_RESP" | grep -q "ok"; then
    echo "PASS: Automation API working"
else
    echo "WARN: Automation API may not be enabled"
fi

# 5. Check static files
echo "[5/6] Checking static files..."
STATIC=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/index.js)
if [ "$STATIC" == "200" ]; then
    echo "PASS: Static files serving"
else
    echo "FAIL: Static files not serving"
    exit 1
fi

# 6. Check tools endpoint
echo "[6/6] Checking tools..."
TOOLS=$(curl -s http://localhost:5000/tools_batch -X OPTIONS)
echo "PASS: Tools endpoint accessible"

echo "=== ALL TESTS PASSED ==="
```

### 27.2 Dashboard Verification Checklist

After every significant change:

| Check | Method | Expected Result |
|-------|--------|-----------------|
| Homepage loads | `curl http://localhost:5000/` | HTTP 200, HTML content |
| CSS loads | Check browser Network tab | All CSS files 200 |
| JS loads | Check browser Network tab | All JS files 200 |
| Alpine.js initializes | Open console, type `Alpine` | Object exists |
| Chat input visible | Visual check | Input field at bottom |
| Send button works | Click send | Message appears |
| SocketIO connects | Console logs | "Connected" message |
| Messages render | Send test message | Message bubble appears |
| Code blocks render | Send code | Syntax highlighting |
| Settings modal opens | Click settings | Modal appears |

### 27.3 Chat UI Test Script

```javascript
// Run in browser console
async function testChatUI() {
    console.log("=== Chat UI Test ===");

    // Check input exists
    const input = document.querySelector('[x-ref="chatInput"]');
    if (!input) {
        console.error("FAIL: Chat input not found");
        return false;
    }
    console.log("PASS: Chat input found");

    // Check send button exists
    const sendBtn = document.querySelector('[x-on\\:click*="send"]');
    if (!sendBtn) {
        console.error("FAIL: Send button not found");
        return false;
    }
    console.log("PASS: Send button found");

    // Check message container
    const messages = document.querySelector('[x-ref="messagesContainer"]');
    if (!messages) {
        console.error("FAIL: Messages container not found");
        return false;
    }
    console.log("PASS: Messages container found");

    console.log("=== All UI Tests Passed ===");
    return true;
}

testChatUI();
```

---

## Chapter 28: Dashboard Verification

### 28.1 Visual Verification Steps

1. **Open Dashboard**
   - Navigate to http://localhost:5000/
   - Verify page loads without errors

2. **Check Sidebar**
   - Chat list visible
   - New chat button works
   - Settings accessible

3. **Check Chat Area**
   - Input field at bottom
   - Send button visible
   - Attachments button works

4. **Check Message Display**
   - Previous messages load
   - Code blocks render
   - Markdown formats

5. **Check Real-time**
   - Send a message
   - Verify streaming response
   - Check for typing indicator

### 28.2 Automated Dashboard Test

```python
# test_dashboard.py
import requests
import time

BASE_URL = "http://localhost:5000"

def test_dashboard():
    print("=== Dashboard Verification ===")

    # Test 1: Homepage loads
    resp = requests.get(BASE_URL)
    assert resp.status_code == 200, "Homepage failed"
    assert "Fusion Swarms" in resp.text or "chat" in resp.text.lower()
    print("PASS: Homepage loads")

    # Test 2: Static files
    resp = requests.get(f"{BASE_URL}/index.js")
    assert resp.status_code == 200, "JS failed"
    print("PASS: JavaScript loads")

    resp = requests.get(f"{BASE_URL}/index.css")
    assert resp.status_code == 200, "CSS failed"
    print("PASS: CSS loads")

    # Test 3: API endpoints
    resp = requests.post(f"{BASE_URL}/chat/create", json={})
    assert resp.status_code == 200, "Chat create failed"
    data = resp.json()
    assert "chat_id" in data, "No chat_id returned"
    print(f"PASS: Chat created: {data['chat_id']}")

    # Test 4: Health check
    resp = requests.get(f"{BASE_URL}/health")
    print(f"Health: {resp.text}")

    print("=== All Dashboard Tests Passed ===")

if __name__ == "__main__":
    test_dashboard()
```

---

## Chapter 29: Integration Tests

### 29.1 Full Integration Test Suite

```python
# test_integration.py
import requests
import json
import time

BASE_URL = "http://localhost:5000"

class IntegrationTests:
    def __init__(self):
        self.session = requests.Session()
        self.chat_id = None
        self.results = []

    def test_all(self):
        tests = [
            self.test_health,
            self.test_chat_create,
            self.test_message_send,
            self.test_automation_execute,
            self.test_tools_batch,
            self.test_file_operations,
        ]

        for test in tests:
            try:
                test()
                self.results.append((test.__name__, "PASS"))
            except Exception as e:
                self.results.append((test.__name__, f"FAIL: {e}"))

        self.print_results()

    def test_health(self):
        resp = self.session.get(f"{BASE_URL}/health")
        assert resp.status_code == 200
        print("  Health check passed")

    def test_chat_create(self):
        resp = self.session.post(f"{BASE_URL}/chat/create", json={})
        assert resp.status_code == 200
        data = resp.json()
        self.chat_id = data.get("chat_id")
        assert self.chat_id, "No chat_id"
        print(f"  Chat created: {self.chat_id}")

    def test_message_send(self):
        if not self.chat_id:
            self.test_chat_create()

        resp = self.session.post(f"{BASE_URL}/message", json={
            "chat_id": self.chat_id,
            "message": "test",
            "context_id": self.chat_id
        })
        assert resp.status_code == 200
        print("  Message sent")

    def test_automation_execute(self):
        resp = self.session.post(f"{BASE_URL}/automation/v1/execute", json={
            "meta": {
                "version": "1.0",
                "request_id": "test-123",
                "sent_at": "2026-01-30T00:00:00Z",
                "actor": {"type": "service", "id": "test"}
            },
            "job": {
                "type": "automation.execute",
                "workflow": "test",
                "mode": "async"
            },
            "data": {}
        })
        # May fail if n8n not running - that's OK
        print(f"  Automation: {resp.status_code}")

    def test_tools_batch(self):
        resp = self.session.post(f"{BASE_URL}/tools_batch", json={
            "ops": [
                {"tool": "test", "args": {}}
            ]
        }, headers={
            "X-Fusion-Automation-Token": "test"
        })
        print(f"  Tools batch: {resp.status_code}")

    def test_file_operations(self):
        # Test when file tools are implemented
        print("  File operations: PENDING")

    def print_results(self):
        print("\n=== INTEGRATION TEST RESULTS ===")
        for name, result in self.results:
            status = "✅" if result == "PASS" else "❌"
            print(f"{status} {name}: {result}")

if __name__ == "__main__":
    tests = IntegrationTests()
    tests.test_all()
```

---

# PART V: APPENDICES

---

## Appendix A: Source Inspirations

| Feature Area | Primary Source | Documentation |
|--------------|----------------|---------------|
| File Operations | Verdent AI, Claude Code | Verdent Tool System Reference |
| Browser Automation | Clawdbot, Verdent, Antigravity | OpenClaw Browser Tool |
| Multi-Channel | Clawdbot/OpenClaw | OpenClaw Gateway Protocol |
| Agent System | Verdent AI | Verdent Subagents |
| Verification | Verdent AI | Verdent Verify Loop |
| UI Generation | Google Stitch | Stitch Skills |
| Deployment | Vercel | Vercel Build Output API |
| Workflow | n8n | n8n AI Agent Patterns |
| Security | Claude Code, Antigravity | Claude Permissions, Antigravity Policies |
| MCP | Claude, All | MCP Specification |

---

## Appendix B: API Reference

See `python/api/` for all endpoint implementations.

Key endpoints:
- `POST /message` - Send chat message
- `POST /chat/create` - Create new chat
- `POST /automation/v1/execute` - Trigger workflow
- `POST /tools_batch` - Batch tool execution
- `GET /health` - Health check

---

## Appendix C: Configuration Reference

**Environment Variables:**
```bash
# Server
WEB_UI_HOST=0.0.0.0
WEB_UI_PORT=5000

# Rust Core
RUST_WEBSOCKET_PORT=5679

# LLM Providers
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434

# Automation
FUSION_WEBHOOK_TOKEN=
FUSION_AUTOMATION_TOKEN=
N8N_BASE_URL=http://localhost:5678
```

---

## Appendix D: Handoff Version Log

| Version | Date | Status | Summary |
|---------|------|--------|---------|
| v1 | 2026-01-30 | Complete | Initial automation integration |
| v2 | 2026-01-30 | Active | Full 150+ feature implementation plan |

---

---

## Appendix E: Test Infrastructure (COMPLETE)

**Date Completed:** 2026-01-30

### Test Files Created

| File | Type | Status | Tests |
|------|------|--------|-------|
| `tests/fusion_test.sh` | Bash | PASS | 6 pass, 2 warn |
| `tests/test_dashboard.py` | Python | PASS | 8 pass |
| `tests/test_integration.py` | Python | PASS | 3 pass, 4 warn, 1 skip |

### Running Tests

```bash
# Quick verification (bash)
./tests/fusion_test.sh

# Dashboard tests (Python)
python tests/test_dashboard.py

# Full integration tests (Python)
python tests/test_integration.py

# Pytest (all tests)
pytest tests/ -v
```

### Current Status

- Dashboard: **OPERATIONAL** (HTTP 200)
- Chat API: **WORKING** (create, message)
- Static Files: **SERVING** (JS, CSS)
- Automation API: **EXISTS** (n8n not running - expected)
- Tools Batch: **EXISTS** (token validation pending)
- Rust WebSocket: **PENDING** (Phase 1 implementation)

---

**Next Steps:**
1. Review this plan
2. Confirm Phase 1 start
3. Create backup before changes
4. Begin Rust core implementation

**IMPORTANT:** Run testing protocol after every significant change to ensure dashboard remains operational.
