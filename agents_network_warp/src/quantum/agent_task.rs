//! Agent-Task Assignment Optimizer
//! 
//! Uses quantum-inspired annealing to find optimal agent-task assignments.
//! Considers: capability match, workload balance, historical performance.

use super::annealing::QuantumOptimizer;
use crate::db::models::{Agent, Task};
use ndarray::Array2;
use serde::{Deserialize, Serialize};

/// Assignment result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Assignment {
    pub agent_id: String,
    pub task_id: String,
    pub compatibility_score: f64,
}

/// Optimization result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssignmentOptimization {
    pub assignments: Vec<Assignment>,
    pub assignments_made: usize,
    pub energy_before: f64,
    pub energy_after: f64,
    pub improvement: f64,
    pub optimization_time_ms: u64,
}

/// Agent-Task assignment optimizer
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

    /// Build compatibility weight matrix between agents and tasks
    /// 
    /// Returns (weights, agent_index_map, task_index_map)
    fn build_weight_matrix(
        &self,
        agents: &[Agent],
        tasks: &[Task],
    ) -> (Array2<f64>, Vec<String>, Vec<String>) {
        let n_agents = agents.len();
        let n_tasks = tasks.len();
        let n_nodes = n_agents * n_tasks;
        
        let mut weights = Array2::zeros((n_nodes, n_nodes));
        
        // Extract IDs for mapping
        let agent_ids: Vec<String> = agents.iter().map(|a| a.agent_id.clone()).collect();
        let task_ids: Vec<String> = tasks.iter().map(|t| t.task_id.clone()).collect();
        
        // Build node index: node_id = agent_idx * n_tasks + task_idx
        for (i, agent) in agents.iter().enumerate() {
            for (j, task) in tasks.iter().enumerate() {
                let node_idx = i * n_tasks + j;
                
                // Calculate compatibility score (0-100)
                let compatibility = self.calculate_compatibility(agent, task);
                
                // Self-interaction: how good is this assignment?
                weights[[node_idx, node_idx]] = compatibility as f64;
                
                // Cross-interactions: penalize conflicts
                for (i2, agent2) in agents.iter().enumerate() {
                    for (j2, task2) in tasks.iter().enumerate() {
                        if i == i2 && j == j2 {
                            continue; // Skip self
                        }
                        let node_idx2 = i2 * n_tasks + j2;
                        
                        // Penalty for:
                        // 1. Same agent assigned to multiple tasks (workload)
                        if i == i2 {
                            weights[[node_idx, node_idx2]] -= 5.0;
                        }
                        
                        // 2. Same task assigned to multiple agents (conflict)
                        if j == j2 {
                            weights[[node_idx, node_idx2]] -= 50.0; // Strong penalty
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
        let agent_caps: std::collections::HashSet<String> = 
            agent.capabilities_tags.iter().cloned().collect();
        let task_tags: std::collections::HashSet<String> = 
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
            _ => 5.0, // R0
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

    /// Optimize agent-task assignments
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
                energy_before: 0.0,
                energy_after: 0.0,
                improvement: 0.0,
                optimization_time_ms: 0,
            };
        }
        
        tracing::info!(
            "Optimizing assignments for {} agents × {} tasks",
            agents.len(), tasks.len()
        );
        
        // Build weight matrix
        let (weights, agent_ids, task_ids) = self.build_weight_matrix(agents, tasks);
        let n_tasks = task_ids.len();
        
        let energy_before = 0.0; // Initial random state
        
        // Run quantum optimization
        let optimal_spins = self.quantum.optimize_parallel(&weights);
        let energy_after = self.quantum.calculate_energy(&optimal_spins, &weights);
        
        // Decode spins to assignments
        let mut assignments = Vec::new();
        for (node_idx, &spin) in optimal_spins.iter().enumerate() {
            if spin == 1 {
                let agent_idx = node_idx / n_tasks;
                let task_idx = node_idx % n_tasks;
                
                if agent_idx < agent_ids.len() && task_idx < task_ids.len() {
                    let agent_id = agent_ids[agent_idx].clone();
                    let task_id = task_ids[task_idx].clone();
                    
                    // Find actual agent/task to get compatibility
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
            "Optimization complete: {} assignments in {}ms",
            assignments.len(), optimization_time_ms
        );
        
        AssignmentOptimization {
            assignments_made: assignments.len(),
            assignments,
            energy_before,
            energy_after,
            improvement,
            optimization_time_ms,
        }
    }

    /// Get top-K assignments (highest compatibility)
    pub fn get_top_assignments(
        &self,
        result: &AssignmentOptimization,
        k: usize,
    ) -> Vec<&Assignment> {
        let mut sorted: Vec<&Assignment> = result.assignments.iter().collect();
        sorted.sort_by(|a, b| {
            b.compatibility_score
                .partial_cmp(&a.compatibility_score)
                .unwrap()
        });
        sorted.into_iter().take(k).collect()
    }
}

impl Default for AgentTaskOptimizer {
    fn default() -> Self {
        Self::new()
    }
}
