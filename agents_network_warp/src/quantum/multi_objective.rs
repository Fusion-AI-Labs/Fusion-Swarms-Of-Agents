//! Multi-Objective Pareto Optimization
//!
//! Optimizes for multiple conflicting objectives simultaneously:
//! - Task completion quality (compatibility score)
//! - Cost efficiency (provider cost)
//! - Latency (response time)
//! - Load balancing (even distribution)

use ndarray::Array2;
use serde::{Deserialize, Serialize};
use std::collections::HashSet;

/// Objective function types
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum Objective {
    Compatibility,
    Cost,
    Latency,
    LoadBalance,
}

/// Weighted objective configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ObjectiveConfig {
    pub objective: Objective,
    pub weight: f64,
    pub maximize: bool, // true = maximize, false = minimize
}

/// Pareto-optimal solution
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ParetoSolution {
    pub solution_id: usize,
    pub assignments: Vec<Assignment>,
    pub objectives: Vec<f64>, // Score for each objective
    pub dominated_by: Vec<usize>, // IDs of solutions that dominate this one
    pub dominates: Vec<usize>,    // IDs of solutions this one dominates
    pub is_pareto_optimal: bool,
}

/// Assignment for multi-objective optimization
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Assignment {
    pub agent_id: String,
    pub task_id: String,
    pub compatibility: f64,
    pub estimated_cost: f64,
    pub estimated_latency_ms: f64,
}

/// Multi-objective optimization result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ParetoResult {
    pub solutions: Vec<ParetoSolution>,
    pub pareto_front: Vec<usize>, // IDs of Pareto-optimal solutions
    pub num_objectives: usize,
    pub dominated_solutions: usize,
}

/// Multi-objective optimizer using Pareto frontier
pub struct MultiObjectiveOptimizer {
    objectives: Vec<ObjectiveConfig>,
}

impl MultiObjectiveOptimizer {
    pub fn new(objectives: Vec<ObjectiveConfig>) -> Self {
        Self { objectives }
    }

    /// Generate weighted scalarization for a given weight vector
    pub fn scalarize(&self, objective_values: &[f64], weights: &[f64]) -> f64 {
        objective_values
            .iter()
            .zip(weights.iter())
            .zip(self.objectives.iter())
            .map(|((&value, &weight), obj)| {
                let normalized = if obj.maximize { value } else { 1.0 - value };
                normalized * weight
            })
            .sum()
    }

    /// Check if solution A dominates solution B
    pub fn dominates(&self, a: &[f64], b: &[f64]) -> bool {
        let mut strictly_better = false;
        
        for (i, (&a_val, &b_val)) in a.iter().zip(b.iter()).enumerate() {
            let obj = &self.objectives[i];
            let better = if obj.maximize { a_val >= b_val } else { a_val <= b_val };
            let strictly = if obj.maximize { a_val > b_val } else { a_val < b_val };
            
            if !better {
                return false;
            }
            if strictly {
                strictly_better = true;
            }
        }
        
        strictly_better
    }

    /// Find Pareto frontier from a set of solutions
    pub fn find_pareto_front(&self, solutions: &[Vec<f64>]) -> ParetoResult {
        let n = solutions.len();
        let mut dominated_by = vec![HashSet::new(); n];
        let mut dominates = vec![HashSet::new(); n];
        
        // Compare all pairs
        for i in 0..n {
            for j in (i + 1)..n {
                if self.dominates(&solutions[i], &solutions[j]) {
                    dominates[i].insert(j);
                    dominated_by[j].insert(i);
                } else if self.dominates(&solutions[j], &solutions[i]) {
                    dominates[j].insert(i);
                    dominated_by[i].insert(j);
                }
            }
        }
        
        // Pareto front = solutions not dominated by any other
        let pareto_front: Vec<usize> = (0..n)
            .filter(|&i| dominated_by[i].is_empty())
            .collect();
        
        let dominated_count = n - pareto_front.len();
        
        ParetoResult {
            solutions: solutions.iter().enumerate().map(|(id, obj)| {
                ParetoSolution {
                    solution_id: id,
                    assignments: vec![], // Would be filled with actual assignments
                    objectives: obj.clone(),
                    dominated_by: dominated_by[id].iter().cloned().collect(),
                    dominates: dominates[id].iter().cloned().collect(),
                    is_pareto_optimal: dominated_by[id].is_empty(),
                }
            }).collect(),
            pareto_front,
            num_objectives: self.objectives.len(),
            dominated_solutions: dominated_count,
        }
    }

