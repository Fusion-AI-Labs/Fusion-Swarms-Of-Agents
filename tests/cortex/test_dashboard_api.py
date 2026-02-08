"""
Unit tests for Cortex Dashboard API v1

Tests all 4 REST endpoints:
- GET /v1/cortex/dashboard
- GET /v1/cortex/pyramids
- GET /v1/cortex/models
- GET /v1/cortex/costs

Phase 1: Core Cortex Hardening
Implementation Book Reference: Chapter 5
Target: >85% coverage
"""

import os
import pytest
import time
from datetime import datetime, timedelta, UTC
from flask import Flask

# Import the components we'll need to mock
from python.helpers.cortex.registry import ModelCapabilityRegistry, CapabilityProfile
from python.helpers.cortex.cost_tracker import CostTracker, CostEntry
from python.api.cortex_dashboard_v1 import register_cortex_dashboard_routes
from python.helpers import login


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def app():
    """Create Flask test app."""
    test_app = Flask(__name__)
    test_app.config['TESTING'] = True
    test_app.config['SECRET_KEY'] = 'test-secret-key-for-sessions'
    register_cortex_dashboard_routes(test_app)
    return test_app


@pytest.fixture
def client(app):
    """Create Flask test client."""
    return app.test_client()


@pytest.fixture
def auth_client(app):
    """Create Flask test client with auth headers."""
    # Set up valid API key for testing
    os.environ['CORTEX_API_KEYS'] = 'test-api-key-12345'
    client = app.test_client()
    client.environ_base['HTTP_X_API_KEY'] = 'test-api-key-12345'
    yield client
    # Cleanup
    if 'CORTEX_API_KEYS' in os.environ:
        del os.environ['CORTEX_API_KEYS']


@pytest.fixture(autouse=True)
def _disable_auth(monkeypatch):
    """Disable auth by default for non-auth tests."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: None)


@pytest.fixture
def mock_registry():
    """Create mock registry with test data."""
    registry = ModelCapabilityRegistry()

    # Add some test profiles using the internal _profiles dict
    with registry.lock:
        registry._profiles.clear()
    registry._profiles["ollama/phi3:mini:default"] = CapabilityProfile(
        model="ollama/phi3:mini",
        pyramid_id="default",
        tier="translated",
        format_compliance=0.32,
        total_attempts=100,
        successes=32,
        translated=50,
        failures=18,
        average_cost=0.0
    )

    registry._profiles["ollama/kimi-k2.5:cloud:default"] = CapabilityProfile(
        model="ollama/kimi-k2.5:cloud",
        pyramid_id="default",
        tier="assisted",
        format_compliance=0.75,
        total_attempts=200,
        successes=150,
        translated=30,
        failures=20,
        average_cost=0.0005
    )

    registry._profiles["anthropic/claude-3-haiku:default"] = CapabilityProfile(
        model="anthropic/claude-3-haiku",
        pyramid_id="default",
        tier="native",
        format_compliance=0.95,
        total_attempts=50,
        successes=48,
        translated=0,
        failures=2,
        average_cost=0.005
    )

    yield registry

    # Clean up
    with registry.lock:
        registry._profiles.clear()


@pytest.fixture
def mock_cost_tracker():
    """Create mock cost tracker with test data."""
    tracker = CostTracker.get_instance()

    # Clear any existing entries
    tracker.entries.clear()
    tracker._daily_totals.clear()
    tracker._pyramid_totals.clear()
    tracker._rank_totals.clear()
    tracker._model_totals.clear()

    # Add some test entries - use today's date to ensure they're counted
    now = datetime.now(UTC)

    test_entries = [
        CostEntry(
            timestamp=now,
            model_name="ollama/phi3:mini",
            agent_number=0,
            agent_rank=0,
            pyramid_id="test-pyramid-1",
            input_tokens=1000,
            output_tokens=500,
            cost_usd=0.0,
            call_duration_ms=1500.0,
            success=True
        ),
        CostEntry(
            timestamp=now,
            model_name="ollama/kimi-k2.5:cloud",
            agent_number=1,
            agent_rank=2,
            pyramid_id="test-pyramid-1",
            input_tokens=800,
            output_tokens=400,
            cost_usd=0.00056,
            call_duration_ms=1200.0,
            success=True
        ),
        CostEntry(
            timestamp=now,
            model_name="anthropic/claude-3-haiku",
            agent_number=2,
            agent_rank=4,
            pyramid_id="test-pyramid-2",
            input_tokens=1500,
            output_tokens=800,
            cost_usd=0.0013,
            call_duration_ms=2000.0,
            success=True
        ),
    ]

    for entry in test_entries:
        tracker.entries.append(entry)
        date_key = entry.timestamp.date().isoformat()
        tracker._daily_totals[date_key] += entry.cost_usd
        tracker._rank_totals[entry.agent_rank] += entry.cost_usd
        tracker._model_totals[entry.model_name] += entry.cost_usd
        if entry.pyramid_id:
            tracker._pyramid_totals[entry.pyramid_id] += entry.cost_usd

    # Verify test data is set up correctly
    assert len(tracker.entries) == 3, "Should have 3 test entries"

    yield tracker

    # Clean up
    tracker.entries.clear()
    tracker._daily_totals.clear()
    tracker._pyramid_totals.clear()
    tracker._rank_totals.clear()
    tracker._model_totals.clear()


# ============================================================================
# TEST: Authorization Enforcement (API-006 Requirement)
# ============================================================================

def test_dashboard_requires_auth_when_configured(app, mock_registry, mock_cost_tracker, monkeypatch):
    """Test dashboard endpoint requires authorization when auth is enabled."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    client = app.test_client()
    response = client.get("/v1/cortex/dashboard")
    assert response.status_code == 401


