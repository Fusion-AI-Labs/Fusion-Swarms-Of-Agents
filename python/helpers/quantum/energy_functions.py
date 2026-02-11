"""
Energy Functions (Hamiltonians) for Quantum Optimization.

Provides Ising model Hamiltonians for specific optimization problems
in the Fusion Swarms ecosystem.

Each Hamiltonian defines:
- External field (h_i): Preference for individual spins
- Coupling matrix (J_ij): Relationships between spins
- Energy function: E = -sum(J_ij * s_i * s_j) + constraints
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class HamiltonianConfig:
    """Configuration for Hamiltonian construction."""
    field_weight: float = 1.0
    coupling_weight: float = 1.0
    constraint_penalty: float = 1000.0
    normalize: bool = True


class IsingHamiltonian(ABC):
    """
    Abstract base class for Ising model Hamiltonians.
    
    A Hamiltonian defines the energy landscape for an optimization problem.
    The quantum optimizer searches for the configuration (spins) that
    minimizes this energy.
    
    Attributes:
        n_spins: Number of spins in the system
        config: Hamiltonian configuration parameters
        
    The energy is computed as:
        E = sum(h_i * s_i) + sum(J_ij * s_i * s_j) + penalties
        
    where:
        h_i = external field at spin i
        J_ij = coupling between spins i and j
        s_i = spin value (+1 or -1)
    """
    
    def __init__(self, n_spins: int, config: Optional[HamiltonianConfig] = None):
        """
        Initialize Hamiltonian.
        
        Args:
            n_spins: Number of spins in the system
            config: Configuration parameters
        """
        self.n_spins = n_spins
        self.config = config or HamiltonianConfig()
        self._h: Optional[np.ndarray] = None
        self._J: Optional[np.ndarray] = None
        self._built = False
    
    @abstractmethod
    def build_field(self) -> np.ndarray:
        """
        Build the external field vector h.
        
        Returns:
            Array of shape (n_spins,) with field values
        """
        pass
    
    @abstractmethod
    def build_coupling(self) -> np.ndarray:
        """
        Build the coupling matrix J.
        
        Returns:
            Symmetric matrix of shape (n_spins, n_spins)
        """
        pass
    
    def build(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Build both field and coupling.
        
        Returns:
            Tuple of (h, J) arrays
        """
        self._h = self.build_field()
        self._J = self.build_coupling()
        
        # Normalize if requested
        if self.config.normalize:
            if np.any(self._h != 0):
                self._h = self._h / np.max(np.abs(self._h))
            if np.any(self._J != 0):
                max_j = np.max(np.abs(self._J))
                if max_j > 0:
                    self._J = self._J / max_j
        
        self._built = True
        return self._h, self._J
    
    def energy(self, spins: np.ndarray) -> float:
        """
        Calculate energy of a spin configuration.
        
        E = sum(h_i * s_i) + sum(J_ij * s_i * s_j)
        
        Args:
            spins: Array of spin values (+1 or -1)
            
        Returns:
            Energy value
        """
        if not self._built:
            self.build()
        
        # Field contribution
        field_energy = np.sum(self._h * spins) * self.config.field_weight
        
        # Coupling contribution
        coupling_energy = 0.0
        if np.any(self._J != 0):
            coupling_energy = -0.5 * spins @ self._J @ spins
            coupling_energy *= self.config.coupling_weight
        
        return field_energy + coupling_energy
    
    def get_field(self) -> np.ndarray:
        """Get external field (build if necessary)."""
        if not self._built:
            self.build()
        return self._h
    
    def get_coupling(self) -> np.ndarray:
        """Get coupling matrix (build if necessary)."""
        if not self._built:
            self.build()
        return self._J


