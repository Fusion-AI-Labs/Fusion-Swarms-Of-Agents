"""
Quantum-Inspired Optimization Module for Fusion Swarms.

This module provides quantum-inspired algorithms (simulated annealing)
for solving combinatorial optimization problems in the Fusion Swarms
ecosystem.

The algorithms are based on the Ising model and simulated annealing,
which allows escaping local optima through "quantum tunneling" effects
(simulated by thermal fluctuations).

Key Components:
    - QuantumOptimizer: Base class for all optimizers
    - IsingHamiltonian: Energy function builders
    - SimulatedAnnealing: Core optimization algorithm
    - RustClient: Interface to high-performance Rust service

Usage:
    from python.helpers.quantum import QuantumOptimizer, IsingHamiltonian
    
    optimizer = QuantumOptimizer(
        initial_temperature=1.0,
        cooling_rate=0.995,
        max_iterations=1000
    )
    
    result = optimizer.optimize(initial_config=spins)

Feature Flags:
    QUANTUM_OPTIMIZER_ENABLED: Enable quantum optimization (default: false)
    QUANTUM_USE_RUST_SERVICE: Use Rust microservice vs Python (default: auto)
    QUANTUM_FALLBACK_PYTHON: Fallback to Python if Rust fails (default: true)

Author: Fusion Swarms Agent Team
Date: 2026-02-10
Version: 1.0.0
"""

from typing import Optional
import os

# Version info
__version__ = "1.0.0"
__author__ = "Fusion Swarms Agent Team"

# Feature flags
QUANTUM_OPTIMIZER_ENABLED = os.getenv('QUANTUM_OPTIMIZER_ENABLED', 'false').lower() == 'true'
QUANTUM_USE_RUST_SERVICE = os.getenv('QUANTUM_USE_RUST_SERVICE', 'auto').lower()
QUANTUM_FALLBACK_PYTHON = os.getenv('QUANTUM_FALLBACK_PYTHON', 'true').lower() == 'true'
QUANTUM_RUST_SERVICE_URL = os.getenv('QUANTUM_RUST_SERVICE_URL', 'http://localhost:8081')

# Import base classes
try:
    from .base_optimizer import (
        OptimizationResult,
        QuantumOptimizer,
        SimulatedAnnealingOptimizer,
    )
    from .energy_functions import (
        IsingHamiltonian,
        TaskWorkerHamiltonian,
        ModelSelectionHamiltonian,
        AgentTaskHamiltonian,
    )
    from .schedulers import (
        TemperatureScheduler,
        ExponentialScheduler,
        AdaptiveScheduler,
    )
    from .constraints import (
        Constraint,
        HardConstraint,
        SoftConstraint,
        OneHotConstraint,
    )
    from .rust_client import QuantumRustClient
    from .utils import (
        normalize_matrix,
        validate_spins,
        calculate_statistics,
    )
    
    __all__ = [
        # Version
        '__version__',
        '__author__',
        
        # Feature flags
        'QUANTUM_OPTIMIZER_ENABLED',
        'QUANTUM_USE_RUST_SERVICE',
        'QUANTUM_FALLBACK_PYTHON',
        'QUANTUM_RUST_SERVICE_URL',
        
        # Base classes
        'OptimizationResult',
        'QuantumOptimizer',
        'SimulatedAnnealingOptimizer',
        
        # Hamiltonians
        'IsingHamiltonian',
        'TaskWorkerHamiltonian',
        'ModelSelectionHamiltonian',
        'AgentTaskHamiltonian',
        
        # Schedulers
        'TemperatureScheduler',
        'ExponentialScheduler',
        'AdaptiveScheduler',
        
        # Constraints
        'Constraint',
        'HardConstraint',
        'SoftConstraint',
        'OneHotConstraint',
        
        # Client
        'QuantumRustClient',
        
        # Utils
        'normalize_matrix',
        'validate_spins',
        'calculate_statistics',
    ]
    
except ImportError as e:
    # Graceful degradation if imports fail
    import warnings
    warnings.warn(f"Quantum optimizer imports incomplete: {e}. Some features unavailable.")
    __all__ = ['__version__', '__author__']


def is_enabled() -> bool:
    """Check if quantum optimizer is enabled."""
    return QUANTUM_OPTIMIZER_ENABLED


def get_rust_client(timeout_ms: int = 100) -> Optional['QuantumRustClient']:
    """
    Get Rust service client if available.
    
    Returns None if:
    - Rust service is disabled
    - Service is unreachable
    - QUANTUM_USE_RUST_SERVICE is 'false'
    """
    if QUANTUM_USE_RUST_SERVICE == 'false':
        return None
    
    try:
        from .rust_client import QuantumRustClient
        client = QuantumRustClient(timeout_ms=timeout_ms)
        if client.is_healthy():
            return client
    except Exception:
        pass
    
    return None


def get_optimizer(prefer_rust: bool = True) -> 'QuantumOptimizer':
    """
    Get the best available optimizer.
    
    Priority:
    1. Rust service (if available and prefer_rust=True)
    2. Python implementation (fallback)
    
    Args:
        prefer_rust: Whether to prefer Rust service over Python
        
    Returns:
        QuantumOptimizer instance
    """
    if prefer_rust and QUANTUM_USE_RUST_SERVICE != 'false':
        rust_client = get_rust_client()
        if rust_client is not None:
            return rust_client
    
    # Fallback to Python
    from .base_optimizer import SimulatedAnnealingOptimizer
    return SimulatedAnnealingOptimizer()
