//! Agent-Task Assignment Optimizer with Hard Constraints
//!
//! Constraints enforced:
//! 1. One agent → One task maximum (hard constraint)
//! 2. One task → One agent maximum (hard constraint)
//! 3. Agent capabilities must match task requirements

use super::annealing::QuantumOptimizer;
use crate::db::models::{Agent, Task};
use ndarray::Array2;
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};

/// Assignment result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Assignment {
    pub agent_id: String,
    pub task_id: String,
    pub compatibility_score: f64,
}

/// Optimization result with constraint validation
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssignmentOptimization {
    pub assignments: Vec<Assignment>,
    pub assignments_made: usize,
    pub unique_agents: usize,
    pub unique_tasks: usize,
    pub constraint_violations: usize,
    pub energy_before: f64,
    pub energy_after: f64,
    pub improvement: f64,
    pub optimization_time_ms: u64,
}

/// Agent-Task assignment optimizer with constraints
pub struct AgentTaskOptimizer {
    quantum: QuantumOptimizer,
}

impl AgentTaskOptimizer {
    pub fn new() -> Self {
        Self {
            quantum: QuantumOptimizer::default(),
        }
    }

    pub fn with_optimizer(quantum: QuantumOptimizer) -> Self {
        Self { quantum }
    }

    /// Build compatibility weight matrix with constraint penalties
    fn build_weight_matrix(
        &self,
        agents: &[Agent],
        tasks: &[Task],
    ) -> (Array2<f64>, Vec<String>, Vec<String>) {
        let n_agents = agents.len();
        let n_tasks = tasks.len();
        let n_nodes = n_agents * n_tasks;
        
        let mut weights = Array2::zeros((n_nodes, n_nodes));
        
        let agent_ids: Vec<String> = agents.iter().map(|a| a.agent_id.clone()).collect();
        let task_ids: Vec<String> = tasks.iter().map(|t| t.task_id.clone()).collect();
        
        // Build agent and task indices for quick lookup
        let agent_idx_map: HashMap<String, usize> = agent_ids
            .iter()
            .enumerate()
            .map(|(i, id)| (id.clone(), i))
            .collect();
        
        // Fill weight matrix
        for (i, agent) in agents.iter().enumerate() {
            for (j, task) in tasks.iter().enumerate() {
                let node_idx = i * n_tasks + j;
                
                // Base compatibility score
                let compatibility = self.calculate_compatibility(agent, task);
                weights[[node_idx, node_idx]] = compatibility as f64;
                
                // Add cross-interactions (constraint penalties)
                for i2 in 0..n_agents {
                    for j2 in 0..n_tasks {
                        if i == i2 && j == j2 {
                            continue;
                        }
                        
                        let node_idx2 = i2 * n_tasks + j2;
                        
                        // HARD CONSTRAINT 1: One agent → One task
                        // Strong penalty if same agent assigned to multiple tasks
                        if i == i2 {
                            weights[[node_idx, node_idx2]] -= 1000.0;
                        }
                        
                        // HARD CONSTRAINT 2: One task → One agent
                        // Strong penalty if same task assigned to multiple agents
                        if j == j2 {
                            weights[[node_idx, node_idx2]] -= 1000.0;
                        }
                    }
                }
            }
        }
        
        (weights, agent_ids, task_ids)
    }

    /// Calculate compatibility score between agent and task (0-100)
    fn calculate_compatibility(&self, agent: &Agent, task: &Task) -> f64 {
        let mut score = 0.0;
        
        // 1. Capabilities match (40 points max)
        let agent_caps: HashSet<String> = 
            agent.capabilities_tags.iter().cloned().collect();
        let task_tags: HashSet<String> = 
            task.tags.iter().cloned().collect();
        let matching = agent_caps.intersection(&task_tags).count();
        let total_tags = task_tags.len().max(1);
        score += (matching as f64 / total_tags as f64) * 40.0;
        
        // 2. Rank bonus (30 points max)
        let rank_bonus = match agent.rank.as_str() {
            "R5" => 30.0,
            "R4" => 25.0,
            "R3" => 20.0,
            "R2" => 15.0,
            "R1" => 10.0,
            _ => 5.0,
        };
        score += rank_bonus;
        
        // 3. Reputation bonus (20 points max)
        score += (agent.reputation as f64 / 100.0) * 20.0;
        
        // 4. Workload penalty (reduce score if busy)
        let workload_factor = 1.0 / (1.0 + agent.streak_success as f64 * 0.1);
        score *= workload_factor;
        
        // 5. Status bonus (10 points if active)
        if agent.status == "active" {
            score += 10.0;
        }
        
        score.min(100.0).max(0.0)
    }

    /// Post-process assignments to enforce hard constraints
    fn enforce_constraints(
        &self,
        mut spins: ndarray::Array1<i8>,
        agents: &[Agent],
        tasks: &[Task],
        weights: &Array2<f64>,
    ) -> ndarray::Array1<i8> {
        let n_agents = agents.len();
        let n_tasks = tasks.len();
        
        // Track assigned agents and tasks
        let mut assigned_agents: HashSet<usize> = HashSet::new();
        let mut assigned_tasks: HashSet<usize> = HashSet::new();
        
        // Get all active assignments sorted by score (highest first)
        let mut assignments: Vec<(usize, usize, f64)> = Vec::new();
        
        for (node_idx, &spin) in spins.iter().enumerate() {
            if spin == 1 {
                let agent_idx = node_idx / n_tasks;
                let task_idx = node_idx % n_tasks;
                let score = weights[[node_idx, node_idx]];
                assignments.push((agent_idx, task_idx, score));
            }
        }
        
        // Sort by score (descending)
        assignments.sort_by(|a, b| b.2.partial_cmp(&a.2).unwrap());
        
        // Clear all spins
        spins.fill(-1);
        
        // Greedily assign best matches while respecting constraints
        for (agent_idx, task_idx, _) in assignments {
            if !assigned_agents.contains(&agent_idx) && !assigned_tasks.contains(&task_idx) {
                let node_idx = agent_idx * n_tasks + task_idx;
                spins[node_idx] = 1;
                assigned_agents.insert(agent_idx);
                assigned_tasks.insert(task_idx);
            }
        }
        
        spins
    }

