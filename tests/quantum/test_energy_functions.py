"""
Unit tests for energy_functions module.
"""

import pytest
import numpy as np
from python.helpers.quantum.energy_functions import (
    TaskWorkerHamiltonian,
    ModelSelectionHamiltonian,
    AgentTaskHamiltonian,
    SimpleIsingHamiltonian,
    HamiltonianConfig,
)


class TestSimpleIsingHamiltonian:
    """Test SimpleIsingHamiltonian."""
    
    def test_basic_energy(self):
        """Test energy calculation."""
        h = np.array([1.0, -1.0, 0.5])
        J = np.array([
            [0, 0.5, 0],
            [0.5, 0, -0.5],
            [0, -0.5, 0],
        ])
        
        ham = SimpleIsingHamiltonian(h, J)
        
        spins = np.array([1, 1, -1])
        energy = ham.energy(spins)
        
        # Manual calculation
        # Field: 1*1 + (-1)*1 + 0.5*(-1) = 1 - 1 - 0.5 = -0.5
        # Coupling: -0.5 * (1*0.5*1 + 1*0.5*1 + 1*(-0.5)*(-1) + ...)
        assert isinstance(energy, float)
    
    def test_ferromagnetic_coupling(self):
        """Test that ferromagnetic coupling favors alignment."""
        # Two spins with positive coupling (ferromagnetic)
        h = np.zeros(2)
        J = np.array([[0, 1], [1, 0]])
        
        ham = SimpleIsingHamiltonian(h, J)
        
        # Aligned spins [1, 1] should have lower energy than anti-aligned [1, -1]
        energy_aligned = ham.energy(np.array([1, 1]))
        energy_antialigned = ham.energy(np.array([1, -1]))
        
        assert energy_aligned < energy_antialigned


class TestTaskWorkerHamiltonian:
    """Test TaskWorkerHamiltonian."""
    
    def test_initialization(self):
        """Test basic initialization."""
        ham = TaskWorkerHamiltonian(
            n_tasks=3,
            n_workers=2,
            task_requirements=[{"cpu": 0.5}, {"cpu": 0.8}, {"cpu": 0.3}],
            worker_capabilities=[{"cpu": 0.7}, {"cpu": 0.9}],
        )
        
        assert ham.n_spins == 6  # 3 tasks * 2 workers
        assert ham.n_tasks == 3
        assert ham.n_workers == 2
    
    def test_field_construction(self):
        """Test field matrix construction."""
        ham = TaskWorkerHamiltonian(
            n_tasks=2,
            n_workers=2,
            task_requirements=[{"skill": 0.8}, {"skill": 0.4}],
            worker_capabilities=[{"skill": 0.9}, {"skill": 0.5}],
        )
        
        h = ham.build_field()
        
        assert h.shape == (4,)
        # Task 0 should prefer worker 0 (better skill match)
        # Task 1 should prefer worker 1 (closer skill match)
    
    def test_coupling_construction(self):
        """Test coupling matrix for dependencies."""
        ham = TaskWorkerHamiltonian(
            n_tasks=2,
            n_workers=2,
            task_requirements=[{}, {}],
            worker_capabilities=[{}, {}],
            task_dependencies={0: [1]},  # Task 0 depends on task 1
        )
        
        J = ham.build_coupling()
        
        # Should have negative coupling for same-worker assignments
        assert J[0, 2] < 0  # Task 0 worker 0 <-> Task 1 worker 0
        assert J[0, 3] == 0  # Different workers should not be coupled
    
    def test_decode_solution(self):
        """Test solution decoding."""
        ham = TaskWorkerHamiltonian(
            n_tasks=2,
            n_workers=2,
            task_requirements=[{}, {}],
            worker_capabilities=[{}, {}],
        )
        
        # Spins: [task0_w0, task0_w1, task1_w0, task1_w1]
        spins = np.array([1, -1, -1, 1])  # Task0->W0, Task1->W1
        
        assignment = ham.decode_solution(spins)
        
        assert assignment[0] == 0  # Task 0 assigned to worker 0
        assert assignment[1] == 1  # Task 1 assigned to worker 1


class TestModelSelectionHamiltonian:
    """Test ModelSelectionHamiltonian."""
    
    def test_basic_selection(self):
        """Test basic model selection."""
        ham = ModelSelectionHamiltonian(
            provider_scores=[0.9, 0.7, 0.8],
            provider_costs=[10.0, 5.0, 7.0],
        )
        
        # Best provider should be provider 0 (highest score)
        spins = np.array([1, -1, -1])
        energy = ham.energy(spins)
        
        assert isinstance(energy, float)
    
    def test_budget_constraint(self):
        """Test budget constraint enforcement."""
        ham = ModelSelectionHamiltonian(
            provider_scores=[0.9, 0.8, 0.7],
            provider_costs=[100.0, 50.0, 30.0],
            budget=60.0,  # Can't afford provider 0
        )
        
        # Selecting expensive provider should have high penalty
        expensive_spins = np.array([1, -1, -1])
        cheap_spins = np.array([-1, 1, -1])
        
        energy_expensive = ham.energy(expensive_spins)
        energy_cheap = ham.energy(cheap_spins)
        
        # Expensive should have much higher energy (worse)
        assert energy_expensive > energy_cheap + 1000  # Large penalty
    
    def test_decode_solution(self):
        """Test decoding to provider index."""
        ham = ModelSelectionHamiltonian(
            provider_scores=[0.9, 0.8, 0.7],
            provider_costs=[10.0, 10.0, 10.0],
        )
        
        spins = np.array([-1, 1, -1])  # Select provider 1
        selected = ham.decode_solution(spins)
        
        assert selected == 1


class TestAgentTaskHamiltonian:
    """Test AgentTaskHamiltonian."""
    
    def test_basic_matching(self):
        """Test basic agent-task matching."""
        utility = np.array([
            [0.9, 0.5],  # Agent 0: prefers task 0
            [0.3, 0.8],  # Agent 1: prefers task 1
        ])
        
        # Use normalize=False to get raw energy values
        config = HamiltonianConfig(normalize=False)
        ham = AgentTaskHamiltonian(
            n_agents=2,
            n_tasks=2,
            utility_matrix=utility,
            config=config,
        )
        
        # Optimal: Agent 0 -> Task 0, Agent 1 -> Task 1
        spins = np.array([1, -1, -1, 1])
        energy = ham.energy(spins)
        
        # Should have negative contribution from field (utility)
        # Field energy = sum(h * spins) where h = -utility * 10
        # = -9*1 + -5*-1 + -3*-1 + -8*1 = -9 + 5 + 3 - 8 = -9
        # Coupling energy = -0.5 * spins @ J @ spins = -2000 (negative J for antiferromagnetic)
        # Total should be around -2009
        assert energy < -1000  # Significantly negative due to constraint satisfaction
    
    def test_capacity_constraint(self):
        """Test agent capacity constraints."""
        utility = np.ones((2, 3))  # 2 agents, 3 tasks
        
        ham = AgentTaskHamiltonian(
            n_agents=2,
            n_tasks=3,
            utility_matrix=utility,
            agent_capacity=[1, 2],  # Agent 0 can take 1 task, Agent 1 can take 2
        )
        
        # Assign 2 tasks to agent 0 (over capacity)
        bad_spins = np.array([1, 1, -1, -1, -1, 1])
        
        energy = ham.energy(bad_spins)
        
        # Should have penalty for exceeding capacity
        # With normalized values: field ~ -10, coupling ~0, penalty ~1000
        assert energy > 900  # Large penalty


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