class TaskWorkerHamiltonian(IsingHamiltonian):
    """
    Hamiltonian for task-to-worker assignment optimization.
    
    Problem: Assign N tasks to M workers minimizing total cost
    while respecting capabilities and dependencies.
    
    Spin encoding:
    - Each task i has M spins (one per worker)
    - spin[i*M + j] = +1 if task i assigned to worker j
    
    Energy terms:
    - Field: Worker capability fit for each task
    - Coupling: Task dependencies (keep dependent tasks together)
    - Constraint: Exactly one worker per task (penalty)
    """
    
    def __init__(
        self,
        n_tasks: int,
        n_workers: int,
        task_requirements: List[Dict[str, float]],
        worker_capabilities: List[Dict[str, float]],
        task_dependencies: Optional[Dict[int, List[int]]] = None,
        worker_costs: Optional[List[float]] = None,
        config: Optional[HamiltonianConfig] = None,
    ):
        """
        Initialize task-worker Hamiltonian.
        
        Args:
            n_tasks: Number of tasks to assign
            n_workers: Number of available workers
            task_requirements: List of capability requirements per task
            worker_capabilities: List of capabilities per worker
            task_dependencies: Dict mapping task -> list of dependent tasks
            worker_costs: Cost per worker (optional)
            config: Hamiltonian configuration
        """
        n_spins = n_tasks * n_workers
        super().__init__(n_spins, config)
        
        self.n_tasks = n_tasks
        self.n_workers = n_workers
        self.task_requirements = task_requirements
        self.worker_capabilities = worker_capabilities
        self.task_dependencies = task_dependencies or {}
        self.worker_costs = worker_costs or [1.0] * n_workers
    
    def _compute_capability_fit(
        self,
        requirements: Dict[str, float],
        capabilities: Dict[str, float],
    ) -> float:
        """
        Compute how well capabilities match requirements.
        
        Returns value in [0, 1] where 1 = perfect match.
        """
        if not requirements:
            return 1.0
        
        fit = 0.0
        for key, req in requirements.items():
            cap = capabilities.get(key, 0.0)
            # Perfect match = 1.0, complete mismatch = 0.0
            fit += 1.0 - min(1.0, abs(req - cap))
        
        return fit / len(requirements)
    
    def build_field(self) -> np.ndarray:
        """Build external field based on capability fit and cost."""
        h = np.zeros(self.n_spins)
        
        for i in range(self.n_tasks):
            requirements = self.task_requirements[i]
            
            for j in range(self.n_workers):
                capabilities = self.worker_capabilities[j]
                
                # Capability fit (higher is better, so negate for energy)
                fit = self._compute_capability_fit(requirements, capabilities)
                
                # Cost penalty
                cost = self.worker_costs[j]
                
                # Combined field: prefer good fit, low cost
                idx = i * self.n_workers + j
                h[idx] = -(fit * 10 - cost * 0.1)
        
        return h
    
    def build_coupling(self) -> np.ndarray:
        """Build coupling matrix for task dependencies."""
        J = np.zeros((self.n_spins, self.n_spins))
        
        # Add coupling for dependent tasks
        for task_i, deps in self.task_dependencies.items():
            for task_j in deps:
                if task_i < task_j:  # Only upper triangle
                    # Couple all worker pairs for these tasks
                    for worker_a in range(self.n_workers):
                        for worker_b in range(self.n_workers):
                            idx_i = task_i * self.n_workers + worker_a
                            idx_j = task_j * self.n_workers + worker_b
                            
                            # Negative coupling = attractive (same spin preferred)
                            # Tasks should be on same worker if possible
                            if worker_a == worker_b:
                                J[idx_i, idx_j] = -5.0
        
        return J
    
    def decode_solution(self, spins: np.ndarray) -> Dict[int, int]:
        """
        Decode spin configuration to task assignments.
        
        Args:
            spins: Spin configuration
            
        Returns:
            Dict mapping task_id -> worker_id
        """
        assignment = {}
        
        for i in range(self.n_tasks):
            # Find worker with highest spin value
            task_spins = spins[i * self.n_workers:(i + 1) * self.n_workers]
            best_worker = np.argmax(task_spins)
            assignment[i] = best_worker
        
        return assignment


class ModelSelectionHamiltonian(IsingHamiltonian):
    """
    Hamiltonian for LLM provider/model selection.
    
    Problem: Select optimal model from N providers given requirements.
    
    Spin encoding:
    - One spin per provider
    - spin[i] = +1 if provider i selected, -1 otherwise
    
    Constraint: Exactly one provider must be selected.
    """
    
    def __init__(
        self,
        provider_scores: List[float],
        provider_costs: List[float],
        budget: Optional[float] = None,
        config: Optional[HamiltonianConfig] = None,
    ):
        """
        Initialize model selection Hamiltonian.
        
        Args:
            provider_scores: Quality/capability score per provider
            provider_costs: Cost per provider
            budget: Maximum cost budget (optional)
            config: Hamiltonian configuration
        """
        super().__init__(len(provider_scores), config)
        
        self.provider_scores = np.array(provider_scores)
        self.provider_costs = np.array(provider_costs)
        self.budget = budget
    
    def build_field(self) -> np.ndarray:
        """Build field based on provider scores."""
        # Higher score = more negative field (lower energy when spin=+1)
        return -self.provider_scores * 10
    
    def build_coupling(self) -> np.ndarray:
        """Build coupling to enforce single selection."""
        J = np.zeros((self.n_spins, self.n_spins))
        
        # Add positive coupling between all pairs
        # This penalizes selecting multiple providers
        for i in range(self.n_spins):
            for j in range(i + 1, self.n_spins):
                J[i, j] = self.config.constraint_penalty
        
        return J
    
    def energy(self, spins: np.ndarray) -> float:
        """Calculate energy with budget constraint."""
        base_energy = super().energy(spins)
        
        # Budget constraint penalty
        if self.budget is not None:
            selected = (spins > 0)
            total_cost = np.sum(self.provider_costs * selected)
            
            if total_cost > self.budget:
                penalty = (total_cost - self.budget) ** 2 * self.config.constraint_penalty
                base_energy += penalty
        
        # Hard constraint: exactly one provider
        selected_count = np.sum(spins > 0)
        if selected_count != 1:
            penalty = (selected_count - 1) ** 2 * self.config.constraint_penalty
            base_energy += penalty
        
        return base_energy
    
    def decode_solution(self, spins: np.ndarray) -> int:
        """Decode to selected provider index."""
        return int(np.argmax(spins))