def test_api_key_auth_valid(app, mock_registry, mock_cost_tracker, monkeypatch):
    """Test valid API key grants access when auth is enabled."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    os.environ['CORTEX_API_KEYS'] = 'valid-key-123'
    client = app.test_client()
    
    response = client.get(
        "/v1/cortex/dashboard",
        headers={'X-API-Key': 'valid-key-123'}
    )
    
    assert response.status_code == 200
    del os.environ['CORTEX_API_KEYS']


def test_bearer_token_auth(app, mock_registry, mock_cost_tracker, monkeypatch):
    """Test Bearer token authorization when auth is enabled."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    os.environ['CORTEX_API_KEYS'] = 'bearer-test-key'
    client = app.test_client()
    
    response = client.get(
        "/v1/cortex/dashboard",
        headers={'Authorization': 'Bearer bearer-test-key'}
    )
    
    assert response.status_code == 200
    del os.environ['CORTEX_API_KEYS']

def test_session_auth_allows_access(app, mock_registry, mock_cost_tracker, monkeypatch):
    """Test session-based auth allows access."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["authentication"] = "hash"

    response = client.get("/v1/cortex/dashboard")
    assert response.status_code == 200


def test_auth_applies_to_all_endpoints(app, mock_registry, mock_cost_tracker, monkeypatch):
    """Test auth is applied to all endpoints when enabled."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    endpoints = [
        "/v1/cortex/dashboard",
        "/v1/cortex/pyramids",
        "/v1/cortex/models",
        "/v1/cortex/costs",
    ]
    client = app.test_client()
    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 401, f"Endpoint {endpoint} should require auth"


# ============================================================================
# TEST: Dashboard Overview Endpoint (API-002)
# ============================================================================

def test_dashboard_overview_success(client, mock_registry, mock_cost_tracker):
    """Test /v1/cortex/dashboard returns valid data."""
    response = client.get("/v1/cortex/dashboard")

    assert response.status_code == 200
    data = response.get_json()

    # Check required fields
    assert "overall_health" in data
    assert "total_calls" in data
    assert "total_calls_today" in data
    assert "total_cost" in data
    assert "total_cost_today" in data
    assert "average_cost_per_call" in data
    assert "success_rate" in data
    assert "timestamp" in data
    # New field from API-002 enhancement
    assert "avg_latency_ms" in data

    # Verify data types
    assert isinstance(data["overall_health"], (int, float))
    assert isinstance(data["total_calls"], int)
    assert isinstance(data["total_calls_today"], int)
    assert isinstance(data["total_cost"], (int, float))
    assert isinstance(data["total_cost_today"], (int, float))
    assert isinstance(data["average_cost_per_call"], (int, float))
    assert isinstance(data["success_rate"], (int, float))
    assert isinstance(data["timestamp"], str)
    assert isinstance(data["avg_latency_ms"], (int, float))

    # Verify ranges
    assert 0 <= data["overall_health"] <= 100
    assert 0 <= data["success_rate"] <= 1
    assert data["total_calls"] >= 0
    assert data["total_calls_today"] >= 0
    assert data["total_cost"] >= 0
    assert data["total_cost_today"] >= 0
    assert data["avg_latency_ms"] >= 0


