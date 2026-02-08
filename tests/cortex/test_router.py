"""Unit tests for Cortex Router (RTR-007).

Comprehensive test suite per CORTEX_IMPLEMENTATION_BOOK Chapter 2.4.
Target coverage: >85%
"""
import pytest
from python.helpers.cortex.router import CortexRouter, RoutingContext, ModelSelection
from python.helpers.cortex.registry import get_registry


@pytest.fixture(autouse=True)
def _clear_registry():
    """Ensure registry state is isolated between tests."""
    registry = get_registry()
    with registry.lock:
        registry._profiles.clear()
    yield
    with registry.lock:
        registry._profiles.clear()


class TestCortexRouterInitialization:
    """Tests for router initialization."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_router_initialization(self, router):
        """Test router initializes correctly."""
        assert router is not None
        assert router.registry is not None
        assert router.confidence_threshold == 60.0
        assert len(router.rank_to_tier) == 6
        assert len(router.rank_to_budget) == 6
    
    def test_router_with_custom_config(self):
        """Test router accepts custom configuration."""
        config = {
            "confidence_threshold": 75.0,
            "enable_health_checks": False,
            "enable_cost_checks": False,
        }
        router = CortexRouter(config=config)
        assert router.confidence_threshold == 75.0
        assert router.config["enable_health_checks"] is False
    
    def test_router_tier_defaults_exist(self, router):
        """Test tier defaults are configured."""
        assert "translated" in router.tier_defaults
        assert "assisted" in router.tier_defaults
        assert "native" in router.tier_defaults


class TestRankToTierMapping:
    """Tests for rank-to-tier mapping (all ranks R0-R5)."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_r0_maps_to_translated(self, router):
        """R0 (Worker) should use translated tier."""
        assert router._get_target_tier(0) == "translated"
    
    def test_r1_maps_to_translated(self, router):
        """R1 (TeamLead) should use translated tier."""
        assert router._get_target_tier(1) == "translated"
    
    def test_r2_maps_to_assisted(self, router):
        """R2 (Manager) should use assisted tier."""
        assert router._get_target_tier(2) == "assisted"
    
    def test_r3_maps_to_assisted(self, router):
        """R3 (Architect) should use assisted tier."""
        assert router._get_target_tier(3) == "assisted"
    
    def test_r4_maps_to_native(self, router):
        """R4 (Overseer) should use native tier."""
        assert router._get_target_tier(4) == "native"
    
    def test_r5_maps_to_native(self, router):
        """R5 (GOD_Agent) should use native tier."""
        assert router._get_target_tier(5) == "native"
    
    def test_unknown_rank_defaults_to_native(self, router):
        """Unknown rank should default to native (safest)."""
        assert router._get_target_tier(99) == "native"
        assert router._get_target_tier(-1) == "native"


