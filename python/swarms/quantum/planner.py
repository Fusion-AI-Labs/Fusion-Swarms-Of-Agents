"""
Quantum-Enhanced Swarm Planner.

Integrates quantum-inspired optimization into the swarm planning process,
using either local Python implementation or high-performance Rust service.
"""

import os
import time
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import numpy as np

# Import existing swarm models
try:
    from python.swarms.models import SwarmStep, WorkerType, SwarmPlan
    from python.swarms.planner import SwarmPlanner
except ImportError:
    # Fallback for testing
    SwarmStep = Any
    WorkerType = Any
    SwarmPlan = Any
    SwarmPlanner = object

# Import quantum optimizer
from python.helpers.quantum import (
    QuantumOptimizer,
    SimulatedAnnealingOptimizer,
    get_optimizer,
    get_rust_client,
    QUANTUM_OPTIMIZER_ENABLED,
)
from python.helpers.quantum.energy_functions import TaskWorkerHamiltonian

logger = logging.getLogger(__name__)


@dataclass
class QuantumPlannerConfig:
    """Configuration for quantum swarm planner."""
    
    # Optimization parameters
    iterations: int = 1000
    temperature: float = 1.0
    cooling_rate: float = 0.995
    timeout_ms: int = 500
    
    # Feature flags
    use_rust_service: bool = True
    fallback_to_python: bool = True
    use_quantum: bool = True
    
    # A/B testing
    quantum_probability: float = 0.1  # 10% of requests
    
    # Logging
    verbose: bool = False


