"""
Constraint Handling for Quantum Optimization.

Provides mechanisms for enforcing hard and soft constraints
on spin configurations through penalty functions.
"""

import numpy as np
from typing import List, Callable, Optional
from abc import ABC, abstractmethod


class Constraint(ABC):
    """Abstract base class for constraints."""
    
    def __init__(self, penalty_weight: float = 1000.0):
        self.penalty_weight = penalty_weight
    
    @abstractmethod
    def violation(self, spins: np.ndarray) -> float:
        """
        Calculate constraint violation amount.
        
        Returns:
            0.0 if constraint satisfied, positive value otherwise
        """
        pass
    
    def penalty(self, spins: np.ndarray) -> float:
        """Calculate penalty for constraint violation."""
        violation = self.violation(spins)
        return self.penalty_weight * violation ** 2
    
    def is_satisfied(self, spins: np.ndarray, tolerance: float = 1e-6) -> bool:
        """Check if constraint is satisfied within tolerance."""
        return self.violation(spins) < tolerance


class HardConstraint(Constraint):
    """
    Hard constraint that must be satisfied.
    
    Uses very large penalty weight to ensure satisfaction.
    """
    
    def __init__(self, penalty_weight: float = 10000.0):
        super().__init__(penalty_weight)


class SoftConstraint(Constraint):
    """
    Soft constraint that should be satisfied but can be violated.
    
    Uses moderate penalty weight to guide optimization
    without strictly enforcing.
    """
    
    def __init__(self, penalty_weight: float = 10.0):
        super().__init__(penalty_weight)


class OneHotConstraint(HardConstraint):
    """
    One-hot constraint: exactly one spin in group must be +1.
    
    Used for "select exactly one" type decisions.
    """
    
    def __init__(
        self,
        indices: List[int],
        penalty_weight: float = 10000.0,
    ):
        super().__init__(penalty_weight)
        self.indices = indices
    
    def violation(self, spins: np.ndarray) -> float:
        """Calculate deviation from exactly one selection."""
        selected = np.sum(spins[self.indices] > 0)
        return abs(selected - 1)


class AtMostConstraint(HardConstraint):
    """
    At-most constraint: at most k spins can be +1.
    
    Used for capacity limits.
    """
    
    def __init__(
        self,
        indices: List[int],
        max_selected: int,
        penalty_weight: float = 10000.0,
    ):
        super().__init__(penalty_weight)
        self.indices = indices
        self.max_selected = max_selected
    
    def violation(self, spins: np.ndarray) -> float:
        """Calculate excess over limit."""
        selected = np.sum(spins[self.indices] > 0)
        return max(0, selected - self.max_selected)


class AtLeastConstraint(HardConstraint):
    """
    At-least constraint: at least k spins must be +1.
    """
    
    def __init__(
        self,
        indices: List[int],
        min_selected: int,
        penalty_weight: float = 10000.0,
    ):
        super().__init__(penalty_weight)
        self.indices = indices
        self.min_selected = min_selected
    
    def violation(self, spins: np.ndarray) -> float:
        """Calculate deficit below minimum."""
        selected = np.sum(spins[self.indices] > 0)
        return max(0, self.min_selected - selected)


class SumConstraint(SoftConstraint):
    """
    Constraint on sum of spins.
    
    target_value = sum(spins[indices])
    """
    
    def __init__(
        self,
        indices: List[int],
        target_value: float,
        penalty_weight: float = 10.0,
    ):
        super().__init__(penalty_weight)
        self.indices = indices
        self.target = target_value
    
    def violation(self, spins: np.ndarray) -> float:
        """Calculate deviation from target sum."""
        actual = np.sum(spins[self.indices])
        return abs(actual - self.target)


class ConstraintSet:
    """
    Collection of constraints.
    
    Provides convenient way to manage multiple constraints
    and calculate total penalty.
    """
    
    def __init__(self):
        self.constraints: List[Constraint] = []
    
    def add(self, constraint: Constraint):
        """Add a constraint."""
        self.constraints.append(constraint)
    
    def total_penalty(self, spins: np.ndarray) -> float:
        """Calculate total penalty for all constraints."""
        return sum(c.penalty(spins) for c in self.constraints)
    
    def all_satisfied(self, spins: np.ndarray, tolerance: float = 1e-6) -> bool:
        """Check if all hard constraints are satisfied."""
        for constraint in self.constraints:
            if isinstance(constraint, HardConstraint):
                if not constraint.is_satisfied(spins, tolerance):
                    return False
        return True
    
    def get_violations(self, spins: np.ndarray) -> List[tuple]:
        """
        Get list of constraint violations.
        
        Returns:
            List of (constraint_type, violation_amount) tuples
        """
        violations = []
        for constraint in self.constraints:
            v = constraint.violation(spins)
            if v > 1e-10:
                violations.append((type(constraint).__name__, v))
        return violations
