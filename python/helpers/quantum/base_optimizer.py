"""
Base Optimizer for Quantum-Inspired Optimization.

Provides the core simulated annealing algorithm and abstract base classes
for implementing domain-specific optimizers.
"""

import numpy as np
import time
from typing import Callable, Optional, List, Dict, Any
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from enum import Enum
import logging

# Configure logging
logger = logging.getLogger(__name__)


class ConvergenceStatus(Enum):
    """Status of optimization convergence."""
    CONVERGED = "converged"
    MAX_ITERATIONS = "max_iterations"
    TIMEOUT = "timeout"
    STALLED = "stalled"
    ERROR = "error"


@dataclass
class OptimizationResult:
    """
    Result container for quantum optimization.
    
    Attributes:
        configuration: Final spin configuration (optimal or best found)
        energy: Final energy value (lower is better)
        iterations: Number of iterations performed
        convergence_history: Energy at each iteration
        status: Convergence status
        metadata: Additional information (timing, parameters, etc.)
    """
    configuration: np.ndarray
    energy: float
    iterations: int
    convergence_history: List[float] = field(default_factory=list)
    status: ConvergenceStatus = ConvergenceStatus.CONVERGED
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate result after creation."""
        if self.iterations < 0:
            raise ValueError(f"Iterations must be non-negative, got {self.iterations}")
        if len(self.convergence_history) != self.iterations + 1:
            # +1 because history includes initial energy
            logger.warning(
                f"History length ({len(self.convergence_history)}) doesn't match "
                f"iterations ({self.iterations})"
            )
    
    @property
    def improvement(self) -> float:
        """Calculate energy improvement from start to finish."""
        if not self.convergence_history:
            return 0.0
        return self.convergence_history[0] - self.energy
    
    @property
    def improvement_percentage(self) -> float:
        """Calculate percentage improvement."""
        if not self.convergence_history or self.convergence_history[0] == 0:
            return 0.0
        return (self.improvement / abs(self.convergence_history[0])) * 100
    
    @property
    def convergence_rate(self) -> float:
        """Calculate average energy reduction per iteration."""
        if self.iterations == 0:
            return 0.0
        return self.improvement / self.iterations
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary (for serialization)."""
        return {
            'configuration': self.configuration.tolist(),
            'energy': float(self.energy),
            'iterations': self.iterations,
            'convergence_history': [float(e) for e in self.convergence_history],
            'status': self.status.value,
            'metadata': self.metadata,
            'improvement': self.improvement,
            'improvement_percentage': self.improvement_percentage,
        }


