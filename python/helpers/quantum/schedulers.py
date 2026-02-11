"""
Temperature Schedulers for Simulated Annealing.

Controls how the temperature decreases over time,
affecting the exploration vs exploitation tradeoff.
"""

import numpy as np
from typing import Optional, List
from abc import ABC, abstractmethod


class TemperatureScheduler(ABC):
    """
    Abstract base class for temperature scheduling.
    
    Temperature controls the probability of accepting
    "bad" moves (moves that increase energy).
    
    High temperature -> More exploration (accept bad moves)
    Low temperature -> More exploitation (only accept good moves)
    """
    
    def __init__(self, initial_temperature: float = 1.0):
        self.T0 = initial_temperature
        self.current = initial_temperature
        self.iteration = 0
    
    @abstractmethod
    def next_temperature(self) -> float:
        """Get next temperature value."""
        pass
    
    def reset(self):
        """Reset to initial state."""
        self.current = self.T0
        self.iteration = 0


class ExponentialScheduler(TemperatureScheduler):
    """
    Exponential cooling schedule.
    
    T_{k+1} = alpha * T_k
    
    where alpha < 1.0 (typically 0.95-0.995)
    
    This is the standard cooling schedule for simulated annealing.
    """
    
    def __init__(self, initial_temperature: float = 1.0, cooling_rate: float = 0.995):
        super().__init__(initial_temperature)
        self.alpha = cooling_rate
    
    def next_temperature(self) -> float:
        """Apply exponential cooling."""
        self.current *= self.alpha
        self.iteration += 1
        return self.current


class LogarithmicScheduler(TemperatureScheduler):
    """
    Logarithmic cooling schedule (slow cooling).
    
    T_k = T0 / log(1 + k)
    
    This schedule cools very slowly and is theoretically
    guaranteed to find the global optimum (but slowly).
    """
    
    def __init__(self, initial_temperature: float = 1.0, offset: float = 1.0):
        super().__init__(initial_temperature)
        self.offset = offset
    
    def next_temperature(self) -> float:
        """Apply logarithmic cooling."""
        self.iteration += 1
        self.current = self.T0 / np.log(self.offset + self.iteration)
        return self.current


class LinearScheduler(TemperatureScheduler):
    """
    Linear cooling schedule.
    
    T_k = T0 - k * delta
    
    Simple linear decrease to minimum temperature.
    """
    
    def __init__(
        self,
        initial_temperature: float = 1.0,
        min_temperature: float = 0.001,
        max_iterations: int = 10000,
    ):
        super().__init__(initial_temperature)
        self.T_min = min_temperature
        self.max_iter = max_iterations
        self.delta = (initial_temperature - min_temperature) / max_iterations
    
    def next_temperature(self) -> float:
        """Apply linear cooling."""
        self.iteration += 1
        self.current = max(self.T_min, self.T0 - self.iteration * self.delta)
        return self.current


class AdaptiveScheduler(TemperatureScheduler):
    """
    Adaptive cooling schedule based on optimization progress.
    
    Cools faster when making good progress,
    reheats when stuck in local minima.
    """
    
    def __init__(
        self,
        initial_temperature: float = 1.0,
        cooling_rate: float = 0.995,
        reheat_threshold: int = 100,
        reheat_factor: float = 2.0,
        window_size: int = 50,
    ):
        super().__init__(initial_temperature)
        self.alpha = cooling_rate
        self.reheat_threshold = reheat_threshold
        self.reheat_factor = reheat_factor
        self.window_size = window_size
        
        self.energy_history: List[float] = []
        self.iterations_without_improvement = 0
    
    def next_temperature(self, current_energy: Optional[float] = None) -> float:
        """
        Apply adaptive cooling with reheat capability.
        
        Args:
            current_energy: Current energy (for tracking progress)
        """
        self.iteration += 1
        
        if current_energy is not None:
            self.energy_history.append(current_energy)
            
            # Check for improvement
            if len(self.energy_history) >= 2:
                if current_energy >= self.energy_history[-2]:
                    self.iterations_without_improvement += 1
                else:
                    self.iterations_without_improvement = 0
            
            # Reheat if stuck
            if self.iterations_without_improvement >= self.reheat_threshold:
                self.current = min(self.T0, self.current * self.reheat_factor)
                self.iterations_without_improvement = 0
                return self.current
        
        # Normal cooling
        self.current *= self.alpha
        return self.current