class QuantumSwarmPlanner:
    """
    Quantum-enhanced swarm task planner.
    
    Uses quantum-inspired optimization (simulated annealing) to find
    globally optimal task-to-worker assignments, considering:
    - Worker capabilities
    - Task requirements
    - Task dependencies
    - Cost constraints
    - Load balancing
    
    Can use either:
    1. High-performance Rust service (default, fast)
    2. Python implementation (fallback, no network)
    
    Example:
        planner = QuantumSwarmPlanner()
        
        plan = planner.create_plan(
            task_description="Deploy microservices",
            priority="high",
        )
        
        # Optimize worker assignments
        assignments = planner.optimize_workers(plan.steps)
    """
    
    def __init__(self, config: Optional[QuantumPlannerConfig] = None):
        """
        Initialize quantum swarm planner.
        
        Args:
            config: Planner configuration
        """
        self.config = config or QuantumPlannerConfig()
        self._optimizer: Optional[QuantumOptimizer] = None
        self._rust_client = None
        
        # Statistics
        self._quantum_calls = 0
        self._fallback_calls = 0
        self._total_planning_time = 0.0
    
    def _get_optimizer(self) -> QuantumOptimizer:
        """Get or create optimizer instance."""
        if self._optimizer is None:
            if self.config.use_rust_service:
                self._rust_client = get_rust_client(timeout_ms=self.config.timeout_ms)
                if self._rust_client is not None:
                    return self._rust_client
            
            # Fallback to Python
            self._optimizer = SimulatedAnnealingOptimizer(
                initial_temperature=self.config.temperature,
                cooling_rate=self.config.cooling_rate,
                max_iterations=self.config.iterations,
                verbose=self.config.verbose,
            )
        
        return self._optimizer
    
    def should_use_quantum(self, force: bool = False) -> bool:
        """
        Determine if quantum optimization should be used.
        
        Checks:
        1. Global feature flag
        2. Config setting
        3. A/B test probability
        
        Args:
            force: Override probability check
            
        Returns:
            True if quantum should be used
        """
        if not QUANTUM_OPTIMIZER_ENABLED:
            return False
        
        if not self.config.use_quantum:
            return False
        
        if force:
            return True
        
        # A/B test: use quantum with configured probability
        return np.random.random() < self.config.quantum_probability
    
    def build_optimization_problem(
        self,
        tasks: List[SwarmStep],
        workers: List[WorkerType],
    ) -> Dict[str, Any]:
        """
        Build optimization problem from tasks and workers.
        
        Args:
            tasks: List of tasks to assign
            workers: List of available workers
            
        Returns:
            Problem specification dictionary
        """
        # Extract task requirements
        task_requirements = []
        for task in tasks:
            task_requirements.append({
                'quality': getattr(task, 'quality_required', 0.5),
                'speed': getattr(task, 'speed_required', 0.5),
                'complexity': getattr(task, 'complexity', 0.5),
            })
        
        # Extract worker capabilities
        worker_capabilities = []
        for worker in workers:
            worker_capabilities.append({
                'quality': getattr(worker, 'quality_score', 0.5),
                'speed': getattr(worker, 'speed_score', 0.5),
                'capacity': getattr(worker, 'capacity', 1.0),
            })
        
        # Extract dependencies
        task_dependencies = {}
        for i, task in enumerate(tasks):
            deps = getattr(task, 'dependencies', [])
            if deps:
                task_dependencies[i] = deps
        
        # Extract costs
        worker_costs = [
            getattr(worker, 'cost_per_task', 1.0)
            for worker in workers
        ]
        
        return {
            'n_tasks': len(tasks),
            'n_workers': len(workers),
            'task_requirements': task_requirements,
            'worker_capabilities': worker_capabilities,
            'task_dependencies': task_dependencies,
            'worker_costs': worker_costs,
        }
    
    def optimize_workers(
        self,
        tasks: List[SwarmStep],
        workers: List[WorkerType],
        force_quantum: bool = False,
    ) -> Dict[int, WorkerType]:
        """
        Optimize task-to-worker assignments.
        
        Args:
            tasks: Tasks to assign
            workers: Available workers
            force_quantum: Force use of quantum optimization
            
        Returns:
            Dictionary mapping task index to assigned worker
        """
        start_time = time.time()
        
        # Check if we should use quantum
        if not self.should_use_quantum(force=force_quantum):
            logger.debug("Using classical assignment (quantum disabled)")
            return self._classical_assignment(tasks, workers)
        
        self._quantum_calls += 1
        
        try:
            # Try quantum optimization
            optimizer = self._get_optimizer()
            
            # Build problem
            problem = self.build_optimization_problem(tasks, workers)
            
            # Create Hamiltonian
            hamiltonian = TaskWorkerHamiltonian(
                n_tasks=problem['n_tasks'],
                n_workers=problem['n_workers'],
                task_requirements=problem['task_requirements'],
                worker_capabilities=problem['worker_capabilities'],
                task_dependencies=problem['task_dependencies'],
                worker_costs=problem['worker_costs'],
            )
            
            # Run optimization
            if self._rust_client is not None and self.config.use_rust_service:
                # Use Rust service
                logger.debug("Using Rust quantum service")
                result = self._optimize_with_rust(problem, tasks, workers)
            else:
                # Use Python implementation
                logger.debug("Using Python quantum optimizer")
                result = self._optimize_with_python(hamiltonian, tasks, workers)
            
            elapsed = time.time() - start_time
            self._total_planning_time += elapsed
            
            logger.info(f"Quantum optimization complete: {len(tasks)} tasks, "
                       f"energy={result.get('energy', 'N/A')}, time={elapsed*1000:.1f}ms")
            
            return result['assignments']
            
        except Exception as e:
            logger.warning(f"Quantum optimization failed: {e}. Using fallback.")
            self._fallback_calls += 1
            
            if self.config.fallback_to_python:
                return self._classical_assignment(tasks, workers)
            else:
                raise
    
    def _optimize_with_rust(
        self,
        problem: Dict[str, Any],
        tasks: List[SwarmStep],
        workers: List[WorkerType],
    ) -> Dict[str, Any]:
        """Optimize using Rust service."""
        try:
            import requests
            
            response = requests.post(
                f"{self._rust_client.base_url}/api/quantum/optimize-tasks",
                json={
                    'problem_type': 'agent_task_assignment',
                    'config': {
                        'iterations': self.config.iterations,
                        'temperature': self.config.temperature,
                        'cooling_rate': self.config.cooling_rate,
                    },
                    'data': problem,
                },
                timeout=self.config.timeout_ms / 1000.0,
            )
            response.raise_for_status()
            result_data = response.json()
            
            # Decode assignments
            assignments = {}
            for task_idx, worker_idx in result_data.get('assignments', {}).items():
                assignments[int(task_idx)] = workers[int(worker_idx)]
            
            return {
                'assignments': assignments,
                'energy': result_data.get('energy'),
                'iterations': result_data.get('iterations_used'),
            }
            
        except Exception as e:
            logger.warning(f"Rust service failed: {e}. Falling back to Python.")
            # Fall through to Python
            raise
    
    def _optimize_with_python(
        self,
        hamiltonian: TaskWorkerHamiltonian,
        tasks: List[SwarmStep],
        workers: List[WorkerType],
    ) -> Dict[str, Any]:
        """Optimize using Python implementation."""
        from python.helpers.quantum.base_optimizer import SimulatedAnnealingOptimizer
        
        optimizer = SimulatedAnnealingOptimizer(
            initial_temperature=self.config.temperature,
            cooling_rate=self.config.cooling_rate,
            max_iterations=self.config.iterations,
            verbose=self.config.verbose,
        )
        
        # Run optimization
        result = optimizer.optimize(
            initial_config=None,
            n_spins=hamiltonian.n_spins,
        )
        
        # Decode solution
        assignment_indices = hamiltonian.decode_solution(result.configuration)
        assignments = {
            task_idx: workers[worker_idx]
            for task_idx, worker_idx in assignment_indices.items()
        }
        
        return {
            'assignments': assignments,
            'energy': result.energy,
            'iterations': result.iterations,
        }
    
    def _classical_assignment(
        self,
        tasks: List[SwarmStep],
        workers: List[WorkerType],
    ) -> Dict[int, WorkerType]:
        """
        Classical greedy assignment (fallback).
        
        Assigns each task to the worker with best capability match.
        """
        assignments = {}
        
        for task_idx, task in enumerate(tasks):
            best_worker = None
            best_score = -float('inf')
            
            for worker in workers:
                # Simple capability matching
                score = self._compute_match_score(task, worker)
                
                if score > best_score:
                    best_score = score
                    best_worker = worker
            
            assignments[task_idx] = best_worker
        
        return assignments
    
    def _compute_match_score(self, task: SwarmStep, worker: WorkerType) -> float:
        """Compute capability match score."""
        task_quality = getattr(task, 'quality_required', 0.5)
        worker_quality = getattr(worker, 'quality_score', 0.5)
        
        # Simple match: closer is better
        quality_match = 1.0 - abs(task_quality - worker_quality)
        
        # Prefer less busy workers
        load_factor = 1.0 / (1 + getattr(worker, 'active_tasks', 0))
        
        return quality_match * 10 + load_factor * 5
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get planner usage statistics."""
        total_calls = self._quantum_calls + self._fallback_calls
        
        return {
            'quantum_calls': self._quantum_calls,
            'fallback_calls': self._fallback_calls,
            'total_calls': total_calls,
            'quantum_ratio': self._quantum_calls / total_calls if total_calls > 0 else 0,
            'total_planning_time': self._total_planning_time,
            'avg_planning_time': (
                self._total_planning_time / total_calls
                if total_calls > 0 else 0
            ),
        }


def get_quantum_planner(
    use_quantum: bool = None,
    use_rust: bool = True,
) -> QuantumSwarmPlanner:
    """
    Factory function to get quantum planner.
    
    Args:
        use_quantum: Override quantum setting (None = use env)
        use_rust: Whether to try Rust service
        
    Returns:
        Configured QuantumSwarmPlanner
    """
    if use_quantum is None:
        use_quantum = QUANTUM_OPTIMIZER_ENABLED
    
    config = QuantumPlannerConfig(
        use_quantum=use_quantum,
        use_rust_service=use_rust,
        quantum_probability=0.1 if use_quantum else 0.0,
    )
    
    return QuantumSwarmPlanner(config)