def test_dashboard_avg_latency_calculation(client, mock_registry, mock_cost_tracker):
    """Test avg_latency is calculated correctly."""
    response = client.get("/v1/cortex/dashboard")
    data = response.get_json()
    
    # Test entries have latencies: 1500, 1200, 2000 ms
    # Average = (1500 + 1200 + 2000) / 3 = 1566.67 ms
    expected_avg = (1500.0 + 1200.0 + 2000.0) / 3
    
    assert abs(data["avg_latency_ms"] - expected_avg) < 1.0


def test_dashboard_overview_accuracy(client, mock_registry, mock_cost_tracker):
    """Test dashboard returns accurate data from components."""
    response = client.get("/v1/cortex/dashboard")
    data = response.get_json()

    assert response.status_code == 200
    assert data["overall_health"] > 0
    assert data["total_calls_today"] >= 0
    assert data["total_cost_today"] >= 0


# ============================================================================
# TEST: Pyramids Endpoint (API-003)
# ============================================================================

def test_pyramids_endpoint_success(client, mock_cost_tracker):
    """Test /v1/cortex/pyramids returns valid data."""
    response = client.get("/v1/cortex/pyramids")

    assert response.status_code == 200
    data = response.get_json()

    # Check required fields
    assert "pyramids" in data
    assert "total_pyramids" in data
    assert "page" in data
    assert "per_page" in data

    # Verify data types
    assert isinstance(data["pyramids"], list)
    assert isinstance(data["total_pyramids"], int)
    assert isinstance(data["page"], int)
    assert isinstance(data["per_page"], int)


def test_pyramids_pagination(client, mock_cost_tracker):
    """Test pyramids endpoint pagination."""
    response = client.get("/v1/cortex/pyramids?page=1&per_page=1")
    data = response.get_json()

    assert data["page"] == 1
    assert data["per_page"] == 1
    assert len(data["pyramids"]) <= 1
    assert data["total_pyramids"] == 2


def test_pyramids_structure(client, mock_cost_tracker):
    """Test pyramid objects have required fields including model_usage."""
    response = client.get("/v1/cortex/pyramids")
    data = response.get_json()

    if data["pyramids"]:
        pyramid = data["pyramids"][0]
        assert "pyramid_id" in pyramid
        assert "total_cost_today" in pyramid
        assert "agent_count" in pyramid
        assert "calls_today" in pyramid
        assert "model_usage" in pyramid
        assert "avg_latency_ms" in pyramid
        # New fields from API-003 enhancement
        assert "model_usage" in pyramid
        assert "avg_latency_ms" in pyramid
        
        # Verify model_usage is a dict
        assert isinstance(pyramid["model_usage"], dict)


def test_pyramids_model_usage(client, mock_cost_tracker):
    """Test model_usage aggregation in pyramids."""
    response = client.get("/v1/cortex/pyramids")
    data = response.get_json()
    
    # Find pyramid-1 which has 2 models
    pyramid_1 = next((p for p in data["pyramids"] if p["pyramid_id"] == "test-pyramid-1"), None)
    
    if pyramid_1:
        assert "ollama/phi3:mini" in pyramid_1["model_usage"] or \
               "ollama/kimi-k2.5:cloud" in pyramid_1["model_usage"]


# ============================================================================
# TEST: Models Endpoint (API-004)
# ============================================================================

