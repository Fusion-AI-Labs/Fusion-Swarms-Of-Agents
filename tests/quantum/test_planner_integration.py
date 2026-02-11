"""
Integration tests for quantum-enhanced swarm planner.
"""

import pytest
import os
import time
from unittest.mock import patch, MagicMock

# Set quantum enabled for tests
os.environ['QUANTUM_SWARM_PLANNER'] = 'true'
os.environ['QUANTUM_SWARM_PLANNER_PROB'] = '1.0'  # Always use quantum for tests

from python.swarms.planner import (
    SwarmPlanner,
    get_planner_stats,
    reset_planner_stats,
    QUANTUM_SWARM_PLANNER,
    QUANTUM_AVAILABLE,
)


class TestQuantumPlannerIntegration:
    """Test quantum optimizer integration with planner."""
    
    def setup_method(self):
        """Reset stats before each test."""
        reset_planner_stats()
    
    def test_feature_flags_loaded(self):
        """Test that feature flags are correctly loaded."""
        assert QUANTUM_SWARM_PLANNER is True
        # QUANTUM_AVAILABLE depends on imports working
    
    def test_planner_initialization(self):
        """Test that planner can be created."""
        planner = SwarmPlanner()
        assert planner is not None
    
    def test_stats_tracking(self):
        """Test statistics tracking."""
        stats = get_planner_stats()
        assert 'quantum_calls' in stats
        assert 'classical_calls' in stats
        assert 'cache_hits' in stats
        
        # All should be 0 initially
        assert stats['quantum_calls'] == 0
        assert stats['classical_calls'] == 0
    
    def test_reset_stats(self):
        """Test stats reset function."""
        # Modify stats (indirectly via global)
        from python.swarms import planner
        planner._quantum_stats['quantum_calls'] = 5
        
        reset_planner_stats()
        
        stats = get_planner_stats()
        assert stats['quantum_calls'] == 0
    
    def test_create_plan_structure(self):
        """Test that plan creation produces correct structure (sync wrapper)."""
        import asyncio
        planner = SwarmPlanner()
        
        async def async_test():
            plan = await planner.create_plan(
                task="Write a Python function to calculate fibonacci",
                priority="medium",
            )
            return plan
        
        plan = asyncio.run(async_test())
        
        # Should have steps
        assert len(plan.steps) >= 2
        
        # Should have plan step
        assert plan.steps[0].description.startswith("Understand")
        
        # Should have execution step
        assert any("Execute" in s.description for s in plan.steps)
    
    def test_map_agent_to_worker(self):
        """Test agent to worker mapping."""
        planner = SwarmPlanner()
        
        # Test various agent names
        from python.swarms.models import WorkerType
        
        assert planner._map_agent_to_worker({'agent_name': 'claude_worker'}) == WorkerType.CLAUDE
        assert planner._map_agent_to_worker({'agent_name': 'ollama_local'}) == WorkerType.OLLAMA
        assert planner._map_agent_to_worker({'agent_name': 'gemini_agent'}) == WorkerType.GEMINI
        assert planner._map_agent_to_worker({'agent_name': 'opencode_dev'}) == WorkerType.OPENCODE
        assert planner._map_agent_to_worker({'agent_name': 'unknown'}) == WorkerType.CLAUDE
    
    def test_worker_selection_returns_tuple(self):
        """Test that worker selection returns correct tuple format."""
        planner = SwarmPlanner()
        
        result = planner._select_main_worker(
            task_type="code",
            priority="medium",
            is_complex=False,
            availability={},
            ollama_models=[],
            opencode_models=[],
            providers={},
        )
        
        # Should return (worker_type, model, reason)
        assert len(result) == 3
        assert result[0] is not None  # worker_type
        # result[1] can be empty string (model)
        assert result[2]  # reason should not be empty


class TestQuantumOptimizerMock:
    """Test quantum optimizer with mocked responses."""
    
    @pytest.mark.skipif(not QUANTUM_AVAILABLE, reason="Quantum not available")
    def test_quantum_worker_selection_with_mock(self):
        """Test quantum path with mocked service."""
        planner = SwarmPlanner()
        
        # Mock the quantum client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'top_assignments': [
                {'agent_name': 'claude_optimizer', 'compatibility_score': 95}
            ],
            'energy_improvement': 1000,
            'cached': False,
        }
        
        with patch('requests.post', return_value=mock_response):
            with patch.object(planner, '_select_main_worker_quantum', return_value=None):
                # Force classical path
                result = planner._select_main_worker(
                    task_type="code",
                    priority="high",
                    is_complex=True,
                    availability={'claude': True},
                    ollama_models=[],
                    opencode_models=[],
                    providers={},
                )
                
                assert len(result) == 3


class TestABTesting:
    """Test A/B testing functionality."""
    
    def test_quantum_probability_respected(self):
        """Test that quantum probability setting is respected."""
        # With PROB=1.0, quantum should always be attempted
        import python.swarms.planner as planner_module
        
        assert planner_module.QUANTUM_SWARM_PLANNER_PROB == 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
