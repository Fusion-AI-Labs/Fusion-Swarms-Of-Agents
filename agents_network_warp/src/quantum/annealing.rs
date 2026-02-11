//! Quantum-Inspired Simulated Annealing (Ising Model)
//! 
//! Ported from Python quantum-inspired optimization algorithm.
//! Uses simulated annealing to find ground state (optimal configuration).

use ndarray::{Array1, Array2};
use rand::Rng;
use std::time::Instant;

/// Quantum optimizer configuration
#[derive(Clone, Debug)]
pub struct QuantumOptimizer {
    /// Initial temperature (higher = more exploration)
    pub temperature: f64,
    /// Cooling rate (0.995 = slow cooling, 0.9 = fast)
    pub cooling_rate: f64,
    /// Number of annealing iterations
    pub iterations: usize,
    /// Number of parallel instances (for better solutions)
    pub parallel_instances: usize,
}

impl Default for QuantumOptimizer {
    fn default() -> Self {
        Self {
            temperature: 1.0,
            cooling_rate: 0.995,
            iterations: 1000,
            parallel_instances: 1,
        }
    }
}

impl QuantumOptimizer {
    /// Create new optimizer with default settings
    pub fn new() -> Self {
        Self::default()
    }

    /// Configure for high-quality (slower) optimization
    pub fn high_quality() -> Self {
        Self {
            temperature: 2.0,
            cooling_rate: 0.999,
            iterations: 5000,
            parallel_instances: 8,
        }
    }

    /// Configure for fast (lower quality) optimization
    pub fn fast() -> Self {
        Self {
            temperature: 1.0,
            cooling_rate: 0.99,
            iterations: 500,
            parallel_instances: 1,
        }
    }

    /// Main optimization method
    /// 
    /// # Arguments
    /// * `weights` - Symmetric weight matrix (nodes × nodes)
    /// 
    /// # Returns
    /// Optimal spin configuration (+1/-1 for each node)
    pub fn optimize(&self, weights: &Array2<f64>) -> Array1<i8> {
        let nodes = weights.shape()[0];
        let mut rng = rand::thread_rng();
        
        // Initialize random spins (+1 or -1)
        let mut spins: Array1<i8> = Array1::from(
            (0..nodes)
                .map(|_| if rng.gen::<f64>() > 0.5 { 1 } else { -1 })
                .collect::<Vec<_>>()
        );

        let mut temperature = self.temperature;
        let initial_energy = self.calculate_energy(&spins, weights);
        
        tracing::debug!(
            "Starting annealing: nodes={}, initial_energy={:.4}",
            nodes, initial_energy
        );

        // Simulated annealing loop
        for iteration in 0..self.iterations {
            // Pick random node to flip
            let idx = rng.gen_range(0..nodes);
            let old_energy = self.calculate_energy(&spins, weights);
            
            // Flip the spin
            spins[idx] *= -1;
            let new_energy = self.calculate_energy(&spins, weights);
            
            // Metropolis criterion: accept or reject the flip
            if new_energy > old_energy {
                // Calculate acceptance probability
                let delta = old_energy - new_energy;
                let acceptance_prob = (delta / temperature).exp();
                
                if rng.gen::<f64>() > acceptance_prob {
                    // Reject: flip back
                    spins[idx] *= -1;
                }
            }
            
            // Cool down
            temperature *= self.cooling_rate;
            
            // Log progress every 250 iterations
            if iteration % 250 == 0 {
                let current_energy = self.calculate_energy(&spins, weights);
                tracing::trace!(
                    "Iteration {}/{}, T={:.4}, E={:.4}",
                    iteration, self.iterations, temperature, current_energy
                );
            }
        }

        let final_energy = self.calculate_energy(&spins, weights);
        tracing::debug!(
            "Annealing complete: final_energy={:.4}, improvement={:.4}",
            final_energy,
            initial_energy - final_energy
        );

        spins
    }

