"""
Client for Rust Quantum Optimization Service.

Provides Python interface to the high-performance Rust
quantum optimizer running as a microservice.
"""

import requests
import numpy as np
from typing import Optional, Dict, Any, List
from .base_optimizer import QuantumOptimizer, OptimizationResult, ConvergenceStatus
import logging

logger = logging.getLogger(__name__)


class QuantumRustClient(QuantumOptimizer):
    """
    Client for Rust quantum optimization service.
    
    Makes HTTP calls to the Rust microservice for high-performance
    optimization, with fallback to Python implementation if
    service is unavailable.
    
    The Rust service typically runs on port 8081 (Warp container)
    or port 5678 (dedicated service).
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:8081",
        timeout_ms: int = 100,
        fallback_to_python: bool = True,
        **kwargs,
    ):
        """
        Initialize Rust client.
        
        Args:
            base_url: URL of Rust service
            timeout_ms: Request timeout in milliseconds
            fallback_to_python: Whether to fallback to Python on failure
            **kwargs: Additional args for base optimizer (for fallback)
        """
        super().__init__(**kwargs)
        self.base_url = base_url
        self.timeout = timeout_ms / 1000.0  # Convert to seconds
        self.fallback = fallback_to_python
        self._fallback_optimizer: Optional[QuantumOptimizer] = None
    
    def is_healthy(self) -> bool:
        """Check if Rust service is healthy."""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=0.5,
            )
            return response.status_code == 200
        except Exception as e:
            logger.debug(f"Rust service health check failed: {e}")
            return False
    
    def _get_fallback(self) -> QuantumOptimizer:
        """Get or create fallback Python optimizer."""
        if self._fallback_optimizer is None:
            from .base_optimizer import SimulatedAnnealingOptimizer
            self._fallback_optimizer = SimulatedAnnealingOptimizer(
                initial_temperature=self.T0,
                cooling_rate=self.alpha,
                min_temperature=self.T_min,
                max_iterations=self.max_iter,
            )
        return self._fallback_optimizer
    
    def optimize(
        self,
        problem_type: str = "generic",
        weights: Optional[np.ndarray] = None,
        initial_config: Optional[np.ndarray] = None,
        n_spins: Optional[int] = None,
        **problem_data,
    ) -> OptimizationResult:
        """
        Optimize using Rust service.
        
        Args:
            problem_type: Type of optimization problem
            weights: Weight matrix for Ising model
            initial_config: Initial spin configuration
            n_spins: Number of spins
            **problem_data: Additional problem-specific data
            
        Returns:
            OptimizationResult
        """
        # Build request payload
        payload = {
            "problem_type": problem_type,
            "config": {
                "iterations": self.max_iter,
                "temperature": self.T0,
                "cooling_rate": self.alpha,
            },
            "data": {},
        }
        
        if weights is not None:
            payload["data"]["weights"] = weights.tolist()
        
        if initial_config is not None:
            payload["data"]["initial_spins"] = initial_config.tolist()
        
        if n_spins is not None:
            payload["data"]["n_spins"] = n_spins
        
        # Add problem-specific data
        payload["data"].update(problem_data)
        
        try:
            # Call Rust service
            response = requests.post(
                f"{self.base_url}/api/quantum/optimize",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            result_data = response.json()
            
            # Parse response
            return OptimizationResult(
                configuration=np.array(result_data["spins"]),
                energy=result_data["energy"],
                iterations=result_data["iterations_used"],
                convergence_history=result_data.get("metadata", {}).get("history", []),
                status=ConvergenceStatus.CONVERGED if result_data.get("success") else ConvergenceStatus.ERROR,
                metadata={
                    "computation_time_ms": result_data.get("computation_time_ms"),
                    "source": "rust_service",
                }
            )
            
        except Exception as e:
            logger.warning(f"Rust service call failed: {e}. Fallback to Python.")
            
            if not self.fallback:
                raise
            
            # Fallback to Python implementation
            fallback = self._get_fallback()
            
            # Need to set up energy/neighbor functions for fallback
            if weights is not None:
                # Create simple Ising problem
                def energy_fn(spins):
                    return -0.5 * spins @ weights @ spins
                
                def neighbor_fn(spins):
                    idx = np.random.randint(len(spins))
                    neighbor = spins.copy()
                    neighbor[idx] *= -1
                    return neighbor
                
                return fallback.optimize_with_functions(
                    energy_fn=energy_fn,
                    neighbor_fn=neighbor_fn,
                    n_spins=len(weights),
                )
            else:
                # Generic optimization
                return fallback.optimize(
                    initial_config=initial_config,
                    n_spins=n_spins,
                )
    
    # Abstract methods required by base class (not used when calling Rust)
    def energy(self, configuration: np.ndarray) -> float:
        """Not used - Rust service handles this."""
        raise NotImplementedError("Use optimize() method instead")
    
    def propose_neighbor(self, configuration: np.ndarray) -> np.ndarray:
        """Not used - Rust service handles this."""
        raise NotImplementedError("Use optimize() method instead")