    /// Generate evenly distributed weight vectors for multiple runs
    pub fn generate_weight_vectors(&self, num_points: usize) -> Vec<Vec<f64>> {
        match self.objectives.len() {
            2 => self.generate_2d_weights(num_points),
            3 => self.generate_3d_weights(num_points),
            _ => vec![vec![1.0 / self.objectives.len() as f64; self.objectives.len()]],
        }
    }

    fn generate_2d_weights(&self, num_points: usize) -> Vec<Vec<f64>> {
        (0..num_points)
            .map(|i| {
                let w1 = i as f64 / (num_points - 1) as f64;
                vec![w1, 1.0 - w1]
            })
            .collect()
    }

    fn generate_3d_weights(&self, num_points: usize) -> Vec<Vec<f64>> {
        let mut weights = Vec::new();
        let step = 1.0 / (num_points as f64).sqrt();
        
        let mut i = 0.0;
        while i <= 1.0 {
            let mut j = 0.0;
            while j <= 1.0 - i {
                let k = 1.0 - i - j;
                weights.push(vec![i, j, k]);
                j += step;
            }
            i += step;
        }
        
        weights
    }

    /// Select best compromise solution using weighted sum
    pub fn select_compromise_solution(
        &self,
        pareto_front: &ParetoResult,
        preference_weights: &[f64],
    ) -> Option<usize> {
        pareto_front
            .pareto_front
            .iter()
            .max_by(|&&a, &&b| {
                let score_a = self.scalarize(&pareto_front.solutions[a].objectives, preference_weights);
                let score_b = self.scalarize(&pareto_front.solutions[b].objectives, preference_weights);
                score_a.partial_cmp(&score_b).unwrap()
            })
            .copied()
    }
}

impl Default for MultiObjectiveOptimizer {
    fn default() -> Self {
        Self::new(vec![
            ObjectiveConfig { objective: Objective::Compatibility, weight: 0.4, maximize: true },
            ObjectiveConfig { objective: Objective::Cost, weight: 0.3, maximize: false },
            ObjectiveConfig { objective: Objective::Latency, weight: 0.3, maximize: false },
        ])
    }
}

/// Builder for multi-objective optimization
pub struct MultiObjectiveBuilder {
    objectives: Vec<ObjectiveConfig>,
}

impl MultiObjectiveBuilder {
    pub fn new() -> Self {
        Self { objectives: vec![] }
    }

    pub fn add_objective(mut self, objective: Objective, weight: f64, maximize: bool) -> Self {
        self.objectives.push(ObjectiveConfig { objective, weight, maximize });
        self
    }

    pub fn build(self) -> MultiObjectiveOptimizer {
        MultiObjectiveOptimizer::new(self.objectives)
    }
}

impl Default for MultiObjectiveBuilder {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_dominance() {
        let optimizer = MultiObjectiveOptimizer::default();
        
        // A dominates B (both objectives better)
        let a = vec![0.8, 0.2]; // High compatibility, low cost
        let b = vec![0.5, 0.5]; // Lower compatibility, higher cost
        
        assert!(optimizer.dominates(&a, &b));
        assert!(!optimizer.dominates(&b, &a));
    }

    #[test]
    fn test_pareto_front() {
        let optimizer = MultiObjectiveOptimizer::default();
        
        let solutions = vec![
            vec![0.9, 0.1], // Pareto optimal
            vec![0.8, 0.2], // Pareto optimal
            vec![0.5, 0.5], // Dominated
            vec![0.7, 0.3], // Dominated by first two
        ];
        
        let result = optimizer.find_pareto_front(&solutions);
        
        assert_eq!(result.pareto_front.len(), 2);
        assert!(result.pareto_front.contains(&0));
        assert!(result.pareto_front.contains(&1));
    }
}