    /// Parallel optimization - runs multiple instances and picks best
    pub fn optimize_parallel(&self, weights: &Array2<f64>) -> Array1<i8> {
        if self.parallel_instances <= 1 {
            return self.optimize(weights);
        }

        use rayon::prelude::*;

        let results: Vec<(Array1<i8>, f64)> = (0..self.parallel_instances)
            .into_par_iter()
            .map(|instance_id| {
                let opt = Self {
                    parallel_instances: 1,
                    ..self.clone()
                };
                let spins = opt.optimize(weights);
                let energy = opt.calculate_energy(&spins, weights);
                tracing::debug!("Parallel instance {}: energy={:.4}", instance_id, energy);
                (spins, energy)
            })
            .collect();

        // Pick the result with lowest energy
        results
            .into_iter()
            .min_by(|a, b| a.1.partial_cmp(&b.1).unwrap())
            .map(|(spins, _)| spins)
            .expect("Parallel optimization produced no results")
    }

    /// Calculate energy of current spin configuration
    /// 
    /// E = -0.5 * Σ(W_ij * s_i * s_j)
    /// Lower energy = better configuration
    pub fn calculate_energy(&self, spins: &Array1<i8>, weights: &Array2<f64>) -> f64 {
        let spins_f64: Array1<f64> = spins.mapv(|x| x as f64);
        -0.5 * spins_f64.dot(&weights.dot(&spins_f64))
    }

    /// Decode binary spins to indices of active nodes
    pub fn decode_active_indices(&self, spins: &Array1<i8>) -> Vec<usize> {
        spins
            .iter()
            .enumerate()
            .filter(|(_, &spin)| spin == 1)
            .map(|(idx, _)| idx)
            .collect()
    }

    /// Get optimization statistics
    pub fn stats(&self) -> String {
        format!(
            "QuantumOptimizer {{ temp={}, cooling={}, iterations={}, parallel={} }}",
            self.temperature, self.cooling_rate, self.iterations, self.parallel_instances
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_energy_calculation() {
        let opt = QuantumOptimizer::new();
        
        // Simple 2-node system: they want to be aligned
        let weights = Array2::from_shape_vec(
            (2, 2),
            vec![0.0, 1.0, 1.0, 0.0]
        ).unwrap();
        
        // Aligned spins (+1, +1) should have lower energy
        let aligned = Array1::from(vec![1, 1]);
        let aligned_energy = opt.calculate_energy(&aligned, &weights);
        
        // Anti-aligned spins (+1, -1) should have higher energy
        let anti_aligned = Array1::from(vec![1, -1]);
        let anti_aligned_energy = opt.calculate_energy(&anti_aligned, &weights);
        
        assert!(aligned_energy < anti_aligned_energy,
            "Aligned spins should have lower energy: {} vs {}",
            aligned_energy, anti_aligned_energy
        );
    }

    #[test]
    fn test_optimization_improves_energy() {
        let opt = QuantumOptimizer::fast(); // Use fast settings for tests
        
        // Create random symmetric weight matrix
        let n = 10;
        let mut weights = Array2::zeros((n, n));
        let mut rng = rand::thread_rng();
        
        for i in 0..n {
            for j in i..n {
                let w = rng.gen_range(-1.0..1.0);
                weights[[i, j]] = w;
                weights[[j, i]] = w;
            }
        }
        
        // Optimize
        let initial_spins = Array1::from(vec![1; n]);
        let initial_energy = opt.calculate_energy(&initial_spins, &weights);
        
        let optimized = opt.optimize(&weights);
        let final_energy = opt.calculate_energy(&optimized, &weights);
        
        // Energy should improve (decrease)
        assert!(final_energy <= initial_energy + 0.01, // Small tolerance
            "Optimization should improve or maintain energy: {} -> {}",
            initial_energy, final_energy
        );
    }

    #[test]
    fn test_decode_active_indices() {
        let opt = QuantumOptimizer::new();
        let spins = Array1::from(vec![1, -1, 1, -1, 1]);
        let active = opt.decode_active_indices(&spins);
        assert_eq!(active, vec![0, 2, 4]);
    }
}
