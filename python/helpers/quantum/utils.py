"""
Utility Functions for Quantum Optimization.
"""

import numpy as np
from typing import Dict, Any, Tuple, Optional


def normalize_matrix(matrix: np.ndarray, method: str = "max") -> np.ndarray:
    """
    Normalize a matrix.
    
    Args:
        matrix: Input matrix
        method: Normalization method ("max", "sum", "std")
        
    Returns:
        Normalized matrix
    """
    if method == "max":
        max_val = np.max(np.abs(matrix))
        if max_val > 0:
            return matrix / max_val
    elif method == "sum":
        sum_val = np.sum(np.abs(matrix))
        if sum_val > 0:
            return matrix / sum_val
    elif method == "std":
        std_val = np.std(matrix)
        if std_val > 0:
            return (matrix - np.mean(matrix)) / std_val
    
    return matrix


def validate_spins(spins: np.ndarray, tolerance: float = 1e-6) -> bool:
    """
    Validate that array contains only +1 and -1 values.
    
    Args:
        spins: Array to validate
        tolerance: Tolerance for floating point comparison
        
    Returns:
        True if valid, False otherwise
    """
    unique = np.unique(spins)
    for val in unique:
        if not (np.abs(val - 1) < tolerance or np.abs(val + 1) < tolerance):
            return False
    return True


def calculate_statistics(energies: list) -> Dict[str, float]:
    """
    Calculate statistics from energy history.
    
    Args:
        energies: List of energy values
        
    Returns:
        Dictionary with statistics
    """
    if not energies:
        return {}
    
    arr = np.array(energies)
    return {
        'initial': float(arr[0]),
        'final': float(arr[-1]),
        'min': float(np.min(arr)),
        'max': float(np.max(arr)),
        'mean': float(np.mean(arr)),
        'std': float(np.std(arr)),
        'improvement': float(arr[0] - arr[-1]),
        'improvement_pct': float((arr[0] - arr[-1]) / abs(arr[0]) * 100) if arr[0] != 0 else 0,
    }


def brute_force_optimize(energy_fn, n_spins: int) -> Tuple[np.ndarray, float]:
    """
    Brute force optimization for small problems.
    
    Args:
        energy_fn: Energy function
        n_spins: Number of spins (keep small, e.g., <15)
        
    Returns:
        Tuple of (best_configuration, best_energy)
    """
    best_energy = float('inf')
    best_config = None
    
    # Iterate over all 2^n configurations
    for i in range(2 ** n_spins):
        config = np.array([1 if (i >> j) & 1 else -1 for j in range(n_spins)])
        energy = energy_fn(config)
        
        if energy < best_energy:
            best_energy = energy
            best_config = config
    
    return best_config, best_energy


def generate_random_spins(n_spins: int, seed: Optional[int] = None) -> np.ndarray:
    """Generate random spin configuration."""
    if seed is not None:
        np.random.seed(seed)
    return np.random.choice([-1, 1], size=n_spins)


def flip_spin(spins: np.ndarray, index: int) -> np.ndarray:
    """Create copy with spin at index flipped."""
    new_spins = spins.copy()
    new_spins[index] *= -1
    return new_spins


def count_violations(spins: np.ndarray, constraints: list) -> int:
    """Count number of violated constraints."""
    violations = 0
    for constraint in constraints:
        if hasattr(constraint, 'is_satisfied'):
            if not constraint.is_satisfied(spins):
                violations += 1
    return violations