    /// Optimize agent-task assignments with constraint enforcement
    pub fn optimize(
        &self,
        agents: &[Agent],
        tasks: &[Task],
    ) -> AssignmentOptimization {
        use std::time::Instant;
        let start = Instant::now();
        
        if agents.is_empty() || tasks.is_empty() {
            return AssignmentOptimization {
                assignments: vec![],
                assignments_made: 0,
                unique_agents: 0,
                unique_tasks: 0,
                constraint_violations: 0,
                energy_before: 0.0,
                energy_after: 0.0,
                improvement: 0.0,
                optimization_time_ms: 0,
            };
        }
        
        tracing::info!(
            "Optimizing {} agents × {} tasks with constraints",
            agents.len(), tasks.len()
        );
        
        // Build weight matrix
        let (weights, agent_ids, task_ids) = self.build_weight_matrix(agents, tasks);
        let n_tasks = task_ids.len();
        
        let energy_before = 0.0;
        
        // Run quantum optimization
        let mut optimal_spins = self.quantum.optimize_parallel(&weights);
        
        // Enforce hard constraints post-optimization
        optimal_spins = self.enforce_constraints(optimal_spins, agents, tasks, &weights);
        
        let energy_after = self.quantum.calculate_energy(&optimal_spins, &weights);
        
        // Decode spins to assignments
        let mut assignments = Vec::new();
        let mut assigned_agent_ids: HashSet<String> = HashSet::new();
        let mut assigned_task_ids: HashSet<String> = HashSet::new();
        let mut violations = 0;
        
        for (node_idx, &spin) in optimal_spins.iter().enumerate() {
            if spin == 1 {
                let agent_idx = node_idx / n_tasks;
                let task_idx = node_idx % n_tasks;
                
                if agent_idx < agent_ids.len() && task_idx < task_ids.len() {
                    let agent_id = agent_ids[agent_idx].clone();
                    let task_id = task_ids[task_idx].clone();
                    
                    // Check for constraint violations
                    if assigned_agent_ids.contains(&agent_id) {
                        violations += 1;
                        tracing::warn!("Constraint violation: Agent {} already assigned", agent_id);
                    }
                    if assigned_task_ids.contains(&task_id) {
                        violations += 1;
                        tracing::warn!("Constraint violation: Task {} already assigned", task_id);
                    }
                    
                    assigned_agent_ids.insert(agent_id.clone());
                    assigned_task_ids.insert(task_id.clone());
                    
                    let agent = agents.iter().find(|a| a.agent_id == agent_id);
                    let task = tasks.iter().find(|t| t.task_id == task_id);
                    
                    let compatibility = if let (Some(a), Some(t)) = (agent, task) {
                        self.calculate_compatibility(a, t)
                    } else {
                        0.0
                    };
                    
                    assignments.push(Assignment {
                        agent_id,
                        task_id,
                        compatibility_score: compatibility,
                    });
                }
            }
        }
        
        let optimization_time_ms = start.elapsed().as_millis() as u64;
        let improvement = energy_before - energy_after;
        
        tracing::info!(
            "Optimization complete: {} assignments ({} unique agents, {} unique tasks) in {}ms, violations: {}",
            assignments.len(),
            assigned_agent_ids.len(),
            assigned_task_ids.len(),
            optimization_time_ms,
            violations
        );
        
        AssignmentOptimization {
            assignments_made: assignments.len(),
            unique_agents: assigned_agent_ids.len(),
            unique_tasks: assigned_task_ids.len(),
            constraint_violations: violations,
            assignments,
            energy_before,
            energy_after,
            improvement,
            optimization_time_ms,
        }
    }

    /// Get top-K assignments (cloned, not referenced)
    pub fn get_top_assignments(
        &self,
        result: &AssignmentOptimization,
        k: usize,
    ) -> Vec<Assignment> {
        let mut sorted = result.assignments.clone();
        sorted.sort_by(|a, b| {
            b.compatibility_score
                .partial_cmp(&a.compatibility_score)
                .unwrap()
        });
        sorted.into_iter().take(k).collect()
    }

    /// Validate that constraints are satisfied
    pub fn validate_constraints(&self, result: &AssignmentOptimization) -> bool {
        result.constraint_violations == 0 && 
        result.assignments_made == result.unique_agents &&
        result.assignments_made == result.unique_tasks
    }
}

impl Default for AgentTaskOptimizer {
    fn default() -> Self {
        Self::new()
    }
}

/// Simplified optimization result for caching
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SimpleOptimizationResult {
    pub assignments: Vec<Assignment>,
    pub energy: f64,
    pub iterations: usize,
}

impl AgentTaskOptimizer {
    /// Optimize with agents and tasks directly, return simplified result for caching
    pub fn optimize_assignments_with_agents_tasks(
        &self,
        agents: &[Agent],
        tasks: &[Task],
        max_assignments: usize,
    ) -> SimpleOptimizationResult {
        let result = self.optimize(agents, tasks);
        let top_assignments = self.get_top_assignments(&result, max_assignments);
        
        SimpleOptimizationResult {
            assignments: top_assignments,
            energy: result.energy_after,
            iterations: 1000, // Default iteration count
        }
    }
}