class QuantumOptimizer(ABC):
    """
    Abstract base class for quantum-inspired optimizers.
    
    Implements the template method pattern for simulated annealing.
    Subclasses must implement energy() and propose_neighbor() methods
    for their specific optimization problem.
    
    The algorithm works by:
    1. Starting with an initial configuration (random or heuristic)
    2. Iteratively proposing neighbor configurations
    3. Accepting better configurations always
    4. Accepting worse configurations probabilistically (Metropolis criterion)
    5. Gradually reducing temperature to settle into optimum
    
    This "thermal fluctuation" allows escaping local optima (quantum tunneling).
    
    Example:
        class MyOptimizer(QuantumOptimizer):
            def energy(self, config):
                return np.sum(config ** 2)  # Minimize sum of squares
            
            def propose_neighbor(self, config):
                neighbor = config.copy()
                idx = np.random.randint(len(config))
                neighbor[idx] *= -1  # Flip one spin
                return neighbor
        
        optimizer = MyOptimizer(max_iterations=1000)
        result = optimizer.optimize(n_spins=10)
        print(f"Optimal energy: {result.energy}")
    """
    
    def __init__(
        self,
        initial_temperature: float = 1.0,
        cooling_rate: float = 0.995,
        min_temperature: float = 0.001,
        max_iterations: int = 10000,
        reheat_threshold: int = 1000,
        convergence_window: int = 100,
        convergence_tolerance: float = 1e-6,
        random_seed: Optional[int] = None,
        verbose: bool = False,
    ):
        """
        Initialize the optimizer.
        
        Args:
            initial_temperature: Starting temperature (T0)
            cooling_rate: Multiplicative cooling factor (alpha)
            min_temperature: Minimum temperature before stopping
            max_iterations: Maximum number of iterations
            reheat_threshold: Iterations without improvement before reheating
            convergence_window: Window size for convergence detection
            convergence_tolerance: Energy change threshold for convergence
            random_seed: Seed for reproducible results
            verbose: Print progress information
        """
        self.T0 = initial_temperature
        self.alpha = cooling_rate
        self.T_min = min_temperature
        self.max_iter = max_iterations
        self.reheat_threshold = reheat_threshold
        self.convergence_window = convergence_window
        self.convergence_tolerance = convergence_tolerance
        self.verbose = verbose
        
        if random_seed is not None:
            np.random.seed(random_seed)
        
        # Statistics
        self._call_count = 0
        self._total_optimization_time = 0.0
    
    @abstractmethod
    def energy(self, configuration: np.ndarray) -> float:
        """
        Calculate the energy of a configuration.
        
        Lower energy = better configuration.
        
        Args:
            configuration: Current spin configuration (array of +1/-1)
            
        Returns:
            Energy value (float)
        """
        pass
    
    @abstractmethod
    def propose_neighbor(self, configuration: np.ndarray) -> np.ndarray:
        """
        Generate a neighboring configuration.
        
        A neighbor should be "close" to the current configuration
        in the search space (e.g., flip one spin).
        
        Args:
            configuration: Current configuration
            
        Returns:
            New configuration (neighbor)
        """
        pass
    
    def acceptance_probability(
        self,
        current_energy: float,
        proposed_energy: float,
        temperature: float,
    ) -> float:
        """
        Calculate Metropolis acceptance probability.
        
        This is the "quantum tunneling" mechanism:
        - Always accept if proposed_energy < current_energy
        - Accept with probability exp(-(E_new - E_current) / T) otherwise
        
        Higher temperature = more likely to accept "bad" moves (exploration)
        Lower temperature = less likely to accept "bad" moves (exploitation)
        
        Args:
            current_energy: Energy of current configuration
            proposed_energy: Energy of proposed configuration
            temperature: Current temperature
            
        Returns:
            Probability of accepting the proposed configuration (0.0 to 1.0)
        """
        if proposed_energy < current_energy:
            return 1.0
        
        # Avoid division by zero
        if temperature < 1e-10:
            return 0.0
        
        # Metropolis criterion
        delta_e = proposed_energy - current_energy
        return np.exp(-delta_e / temperature)
    
    def check_convergence(
        self,
        history: List[float],
        window: int,
        tolerance: float,
    ) -> bool:
        """
        Check if optimization has converged.
        
        Convergence is detected when the energy hasn't changed
        significantly over the last 'window' iterations.
        
        Args:
            history: List of energies over time
            window: Number of iterations to check
            tolerance: Maximum allowed energy change
            
        Returns:
            True if converged, False otherwise
        """
        if len(history) < window:
            return False
        
        recent = history[-window:]
        max_change = max(recent) - min(recent)
        
        return max_change < tolerance
    
    def optimize(
        self,
        initial_config: Optional[np.ndarray] = None,
        n_spins: Optional[int] = None,
        timeout_ms: Optional[int] = None,
    ) -> OptimizationResult:
        """
        Run simulated annealing optimization.
        
        This is the main optimization loop implementing the
        simulated annealing algorithm.
        
        Args:
            initial_config: Starting configuration (random if None)
            n_spins: Number of spins (required if initial_config is None)
            timeout_ms: Maximum time in milliseconds (None = no limit)
            
        Returns:
            OptimizationResult with final configuration and statistics
            
        Raises:
            ValueError: If neither initial_config nor n_spins is provided
        """
        start_time = time.time()
        self._call_count += 1
        
        # Initialize configuration
        if initial_config is None:
            if n_spins is None:
                raise ValueError("Must provide either initial_config or n_spins")
            config = np.random.choice([-1, 1], size=n_spins)
        else:
            config = initial_config.copy()
            n_spins = len(config)
        
        # Track progress
        current_energy = self.energy(config)
        best_config = config.copy()
        best_energy = current_energy
        history = [current_energy]
        
        # Annealing parameters
        temperature = self.T0
        iterations_without_improvement = 0
        status = ConvergenceStatus.MAX_ITERATIONS
        
        if self.verbose:
            print(f"Starting optimization: n_spins={n_spins}, T0={self.T0}")
            print(f"Initial energy: {current_energy:.6f}")
        
        for iteration in range(self.max_iter):
            # Check timeout
            if timeout_ms is not None:
                elapsed_ms = (time.time() - start_time) * 1000
                if elapsed_ms >= timeout_ms:
                    status = ConvergenceStatus.TIMEOUT
                    if self.verbose:
                        print(f"Timeout after {iteration} iterations")
                    break
            
            # Propose new configuration
            new_config = self.propose_neighbor(config)
            new_energy = self.energy(new_config)
            
            # Metropolis criterion
            if np.random.random() < self.acceptance_probability(
                current_energy, new_energy, temperature
            ):
                config = new_config
                current_energy = new_energy
                
                # Track best
                if current_energy < best_energy:
                    best_energy = current_energy
                    best_config = config.copy()
                    iterations_without_improvement = 0
                    
                    if self.verbose and iteration % 100 == 0:
                        print(f"Iter {iteration}: New best E={best_energy:.6f}, T={temperature:.6f}")
                else:
                    iterations_without_improvement += 1
            else:
                iterations_without_improvement += 1
            
            history.append(best_energy)
            
            # Check convergence
            if self.check_convergence(history, self.convergence_window, self.convergence_tolerance):
                status = ConvergenceStatus.CONVERGED
                if self.verbose:
                    print(f"Converged after {iteration} iterations")
                break
            
            # Adaptive reheat if stuck
            if iterations_without_improvement >= self.reheat_threshold:
                temperature = min(self.T0 * 0.5, temperature * 2)
                iterations_without_improvement = 0
                if self.verbose:
                    print(f"Reheating at iteration {iteration}, T={temperature:.6f}")
            
            # Cool down
            temperature = max(self.T_min, temperature * self.alpha)
        
        # Check if stalled (no improvement in final iterations)
        if status == ConvergenceStatus.MAX_ITERATIONS and len(history) > self.convergence_window:
            recent_improvement = history[-self.convergence_window] - history[-1]
            if recent_improvement < self.convergence_tolerance:
                status = ConvergenceStatus.STALLED
        
        elapsed_time = time.time() - start_time
        self._total_optimization_time += elapsed_time
        
        if self.verbose:
            print(f"Optimization complete: status={status.value}, "
                  f"iterations={iteration + 1}, final_energy={best_energy:.6f}, "
                  f"time={elapsed_time:.3f}s")
        
        return OptimizationResult(
            configuration=best_config,
            energy=best_energy,
            iterations=iteration + 1,
            convergence_history=history,
            status=status,
            metadata={
                'final_temperature': float(temperature),
                'elapsed_time_ms': elapsed_time * 1000,
                'improvement': float(history[0] - best_energy),
                'reheats': int((self.T0 - temperature) / self.T0),
            }
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get optimizer usage statistics."""
        return {
            'call_count': self._call_count,
            'total_optimization_time': self._total_optimization_time,
            'avg_time_per_call': (
                self._total_optimization_time / self._call_count
                if self._call_count > 0 else 0
            ),
        }


class SimulatedAnnealingOptimizer(QuantumOptimizer):
    """
    General-purpose simulated annealing optimizer.
    
    This is a concrete implementation that accepts energy and neighbor
    functions as callables, making it easy to use without subclassing.
    
    Example:
        def energy_fn(config):
            return np.sum(config ** 2)
        
        def neighbor_fn(config):
            neighbor = config.copy()
            idx = np.random.randint(len(config))
            neighbor[idx] *= -1
            return neighbor
        
        optimizer = SimulatedAnnealingOptimizer()
        result = optimizer.optimize_with_functions(
            energy_fn=energy_fn,
            neighbor_fn=neighbor_fn,
            n_spins=10,
        )
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._energy_fn: Optional[Callable[[np.ndarray], float]] = None
        self._neighbor_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None
    
    def set_functions(
        self,
        energy_fn: Callable[[np.ndarray], float],
        neighbor_fn: Callable[[np.ndarray], np.ndarray],
    ):
        """Set energy and neighbor functions."""
        self._energy_fn = energy_fn
        self._neighbor_fn = neighbor_fn
    
    def energy(self, configuration: np.ndarray) -> float:
        """Delegate to user-provided function."""
        if self._energy_fn is None:
            raise RuntimeError("Energy function not set. Call set_functions() first.")
        return self._energy_fn(configuration)
    
    def propose_neighbor(self, configuration: np.ndarray) -> np.ndarray:
        """Delegate to user-provided function."""
        if self._neighbor_fn is None:
            raise RuntimeError("Neighbor function not set. Call set_functions() first.")
        return self._neighbor_fn(configuration)
    
    def optimize_with_functions(
        self,
        energy_fn: Callable[[np.ndarray], float],
        neighbor_fn: Callable[[np.ndarray], np.ndarray],
        n_spins: int,
        **kwargs,
    ) -> OptimizationResult:
        """
        Optimize using provided functions.
        
        Convenience method that sets functions and runs optimization in one call.
        
        Args:
            energy_fn: Energy function
            neighbor_fn: Neighbor proposal function
            n_spins: Number of spins
            **kwargs: Additional arguments passed to optimize()
            
        Returns:
            OptimizationResult
        """
        self.set_functions(energy_fn, neighbor_fn)
        return self.optimize(n_spins=n_spins, **kwargs)