class AgentTaskHamiltonian(IsingHamiltonian):
    """
    Hamiltonian for GOD Agents Network task matching.
    
    Problem: Match N agents to M tasks maximizing total utility.
    
    Spin encoding:
    - Each agent-task pair is a spin
    - spin[i*M + j] = +1 if agent i takes task j
    
    Constraints:
    - Each task assigned to exactly one agent
    - Each agent can take multiple tasks (up to limit)
    """
    
    def __init__(
        self,
        n_agents: int,
        n_tasks: int,
        utility_matrix: np.ndarray,
        agent_capacity: Optional[List[int]] = None,
        config: Optional[HamiltonianConfig] = None,
    ):
        """
        Initialize agent-task Hamiltonian.
        
        Args:
            n_agents: Number of agents
            n_tasks: Number of tasks
            utility_matrix: Utility[i, j] of assigning agent i to task j
            agent_capacity: Max tasks per agent (optional)
            config: Hamiltonian configuration
        """
        super().__init__(n_agents * n_tasks, config)
        
        self.n_agents = n_agents
        self.n_tasks = n_tasks
        self.utility_matrix = utility_matrix
        self.agent_capacity = agent_capacity or [1] * n_agents
    
    def build_field(self) -> np.ndarray:
        """Build field from utility matrix."""
        # Flatten utility matrix (negative because lower energy = better)
        return -self.utility_matrix.flatten() * 10
    
    def build_coupling(self) -> np.ndarray:
        """Build coupling to enforce assignment constraints."""
        J = np.zeros((self.n_spins, self.n_spins))
        
        # For each task, agents compete (only one can take it)
        for task_j in range(self.n_tasks):
            for agent_a in range(self.n_agents):
                for agent_b in range(agent_a + 1, self.n_agents):
                    idx_a = agent_a * self.n_tasks + task_j
                    idx_b = agent_b * self.n_tasks + task_j
                    
                    # Negative coupling = antiferromagnetic (can't both take task)
                    # When both spins are +1 (both take task): -J*s_i*s_j = -(-1000)*1*1 = +1000 (high energy, bad)
                    # When one is +1, one is -1: -J*s_i*s_j = -(-1000)*1*-1 = -1000 (low energy, good)
                    # Make symmetric for proper quadratic form
                    J[idx_a, idx_b] = -self.config.constraint_penalty
                    J[idx_b, idx_a] = -self.config.constraint_penalty
        
        return J
    
    def energy(self, spins: np.ndarray) -> float:
        """Calculate energy with capacity constraints."""
        base_energy = super().energy(spins)
        
        # Capacity constraints
        for agent_i in range(self.n_agents):
            agent_spins = spins[agent_i * self.n_tasks:(agent_i + 1) * self.n_tasks]
            tasks_taken = np.sum(agent_spins > 0)
            
            if tasks_taken > self.agent_capacity[agent_i]:
                penalty = (tasks_taken - self.agent_capacity[agent_i]) ** 2
                penalty *= self.config.constraint_penalty
                base_energy += penalty
        
        return base_energy
    
    def decode_solution(self, spins: np.ndarray) -> Dict[int, int]:
        """Decode to agent-task assignments."""
        assignments = {}
        
        for task_j in range(self.n_tasks):
            # Find agent with highest spin for this task
            task_spins = spins[task_j::self.n_tasks]
            best_agent = np.argmax(task_spins)
            
            if task_spins[best_agent] > 0:
                assignments[task_j] = best_agent
        
        return assignments


class SimpleIsingHamiltonian(IsingHamiltonian):
    """
    Simple Hamiltonian for testing and basic problems.
    
    Just uses provided h and J matrices directly.
    """
    
    def __init__(
        self,
        h: np.ndarray,
        J: Optional[np.ndarray] = None,
        config: Optional[HamiltonianConfig] = None,
    ):
        """
        Initialize with explicit matrices.
        
        Args:
            h: External field vector
            J: Coupling matrix (optional)
            config: Hamiltonian configuration
        """
        super().__init__(len(h), config)
        self._h_input = h
        self._J_input = J if J is not None else np.zeros((len(h), len(h)))
    
    def build_field(self) -> np.ndarray:
        """Return provided field."""
        return self._h_input.copy()
    
    def build_coupling(self) -> np.ndarray:
        """Return provided coupling."""
        return self._J_input.copy()
