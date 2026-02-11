"""
Quantum-Enhanced Swarm Orchestration.

Provides quantum-inspired optimization for swarm task planning,
integrating with the high-performance Rust optimization service.
"""

from .planner import QuantumSwarmPlanner, QuantumPlannerConfig

__all__ = [
    'QuantumSwarmPlanner',
    'QuantumPlannerConfig',
]