def test_models_endpoint_success(client, mock_registry):
    """Test /v1/cortex/models returns valid data."""
    response = client.get("/v1/cortex/models")

    assert response.status_code == 200
    data = response.get_json()

    assert "models" in data
    assert isinstance(data["models"], list)
    assert len(data["models"]) == 3


def test_models_structure_with_latency(client, mock_registry, mock_cost_tracker):
    """Test model objects have required fields including latency."""
    response = client.get("/v1/cortex/models")
    data = response.get_json()

    for model in data["models"]:
        assert "model_name" in model
        assert "tier" in model
        assert "compliance_rate" in model
        assert "average_cost" in model
        assert "total_calls" in model
        assert "avg_latency_ms" in model
        # New fields from API-004 enhancement
        assert "avg_latency_ms" in model
        assert "p95_latency_ms" in model


def test_models_latency_calculation(client, mock_registry, mock_cost_tracker):
    """Test latency is calculated from cost tracker data."""
    response = client.get("/v1/cortex/models")
    data = response.get_json()
    
    # Find phi3:mini which has 1 entry with 1500ms latency
    phi3 = next((m for m in data["models"] if m["model_name"] == "ollama/phi3:mini"), None)
    
    if phi3:
        assert phi3["avg_latency_ms"] == 1500.0


def test_models_sorting_compliance(client, mock_registry):
    """Test models sorting by compliance."""
    response = client.get("/v1/cortex/models?sort_by=compliance")
    data = response.get_json()

    models = data["models"]
    assert models[0]["model_name"] == "anthropic/claude-3-haiku"
    assert models[1]["model_name"] == "ollama/kimi-k2.5:cloud"
    assert models[2]["model_name"] == "ollama/phi3:mini"


def test_models_sorting_cost(client, mock_registry):
    """Test models sorting by cost."""
    response = client.get("/v1/cortex/models?sort_by=cost")
    data = response.get_json()

    models = data["models"]
    assert models[0]["model_name"] == "ollama/phi3:mini"
    assert models[1]["model_name"] == "ollama/kimi-k2.5:cloud"
    assert models[2]["model_name"] == "anthropic/claude-3-haiku"


def test_models_sorting_latency(client, mock_registry, mock_cost_tracker):
    """Test models sorting by latency."""
    response = client.get("/v1/cortex/models?sort_by=latency")
    data = response.get_json()
    
    # Should be sorted by avg_latency_ms ascending
    models = data["models"]
    for i in range(len(models) - 1):
        assert models[i]["avg_latency_ms"] <= models[i+1]["avg_latency_ms"]


# ============================================================================
# TEST: Costs Endpoint (API-005)
# ============================================================================

def test_costs_endpoint_success(client, mock_cost_tracker):
    """Test /v1/cortex/costs returns valid data."""
    response = client.get("/v1/cortex/costs")

    assert response.status_code == 200
    data = response.get_json()

    # Check required fields
    assert "breakdown" in data
    assert "total_cost" in data
    assert "period_days" in data
    assert "period_start" in data
    assert "period_end" in data
    assert "daily_totals" in data
    assert "weekly_total" in data
    assert "monthly_total" in data
    # New fields from API-005 enhancement
    assert "daily_totals" in data
    assert "weekly_total" in data
    assert "monthly_total" in data

    # Verify data types
    assert isinstance(data["breakdown"], dict)
    assert isinstance(data["total_cost"], float)
    assert isinstance(data["period_days"], int)
    assert isinstance(data["daily_totals"], dict)
    assert isinstance(data["weekly_total"], float)
    assert isinstance(data["monthly_total"], float)
    assert isinstance(data["daily_totals"], dict)
    assert isinstance(data["weekly_total"], float)
    assert isinstance(data["monthly_total"], float)


def test_costs_daily_weekly_monthly(client, mock_cost_tracker):
    """Test daily, weekly, monthly totals are returned."""
    response = client.get("/v1/cortex/costs")
    data = response.get_json()
    
    # All should be non-negative
    assert data["weekly_total"] >= 0
    assert data["monthly_total"] >= 0
    
    # Weekly should be >= today's total (test data is from today)
    assert data["weekly_total"] >= data["total_cost"]


