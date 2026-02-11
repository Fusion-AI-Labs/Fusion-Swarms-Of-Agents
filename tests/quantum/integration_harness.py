"""
Integration test harness for quantum optimizer.

Provides synthetic problem generation, benchmarking, and comparison
against baseline algorithms.
"""

import numpy as np
import time
from typing import Callable, Dict, List, Tuple
from dataclasses import dataclass
from python.helpers.quantum.base_optimizer import QuantumOptimizer, OptimizationResult
from python.helpers.quantum.utils import brute_force_optimize


@dataclass
class BenchmarkResult:
    """Result of a benchmark run."""
    problem_name: str
    n_spins: int
    quantum_result: OptimizationResult
    quantum_time_ms: float
    baseline_result: Optional[OptimizationResult] = None
    baseline_time_ms: Optional[float] = None
    brute_force_energy: Optional[float] = None
    
    @property
    def speedup(self) -> float:
        """Calculate speedup vs baseline."""
        if self.baseline_time_ms is None or self.baseline_time_ms == 0:
            return 1.0
        return self.baseline_time_ms / self.quantum_time_ms
    
    @property
    def optimality_gap(self) -> float:
        """Calculate gap from optimal (if brute force available)."""
        if self.brute_force_energy is None:
            return 0.0
        return self.quantum_result.energy - self.brute_force_energy
    
    def report(self) -> str:
        """Generate human-readable report."""
        lines = [
            f"Benchmark: {self.problem_name}",
            f"  Spins: {self.n_spins}",
            f"  Quantum: E={self.quantum_result.energy:.4f}, T={self.quantum_time_ms:.2f}ms",
        ]
        
        if self.baseline_time_ms:
            lines.append(f"  Baseline: T={self.baseline_time_ms:.2f}ms, Speedup={self.speedup:.2f}x")
        
        if self.brute_force_energy is not None:
            lines.append(f"  Optimal: E={self.brute_force_energy:.4f}, Gap={self.optimality_gap:.4f}")
        
        return "\n".join(lines)


