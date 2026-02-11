"""
Unit tests for base_optimizer module.
"""

import pytest
import numpy as np
from python.helpers.quantum.base_optimizer import (
    OptimizationResult,
    QuantumOptimizer,
    SimulatedAnnealingOptimizer,
    ConvergenceStatus,
)


class TestOptimizationResult:
    """Test OptimizationResult dataclass."""
    
    def test_basic_creation(self):
        """Test basic result creation."""
        config = np.array([1, -1, 1, -1])
        result = OptimizationResult(
            configuration=config,
            energy=-10.5,
            iterations=100,
        )
        
        assert np.array_equal(result.configuration, config)
        assert result.energy == -10.5
        assert result.iterations == 100
    
    def test_improvement_calculation(self):
        """Test improvement calculation."""
        result = OptimizationResult(
            configuration=np.array([1, 1]),
            energy=5.0,
            iterations=50,
            convergence_history=[10.0, 8.0, 6.0, 5.0],
        )
        
        assert result.improvement == 5.0  # 10.0 - 5.0
        assert result.improvement_percentage == 50.0  # (5/10) * 100
    
    def test_to_dict(self):
        """Test serialization to dict."""
        result = OptimizationResult(
            configuration=np.array([1, -1]),
            energy=-5.0,
            iterations=10,
            convergence_history=[0.0, -2.0, -5.0],
        )
        
        d = result.to_dict()
        assert d['energy'] == -5.0
        assert d['iterations'] == 10
        assert 'improvement' in d


class SimpleTestOptimizer(QuantumOptimizer):
    """Simple optimizer for testing."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.energy_call_count = 0
    
    def energy(self, configuration: np.ndarray) -> float:
        """Energy = sum of squares."""
        self.energy_call_count += 1
        return float(np.sum(configuration ** 2))
    
    def propose_neighbor(self, configuration: np.ndarray) -> np.ndarray:
        """Flip one random spin."""
        neighbor = configuration.copy()
        idx = np.random.randint(len(configuration))
        neighbor[idx] *= -1
        return neighbor


class TestQuantumOptimizer:
    """Test QuantumOptimizer base class."""
    
    def test_initialization(self):
        """Test optimizer initialization."""
        opt = SimpleTestOptimizer(
            initial_temperature=2.0,
            cooling_rate=0.99,
            max_iterations=500,
        )
        
        assert opt.T0 == 2.0
        assert opt.alpha == 0.99
        assert opt.max_iter == 500
    
    def test_acceptance_probability(self):
        """Test Metropolis acceptance probability."""
        opt = SimpleTestOptimizer()
        
        # Better energy should always be accepted
        assert opt.acceptance_probability(10.0, 5.0, 1.0) == 1.0
        
        # Worse energy accepted with probability < 1
        prob = opt.acceptance_probability(5.0, 10.0, 1.0)
        assert 0.0 < prob < 1.0
        
        # Higher temperature = higher probability
        prob_hot = opt.acceptance_probability(5.0, 10.0, 2.0)
        prob_cold = opt.acceptance_probability(5.0, 10.0, 0.5)
        assert prob_hot > prob_cold
    
    def test_convergence_detection(self):
        """Test convergence detection."""
        opt = SimpleTestOptimizer(convergence_window=5, convergence_tolerance=0.01)
        
        # Flat history = converged
        flat_history = [1.0, 1.0, 1.0, 1.0, 1.0]
        assert opt.check_convergence(flat_history, 5, 0.01)
        
        # Changing history = not converged
        changing_history = [1.0, 0.9, 0.8, 0.7, 0.6]
        assert not opt.check_convergence(changing_history, 5, 0.01)
    
    def test_simple_optimization(self):
        """Test basic optimization."""
        opt = SimpleTestOptimizer(
            max_iterations=100,
            verbose=False,
        )
        
        result = opt.optimize(n_spins=5)
        
        assert result.iterations > 0
        assert result.iterations <= 100
        assert result.energy <= 5.0  # Max energy for 5 spins
        assert len(result.convergence_history) == result.iterations + 1
    
    def test_with_initial_config(self):
        """Test optimization with initial configuration."""
        opt = SimpleTestOptimizer(max_iterations=50)
        
        # Start with all +1 (energy = 5)
        initial = np.ones(5)
        result = opt.optimize(initial_config=initial)
        
        assert result.energy <= 5.0


class TestSimulatedAnnealingOptimizer:
    """Test SimulatedAnnealingOptimizer."""
    
    def test_with_functions(self):
        """Test using function-based optimization."""
        opt = SimulatedAnnealingOptimizer()
        
        # Define simple problem: minimize sum of squares
        def energy_fn(spins):
            return float(np.sum(spins ** 2))
        
        def neighbor_fn(spins):
            neighbor = spins.copy()
            idx = np.random.randint(len(spins))
            neighbor[idx] *= -1
            return neighbor
        
        opt = SimulatedAnnealingOptimizer(max_iterations=100)
        result = opt.optimize_with_functions(
            energy_fn=energy_fn,
            neighbor_fn=neighbor_fn,
            n_spins=4,
        )
        
        assert result.energy <= 4.0  # All spins contribute 1
    
    def test_without_functions_raises(self):
        """Test that unset functions raise error."""
        opt = SimulatedAnnealingOptimizer()
        
        with pytest.raises(RuntimeError, match="Energy function not set"):
            opt.energy(np.ones(3))
        
        with pytest.raises(RuntimeError, match="Neighbor function not set"):
            opt.propose_neighbor(np.ones(3))


class TestBruteForceVerification:
    """Verify optimizer finds optimal on small problems."""
    
    def test_small_problem_exact(self):
        """Test that small problem finds exact optimum."""
        # Problem: minimize -s1*s2 - s2*s3 (antiferromagnetic chain)
        # Optimal: alternating spins [1, -1, 1] or [-1, 1, -1]
        # Energy: -2 (each bond contributes -1)
        
        J = np.array([
            [0, -1, 0],
            [-1, 0, -1],
            [0, -1, 0],
        ])
        
        def energy(spins):
            return -0.5 * spins @ J @ spins
        
        def neighbor(spins):
            idx = np.random.randint(len(spins))
            new_spins = spins.copy()
            new_spins[idx] *= -1
            return new_spins
        
        opt = SimulatedAnnealingOptimizer(
            initial_temperature=2.0,
            cooling_rate=0.99,
            max_iterations=1000,
        )
        
        # Run multiple times to account for randomness
        best_energy = float('inf')
        for _ in range(10):
            # Create new optimizer each time to reset state
            test_opt = SimulatedAnnealingOptimizer(
                initial_temperature=2.0,
                cooling_rate=0.99,
                max_iterations=200,
            )
            result = test_opt.optimize_with_functions(
                energy_fn=energy,
                neighbor_fn=neighbor,
                n_spins=3,
            )
            best_energy = min(best_energy, result.energy)
        
        # Should find optimal energy of -2
        assert best_energy <= -1.9  # Allow small tolerance


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