def test_costs_groupby_rank(client, mock_cost_tracker):
    """Test costs endpoint group_by=rank."""
    response = client.get("/v1/cortex/costs?group_by=rank")
    data = response.get_json()

    breakdown = data["breakdown"]

    # Should have entries for R0-R5
    for i in range(6):
        assert f"R{i}" in breakdown
        assert isinstance(breakdown[f"R{i}"], (int, float))


def test_costs_groupby_model(client, mock_cost_tracker):
    """Test costs endpoint group_by=model."""
    response = client.get("/v1/cortex/costs?group_by=model")
    data = response.get_json()

    breakdown = data["breakdown"]

    assert "ollama/phi3:mini" in breakdown
    assert "ollama/kimi-k2.5:cloud" in breakdown
    assert "anthropic/claude-3-haiku" in breakdown


def test_costs_groupby_pyramid(client, mock_cost_tracker):
    """Test costs endpoint group_by=pyramid."""
    response = client.get("/v1/cortex/costs?group_by=pyramid")
    data = response.get_json()

    breakdown = data["breakdown"]

    assert "test-pyramid-1" in breakdown
    assert "test-pyramid-2" in breakdown


def test_costs_days_parameter(client, mock_cost_tracker):
    """Test costs endpoint days parameter."""
    response = client.get("/v1/cortex/costs?days=7")
    data = response.get_json()

    assert data["period_days"] == 7


def test_costs_time_range_parameters(client, mock_cost_tracker):
    """Test costs endpoint start/end parameters."""
    end = datetime.now(UTC)
    start = end - timedelta(days=2)

    response = client.get(
        f"/v1/cortex/costs?start={start.isoformat()}&end={end.isoformat()}&group_by=rank"
    )
    data = response.get_json()

    assert response.status_code == 200
    assert data["period_days"] >= 1


# ============================================================================
# TEST: Performance Benchmarks (API-007)
# ============================================================================

def test_dashboard_performance(client, mock_registry, mock_cost_tracker):
    """Test dashboard response time <200ms target."""
    times = []

    for _ in range(100):
        start = time.time()
        response = client.get("/v1/cortex/dashboard")
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        assert response.status_code == 200

    avg = sum(times) / len(times)
    p99 = sorted(times)[98]

    print(f"\nDashboard Performance:")
    print(f"  Average: {avg:.1f}ms")
    print(f"  p99: {p99:.1f}ms")

    assert p99 < 200.0, f"p99 latency {p99:.1f}ms exceeds 200ms target"


def test_pyramids_performance(client, mock_cost_tracker):
    """Test pyramids endpoint response time."""
    times = []

    for _ in range(50):
        start = time.time()
        response = client.get("/v1/cortex/pyramids")
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        assert response.status_code == 200

    avg = sum(times) / len(times)
    p99 = sorted(times)[48]

    print(f"\nPyramids Performance:")
    print(f"  Average: {avg:.1f}ms")
    print(f"  p99: {p99:.1f}ms")

    assert p99 < 200.0


def test_models_performance(client, mock_registry):
    """Test models endpoint response time."""
    times = []

    for _ in range(50):
        start = time.time()
        response = client.get("/v1/cortex/models")
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        assert response.status_code == 200

    avg = sum(times) / len(times)
    p99 = sorted(times)[48]

    print(f"\nModels Performance:")
    print(f"  Average: {avg:.1f}ms")
    print(f"  p99: {p99:.1f}ms")

    assert p99 < 200.0


def test_costs_performance(client, mock_cost_tracker):
    """Test costs endpoint response time."""
    times = []

    for _ in range(50):
        start = time.time()
        response = client.get("/v1/cortex/costs")
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        assert response.status_code == 200

    avg = sum(times) / len(times)
    p99 = sorted(times)[48]

    print(f"\nCosts Performance:")
    print(f"  Average: {avg:.1f}ms")
    print(f"  p99: {p99:.1f}ms")

    assert p99 < 200.0