class IntegrationHarness:
    """
    Test harness for quantum optimizer integration testing.
    
    Provides:
    - Synthetic problem generation
    - Baseline algorithm comparison
    - Performance benchmarking
    - Result validation
    """
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: List[BenchmarkResult] = []
    
    def generate_random_ising(
        self,
        n_spins: int,
        seed: Optional[int] = None,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate random Ising model.
        
        Returns:
            Tuple of (h_field, J_coupling)
        """
        if seed is not None:
            np.random.seed(seed)
        
        h = np.random.uniform(-1, 1, size=n_spins)
        
        # Random symmetric coupling matrix
        J = np.random.uniform(-1, 1, size=(n_spins, n_spins))
        J = (J + J.T) / 2  # Symmetrize
        np.fill_diagonal(J, 0)  # No self-coupling
        
        return h, J
    
    def generate_ferromagnetic_chain(
        self,
        n_spins: int,
        coupling: float = 1.0,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate ferromagnetic chain.
        
        All spins want to align in same direction.
        
        Returns:
            Tuple of (h_field, J_coupling)
        """
        h = np.zeros(n_spins)
        
        J = np.zeros((n_spins, n_spins))
        for i in range(n_spins - 1):
            J[i, i + 1] = coupling
            J[i + 1, i] = coupling
        
        return h, J
    
    def generate_antiferromagnetic_chain(
        self,
        n_spins: int,
        coupling: float = 1.0,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate antiferromagnetic chain.
        
        Adjacent spins want to be opposite.
        
        Returns:
            Tuple of (h_field, J_coupling)
        """
        h = np.zeros(n_spins)
        
        J = np.zeros((n_spins, n_spins))
        for i in range(n_spins - 1):
            J[i, i + 1] = -coupling  # Negative = antiferromagnetic
            J[i + 1, i] = -coupling
        
        return h, J
    
    def run_benchmark(
        self,
        problem_name: str,
        h: np.ndarray,
        J: np.ndarray,
        optimizer: QuantumOptimizer,
        n_runs: int = 5,
        compare_brute_force: bool = False,
    ) -> BenchmarkResult:
        """
        Run benchmark on a problem.
        
        Args:
            problem_name: Name of the problem
            h: External field
            J: Coupling matrix
            optimizer: Optimizer to benchmark
            n_runs: Number of runs for averaging
            compare_brute_force: Whether to compare with brute force
            
        Returns:
            BenchmarkResult
        """
        n_spins = len(h)
        
        # Create energy function
        def energy_fn(spins):
            field_energy = np.sum(h * spins)
            coupling_energy = -0.5 * spins @ J @ spins
            return field_energy + coupling_energy
        
        # Run quantum optimizer multiple times
        best_result = None
        best_energy = float('inf')
        total_time = 0.0
        
        for run in range(n_runs):
            start = time.time()
            
            # Set up optimizer functions
            if isinstance(optimizer, type):
                # If class passed, instantiate
                opt = optimizer(verbose=False)
            else:
                opt = optimizer
            
            def neighbor_fn(spins):
                idx = np.random.randint(len(spins))
                neighbor = spins.copy()
                neighbor[idx] *= -1
                return neighbor
            
            result = opt.optimize_with_functions(
                energy_fn=energy_fn,
                neighbor_fn=neighbor_fn,
                n_spins=n_spins,
            )
            
            elapsed = (time.time() - start) * 1000  # Convert to ms
            total_time += elapsed
            
            if result.energy < best_energy:
                best_energy = result.energy
                best_result = result
        
        avg_time = total_time / n_runs
        
        # Brute force for small problems
        brute_energy = None
        if compare_brute_force and n_spins <= 15:
            _, brute_energy = brute_force_optimize(energy_fn, n_spins)
        
        benchmark = BenchmarkResult(
            problem_name=problem_name,
            n_spins=n_spins,
            quantum_result=best_result,
            quantum_time_ms=avg_time,
            brute_force_energy=brute_energy,
        )
        
        self.results.append(benchmark)
        
        if self.verbose:
            print(benchmark.report())
            print()
        
        return benchmark
    
    def run_full_benchmark_suite(
        self,
        optimizer_class: type,
        sizes: List[int] = [5, 10, 15, 20, 50],
    ) -> Dict[str, List[BenchmarkResult]]:
        """
        Run comprehensive benchmark suite.
        
        Args:
            optimizer_class: Optimizer class to benchmark
            sizes: Problem sizes to test
            
        Returns:
            Dictionary of problem type -> list of results
        """
        all_results = {
            "random": [],
            "ferromagnetic": [],
            "antiferromagnetic": [],
        }
        
        for n in sizes:
            if self.verbose:
                print(f"\n{'='*60}")
                print(f"Size: {n} spins")
                print('='*60)
            
            # Random problem
            h, J = self.generate_random_ising(n, seed=42)
            result = self.run_benchmark(
                f"random_{n}",
                h, J,
                optimizer_class,
                n_runs=3,
                compare_brute_force=(n <= 15),
            )
            all_results["random"].append(result)
            
            # Ferromagnetic chain
            h, J = self.generate_ferromagnetic_chain(n)
            result = self.run_benchmark(
                f"ferro_{n}",
                h, J,
                optimizer_class,
                n_runs=3,
                compare_brute_force=(n <= 15),
            )
            all_results["ferromagnetic"].append(result)
            
            # Antiferromagnetic chain
            h, J = self.generate_antiferromagnetic_chain(n)
            result = self.run_benchmark(
                f"antiferro_{n}",
                h, J,
                optimizer_class,
                n_runs=3,
                compare_brute_force=(n <= 15),
            )
            all_results["antiferromagnetic"].append(result)
        
        return all_results
    
    def generate_report(self) -> str:
        """Generate comprehensive benchmark report."""
        lines = [
            "Quantum Optimizer Benchmark Report",
            "=" * 60,
            "",
        ]
        
        for result in self.results:
            lines.append(result.report())
            lines.append("")
        
        # Summary statistics
        if self.results:
            lines.append("\n" + "=" * 60)
            lines.append("Summary Statistics")
            lines.append("=" * 60)
            
            times = [r.quantum_time_ms for r in self.results]
            lines.append(f"Mean time: {np.mean(times):.2f}ms")
            lines.append(f"Max time: {np.max(times):.2f}ms")
            lines.append(f"Min time: {np.min(times):.2f}ms")
            
            # Optimality for small problems
            gaps = [r.optimality_gap for r in self.results if r.brute_force_energy is not None]
            if gaps:
                lines.append(f"Mean optimality gap: {np.mean(gaps):.4f}")
        
        return "\n".join(lines)


def main():
    """Run benchmark suite."""
    from python.helpers.quantum.base_optimizer import SimulatedAnnealingOptimizer
    
    print("Quantum Optimizer Integration Harness")
    print("=" * 60)
    print()
    
    harness = IntegrationHarness(verbose=True)
    
    # Run benchmark suite
    results = harness.run_full_benchmark_suite(
        SimulatedAnnealingOptimizer,
        sizes=[5, 10, 15, 20],
    )
    
    # Generate final report
    print("\n" + "=" * 60)
    print(harness.generate_report())


if __name__ == "__main__":
    main()
