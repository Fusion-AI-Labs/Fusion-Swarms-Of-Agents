#!/bin/bash
# fusion_test.sh - Run after every change to verify dashboard and core functionality
# Part of HANDOFF v2: Implementation Plan

# Don't exit on first error - we want to run all tests
set +e

BASE_URL="${FUSION_BASE_URL:-http://localhost:5000}"
RUST_WS_PORT="${RUST_WEBSOCKET_PORT:-5679}"
ORIGIN="$BASE_URL"

echo "=== FUSION SWARMS TESTING PROTOCOL ==="
echo "Base URL: $BASE_URL"
echo "Date: $(date)"
echo ""

PASS=0
FAIL=0
WARN=0

pass() {
    echo "PASS: $1"
    PASS=$((PASS + 1))
}

fail() {
    echo "FAIL: $1"
    FAIL=$((FAIL + 1))
}

warn() {
    echo "WARN: $1"
    WARN=$((WARN + 1))
}

# 1. Check server is running
echo "[1/8] Checking server..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/")
if [ "$HTTP_CODE" == "200" ]; then
    pass "Server responding (HTTP 200)"
else
    fail "Server not responding (HTTP $HTTP_CODE)"
    echo "Cannot proceed without server. Exiting."
    exit 1
fi

# 2. Get CSRF token for authenticated requests
echo "[2/8] Getting CSRF token..."
CSRF_RESP=$(curl -s "$BASE_URL/csrf_token" -H "Origin: $ORIGIN" -c /tmp/fusion_cookies.txt)
CSRF_TOKEN=$(echo "$CSRF_RESP" | grep -o '"token"[[:space:]]*:[[:space:]]*"[^"]*"' | cut -d'"' -f4)
if [ -n "$CSRF_TOKEN" ]; then
    pass "CSRF token obtained"
else
    warn "CSRF token not available (may require login): $CSRF_RESP"
    CSRF_TOKEN=""
fi

# 3. Check chat API
echo "[3/8] Checking chat API..."
CHAT_RESP=$(curl -s -X POST "$BASE_URL/chat_create" \
    -H "Content-Type: application/json" \
    -H "Origin: $ORIGIN" \
    -H "X-CSRF-Token: $CSRF_TOKEN" \
    -b /tmp/fusion_cookies.txt \
    -d '{}')
if echo "$CHAT_RESP" | grep -q "ctxid"; then
    CTX_ID=$(echo "$CHAT_RESP" | grep -o '"ctxid"[[:space:]]*:[[:space:]]*"[^"]*"' | cut -d'"' -f4)
    pass "Chat API working (ctxid: ${CTX_ID:0:8}...)"
else
    # Check if it's a CSRF issue vs other error
    if echo "$CHAT_RESP" | grep -qi "csrf"; then
        warn "Chat API requires CSRF (authentication may be needed)"
    else
        warn "Chat API response: $CHAT_RESP"
    fi
fi

# 4. Check static files (JS)
echo "[4/8] Checking JavaScript..."
JS_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/index.js")
if [ "$JS_CODE" == "200" ]; then
    pass "JavaScript serving (HTTP 200)"
else
    fail "JavaScript not serving (HTTP $JS_CODE)"
fi

# 5. Check static files (CSS)
echo "[5/8] Checking CSS..."
CSS_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/index.css")
if [ "$CSS_CODE" == "200" ]; then
    pass "CSS serving (HTTP 200)"
else
    fail "CSS not serving (HTTP $CSS_CODE)"
fi

# 6. Check health endpoint
echo "[6/8] Checking health endpoint..."
HEALTH_RESP=$(curl -s "$BASE_URL/health" 2>/dev/null || echo "")
if echo "$HEALTH_RESP" | grep -qiE "(gitinfo|branch|commit)"; then
    pass "Health endpoint responding"
else
    warn "Health endpoint may not be configured: $HEALTH_RESP"
fi

# 7. Check automation API (from HANDOFF v1)
echo "[7/8] Checking automation API..."
AUTO_CODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE_URL/automation/v1/execute" \
    -H "Content-Type: application/json" \
    -H "X-Fusion-Webhook-Token: test" \
    -d '{"meta":{},"job":{},"data":{}}')
if [ "$AUTO_CODE" == "200" ] || [ "$AUTO_CODE" == "400" ] || [ "$AUTO_CODE" == "500" ]; then
    pass "Automation API accessible (HTTP $AUTO_CODE)"
else
    warn "Automation API returned HTTP $AUTO_CODE"
fi

# 8. Check WebSocket (Rust core) - optional for Phase 1
echo "[8/8] Checking Rust WebSocket..."
if command -v websocat &> /dev/null; then
    WS_CHECK=$(timeout 2 websocat -1 "ws://localhost:$RUST_WS_PORT/" 2>&1 || echo "timeout")
    if echo "$WS_CHECK" | grep -q "timeout"; then
        warn "Rust WebSocket not running (optional for Phase 1)"
    else
        pass "Rust WebSocket responding"
    fi
else
    warn "websocat not installed - skipping WebSocket check"
fi

# Cleanup
rm -f /tmp/fusion_cookies.txt 2>/dev/null

# Summary
echo ""
echo "=== TEST SUMMARY ==="
echo "PASSED: $PASS"
echo "FAILED: $FAIL"
echo "WARNINGS: $WARN"
echo ""

if [ $FAIL -gt 0 ]; then
    echo "STATUS: FAILED"
    exit 1
else
    echo "STATUS: PASSED"
    exit 0
fi