def test_load_performance_100_requests(client, mock_registry, mock_cost_tracker):
    """Test under simulated load - 100 concurrent-style requests."""
    endpoints = [
        "/v1/cortex/dashboard",
        "/v1/cortex/pyramids",
        "/v1/cortex/models",
        "/v1/cortex/costs"
    ]
    
    total_times = []
    
    for _ in range(25):  # 25 iterations x 4 endpoints = 100 requests
        for endpoint in endpoints:
            start = time.time()
            response = client.get(endpoint)
            elapsed = (time.time() - start) * 1000
            total_times.append(elapsed)
            assert response.status_code == 200
    
    avg = sum(total_times) / len(total_times)
    p99 = sorted(total_times)[98]
    
    print(f"\nLoad Test (100 requests):")
    print(f"  Average: {avg:.1f}ms")
    print(f"  p99: {p99:.1f}ms")
    
    assert p99 < 200.0, f"Load test p99 {p99:.1f}ms exceeds 200ms"


# ============================================================================
# TEST: Error Handling
# ============================================================================

def test_dashboard_handles_empty_registry(client, mock_cost_tracker):
    """Test dashboard handles empty registry gracefully."""
    registry = ModelCapabilityRegistry()
    with registry.lock:
        registry._profiles.clear()

    response = client.get("/v1/cortex/dashboard")

    assert response.status_code == 200
    data = response.get_json()

    assert data["overall_health"] == 100.0
    assert data["success_rate"] == 1.0


def test_pyramids_handles_empty_data(client):
    """Test pyramids endpoint handles empty cost tracker."""
    tracker = CostTracker.get_instance()
    tracker.entries.clear()

    response = client.get("/v1/cortex/pyramids")

    assert response.status_code == 200
    data = response.get_json()

    assert data["pyramids"] == []
    assert data["total_pyramids"] == 0


def test_models_handles_empty_registry(client):
    """Test models endpoint handles empty registry."""
    registry = ModelCapabilityRegistry()
    with registry.lock:
        registry._profiles.clear()

    response = client.get("/v1/cortex/models")

    assert response.status_code == 200
    data = response.get_json()

    assert data["models"] == []


def test_costs_handles_empty_tracker(client):
    """Test costs endpoint handles empty cost tracker."""
    tracker = CostTracker.get_instance()
    tracker.entries.clear()
    tracker._model_totals.clear()
    tracker._pyramid_totals.clear()

    response = client.get("/v1/cortex/costs?group_by=model")

    assert response.status_code == 200
    data = response.get_json()

    assert data["breakdown"] == {}
    assert data["total_cost"] == 0.0


def test_invalid_sort_parameter(client, mock_registry):
    """Test invalid sort parameter falls back gracefully."""
    response = client.get("/v1/cortex/models?sort_by=invalid")
    
    # Should not error, just return unsorted or default sorted
    assert response.status_code == 200
    data = response.get_json()
    assert "models" in data


def test_invalid_groupby_parameter(client, mock_cost_tracker):
    """Test invalid group_by parameter returns empty breakdown."""
    response = client.get("/v1/cortex/costs?group_by=invalid")
    
    assert response.status_code == 200
    data = response.get_json()
    # Invalid group_by should result in empty breakdown
    assert data["breakdown"] == {}


# ============================================================================
# TEST: Authorization Enforcement
# ============================================================================

@pytest.mark.parametrize(
    "path",
    [
        "/v1/cortex/dashboard",
        "/v1/cortex/pyramids",
        "/v1/cortex/models",
        "/v1/cortex/costs",
    ],
)
def test_auth_required_returns_401(client, monkeypatch, path):
    """Test endpoints require auth when configured."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    response = client.get(path)
    assert response.status_code == 401


@pytest.mark.parametrize(
    "path",
    [
        "/v1/cortex/dashboard",
        "/v1/cortex/pyramids",
        "/v1/cortex/models",
        "/v1/cortex/costs",
    ],
)
def test_auth_allows_session(client, monkeypatch, path, mock_registry, mock_cost_tracker):
    """Test authenticated session is allowed."""
    monkeypatch.setattr(login, "get_credentials_hash", lambda: "hash")
    with client.session_transaction() as sess:
        sess["authentication"] = "hash"
    response = client.get(path)
    assert response.status_code == 200


# ============================================================================
# RUN ALL TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