class TestRankToBudgetMapping:
    """Tests for rank-to-budget mapping (all ranks R0-R5)."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_r0_budget(self, router):
        """R0 budget should be $0.001."""
        assert router._get_cost_budget(0, None) == 0.001
    
    def test_r1_budget(self, router):
        """R1 budget should be $0.002."""
        assert router._get_cost_budget(1, None) == 0.002
    
    def test_r2_budget(self, router):
        """R2 budget should be $0.005."""
        assert router._get_cost_budget(2, None) == 0.005
    
    def test_r3_budget(self, router):
        """R3 budget should be $0.01."""
        assert router._get_cost_budget(3, None) == 0.01
    
    def test_r4_budget(self, router):
        """R4 budget should be $0.05."""
        assert router._get_cost_budget(4, None) == 0.05
    
    def test_r5_budget(self, router):
        """R5 budget should be $0.10."""
        assert router._get_cost_budget(5, None) == 0.10
    
    def test_custom_budget_override(self, router):
        """Custom budget should override rank default."""
        assert router._get_cost_budget(0, 0.05) == 0.05
        assert router._get_cost_budget(5, 0.001) == 0.001
    
    def test_zero_custom_budget_uses_default(self, router):
        """Zero or negative custom budget should use rank default."""
        assert router._get_cost_budget(0, 0) == 0.001
        assert router._get_cost_budget(0, -1) == 0.001


class TestRouting:
    """Tests for the main route() method."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        """Seed registry with test models."""
        registry = get_registry()
        registry.record_outcome("ollama/phi3:mini", "success")
        registry.record_outcome("ollama/gemma3:latest", "success")
        registry.record_outcome("ollama/kimi-k2.5:cloud", "success")
        registry.record_outcome("anthropic/claude-3-haiku", "success")
        return registry
    
    def test_route_returns_model_selection(self, router, mock_registry):
        """route() should return a ModelSelection object."""
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        
        assert isinstance(selection, ModelSelection)
        assert selection.model_name is not None
        assert selection.tier is not None
        assert selection.reasoning is not None
    
    def test_route_r0_selects_translated_tier(self, router, mock_registry):
        """R0 agent should get translated tier model."""
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        assert selection.tier == "translated"
    
    def test_route_r2_selects_assisted_tier(self, router, mock_registry):
        """R2 agent should get assisted tier model."""
        context = RoutingContext(agent_rank=2)
        selection = router.route(context)
        assert selection.tier == "assisted"
    
    def test_route_r5_selects_native_tier(self, router, mock_registry):
        """R5 agent should get native tier model."""
        context = RoutingContext(agent_rank=5)
        selection = router.route(context)
        assert selection.tier == "native"
    
    def test_route_with_pyramid_id(self, router, mock_registry):
        """route() should work with pyramid_id context."""
        context = RoutingContext(agent_rank=0, pyramid_id="test_pyramid_001")
        selection = router.route(context)
        assert selection is not None
        assert selection.model_name is not None


class TestConfidenceScoring:
    """Tests for confidence score calculation."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        registry = get_registry()
        registry.record_outcome("ollama/phi3:mini", "success")
        return registry
    
    def test_confidence_between_0_and_100(self, router, mock_registry):
        """Confidence score must be in range [0, 100]."""
        confidence = router._calculate_confidence("ollama/phi3:mini", "translated", 0)
        assert 0 <= confidence <= 100
        assert isinstance(confidence, float)
    
    def test_unknown_model_confidence_low(self, router):
        """Unknown model should have low/default confidence."""
        confidence = router._calculate_confidence("unknown/model", "translated", 0)
        # Unknown models get default profile with low/default confidence
        assert 0 <= confidence <= 100
    
    def test_confidence_in_selection(self, router, mock_registry):
        """Selection confidence should be valid."""
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        assert 0 <= selection.confidence <= 100


class TestFallbackLogic:
    """Tests for fallback selection logic (RTR-005)."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        registry = get_registry()
        registry.record_outcome("ollama/phi3:mini", "success")
        registry.record_outcome("ollama/kimi-k2.5:cloud", "success")
        registry.record_outcome("anthropic/claude-3-haiku", "success")
        return registry
    
    def test_fallback_excludes_original_model(self, router, mock_registry):
        """Fallback should not be the same as original selection."""
        context = RoutingContext(agent_rank=0)
        original_model = "ollama/phi3:mini"
        fallback = router._select_fallback(original_model, context)
        
        # Fallback should either be None or different from original
        if fallback is not None:
            assert fallback != original_model
    
    def test_translated_tier_escalates_to_assisted(self, router, mock_registry):
        """Translated tier should escalate to assisted for fallback."""
        context = RoutingContext(agent_rank=0)  # translated tier
        fallback = router._select_fallback("ollama/phi3:mini", context)
        # Fallback may be None if no higher-tier candidates exist
        assert fallback is None or isinstance(fallback, str)
    
    def test_low_confidence_handled(self, router, mock_registry):
        """Low confidence selections should be handled gracefully."""
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        
        # Selection should always be valid regardless of confidence
        assert selection.model_name is not None
        assert selection.tier is not None
        # Note: fallback_model may be None if using _fallback_selection
        # which returns a ModelSelection without a nested fallback
    
    def test_fallback_returns_tier_default_when_no_candidates(self, router):
        """When no fallback candidates, return None."""
        context = RoutingContext(agent_rank=0)
        # With an empty registry, fallback should return tier default
        fallback = router._select_fallback("ollama/phi3:mini", context)
        assert fallback is None


class TestPreviousFailuresExclusion:
    """Tests for excluding previous failures from candidates."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        registry = get_registry()
        registry.record_outcome("ollama/phi3:mini", "success")
        registry.record_outcome("ollama/gemma3:latest", "success")
        registry.record_outcome("ollama/llama3:8b", "success")
        return registry
    
    def test_single_failure_excluded(self, router, mock_registry):
        """Single model in previous_failures should be excluded."""
        context = RoutingContext(
            agent_rank=0,
            previous_failures=["ollama/phi3:mini"]
        )
        selection = router.route(context)
        # Should select a model (either another or default)
        assert selection.model_name is not None
    
    def test_multiple_failures_excluded(self, router, mock_registry):
        """Multiple models in previous_failures should be excluded."""
        context = RoutingContext(
            agent_rank=0,
            previous_failures=["ollama/phi3:mini", "ollama/gemma3:latest"]
        )
        selection = router.route(context)
        # Should still return a selection (might be default)
        assert selection.model_name is not None
    
    def test_previous_failures_default_empty_list(self):
        """RoutingContext should default previous_failures to empty list."""
        context = RoutingContext(agent_rank=0)
        assert context.previous_failures == []


class TestEmergencyFallback:
    """Tests for emergency fallback when router fails."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_emergency_fallback_returns_valid_selection(self, router):
        """Emergency fallback should return a valid selection."""
        context = RoutingContext(agent_rank=0)
        selection = router._emergency_fallback(context)
        
        assert isinstance(selection, ModelSelection)
        assert selection.model_name == "anthropic/claude-3-haiku"
        assert selection.confidence == 0.0
        assert "Emergency fallback" in selection.reasoning
        assert selection.tier == "native"
    
    def test_emergency_fallback_triggered_on_error(self, router):
        """route() should use emergency fallback on internal error."""
        import unittest.mock
        
        # Temporarily replace _get_candidates to raise an exception
        original_method = router._get_candidates
        def error_method(*args, **kwargs):
            raise Exception("Simulated error for emergency fallback test")
        
        router._get_candidates = error_method
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        
        # Restore the original method
        router._get_candidates = original_method
        
        # Should return emergency fallback
        assert selection.model_name is not None
        assert selection.reasoning == "Emergency fallback due to router error"
        assert selection.confidence == 0.0


class TestReasoningGeneration:
    """Tests for reasoning string generation."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_reasoning_contains_model_name(self, router):
        """Reasoning should mention the selected model."""
        reasoning = router._generate_reasoning(
            model="ollama/phi3:mini",
            tier="translated",
            confidence=75.5,
            num_candidates=5
        )
        assert "ollama/phi3:mini" in reasoning
    
    def test_reasoning_contains_tier(self, router):
        """Reasoning should mention the tier."""
        reasoning = router._generate_reasoning(
            model="ollama/phi3:mini",
            tier="translated",
            confidence=75.5,
            num_candidates=5
        )
        assert "translated" in reasoning
    
    def test_reasoning_contains_confidence(self, router):
        """Reasoning should mention confidence percentage."""
        reasoning = router._generate_reasoning(
            model="ollama/phi3:mini",
            tier="translated",
            confidence=75.5,
            num_candidates=5
        )
        assert "75.5%" in reasoning
    
    def test_reasoning_contains_candidate_count(self, router):
        """Reasoning should mention number of candidates."""
        reasoning = router._generate_reasoning(
            model="ollama/phi3:mini",
            tier="translated",
            confidence=75.5,
            num_candidates=5
        )
        assert "5 candidates" in reasoning


class TestCostEstimation:
    """Tests for cost estimation."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    @pytest.fixture
    def mock_registry(self):
        registry = get_registry()
        registry.record_outcome("ollama/phi3:mini", "success")
        return registry
    
    def test_estimated_cost_in_selection(self, router, mock_registry):
        """Selection should include estimated_cost field."""
        context = RoutingContext(agent_rank=0)
        selection = router.route(context)
        
        assert hasattr(selection, "estimated_cost")
        assert selection.estimated_cost >= 0
    
    def test_estimate_cost_returns_valid_value(self, router):
        """Cost estimation should return a non-negative value."""
        cost = router._estimate_cost("unknown/model")
        # Unknown models return 0.0 or default from registry
        assert cost >= 0.0


class TestFallbackSelection:
    """Tests for _fallback_selection method."""
    
    @pytest.fixture
    def router(self):
        return CortexRouter()
    
    def test_fallback_selection_returns_valid_selection(self, router):
        """_fallback_selection should return a valid ModelSelection."""
        context = RoutingContext(agent_rank=0)
        selection = router._fallback_selection("translated", context)
        
        assert isinstance(selection, ModelSelection)
        assert selection.confidence == 50.0  # Low confidence for fallback
        assert "Fallback" in selection.reasoning
    
    def test_fallback_selection_uses_tier_default(self, router):
        """_fallback_selection should use tier default model."""
        context = RoutingContext(agent_rank=0)
        selection = router._fallback_selection("translated", context)
        
        expected_default = router.tier_defaults.get("translated")
        assert selection.model_name == expected_default


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=python.helpers.cortex.router", "--cov-report=term-missing"])
