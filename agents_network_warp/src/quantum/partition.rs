//! Dynamic Partition Balancer with Query Affinity Analysis
//!
//! Optimizes agent distribution across containers based on:
//! - Query affinity (agents frequently queried together)
//! - Load balancing (even CPU/memory distribution)
//! - Cross-partition query minimization

use super::annealing::QuantumOptimizer;
use ndarray::Array2;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

/// Rebalancing recommendation
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RebalancingPlan {
    pub agent_id: String,
    pub from_partition: i32,
    pub to_partition: i32,
    pub reason: String,
    pub expected_improvement: f64,
}

/// Query affinity between two agents
#[derive(Debug, Clone)]
pub struct QueryAffinity {
    pub agent_i: String,
    pub agent_j: String,
    pub co_query_count: usize,
    pub affinity_score: f64,
}

/// Partition optimization result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PartitionOptimization {
    pub moves: Vec<RebalancingPlan>,
    pub total_moves: usize,
    pub current_cross_partition_queries: usize,
    pub estimated_cross_partition_queries: usize,
    pub estimated_improvement: f64,
    pub optimization_time_ms: u64,
}

/// Partition balancer
pub struct PartitionBalancer {
    quantum: QuantumOptimizer,
    num_partitions: usize,
}

impl PartitionBalancer {
    pub fn new(num_partitions: usize) -> Self {
        Self {
            quantum: QuantumOptimizer::default(),
            num_partitions: num_partitions.max(2),
        }
    }

    /// Analyze query logs to find agent affinity
    pub fn analyze_query_affinity(
        &self,
        query_logs: &[(String, Vec<String>)], // (query_id, agent_ids_involved)
    ) -> Vec<QueryAffinity> {
        let mut co_occurrence: HashMap<(String, String), usize> = HashMap::new();
        
        // Count co-occurrences
        for (_, agents) in query_logs {
            for i in 0..agents.len() {
                for j in (i + 1)..agents.len() {
                    let pair = if agents[i] < agents[j] {
                        (agents[i].clone(), agents[j].clone())
                    } else {
                        (agents[j].clone(), agents[i].clone())
                    };
                    *co_occurrence.entry(pair).or_insert(0) += 1;
                }
            }
        }
        
        // Convert to affinity scores
        let max_count = co_occurrence.values().max().copied().unwrap_or(1);
        
        co_occurrence
            .into_iter()
            .map(|((agent_i, agent_j), count)| {
                let affinity_score = count as f64 / max_count as f64;
                QueryAffinity {
                    agent_i,
                    agent_j,
                    co_query_count: count,
                    affinity_score,
                }
            })
            .collect()
    }

    /// Build weight matrix for partition optimization
    fn build_partition_matrix(
        &self,
        num_agents: usize,
        query_affinity: &[QueryAffinity],
        current_partition: i32,
        agent_loads: &[f64],
    ) -> Array2<f64> {
        let n_nodes = num_agents * self.num_partitions;
        let mut weights = Array2::zeros((n_nodes, n_nodes));
        
        // Create agent index mapping
        let mut agent_indices: HashMap<String, usize> = HashMap::new();
        for affinity in query_affinity {
            if !agent_indices.contains_key(&affinity.agent_i) {
                agent_indices.insert(affinity.agent_i.clone(), agent_indices.len());
            }
            if !agent_indices.contains_key(&affinity.agent_j) {
                agent_indices.insert(affinity.agent_j.clone(), agent_indices.len());
            }
        }
        
        // Fill weight matrix
        for agent_idx in 0..num_agents {
            for partition_idx in 0..self.num_partitions {
                let node_idx = agent_idx * self.num_partitions + partition_idx;
                
                // Load balancing score (negative penalty for overloaded partitions)
                let load_penalty = agent_loads.get(partition_idx).unwrap_or(&0.0) * 10.0;
                weights[[node_idx, node_idx]] = -load_penalty;
                
                // Affinity bonuses
                for affinity in query_affinity {
                    if let (Some(&i), Some(&j)) = (
                        agent_indices.get(&affinity.agent_i),
                        agent_indices.get(&affinity.agent_j),
                    ) {
                        if i == agent_idx || j == agent_idx {
                            for other_partition in 0..self.num_partitions {
                                let other_node = if i == agent_idx {
                                    j * self.num_partitions + other_partition
                                } else {
                                    i * self.num_partitions + other_partition
                                };
                                
                                if partition_idx == other_partition {
                                    // Same partition: positive interaction
                                    weights[[node_idx, other_node]] += affinity.affinity_score * 50.0;
                                } else {
                                    // Different partitions: negative interaction
                                    weights[[node_idx, other_node]] -= affinity.affinity_score * 25.0;
                                }
                            }
                        }
                    }
                }
                
                // Constraint: each agent in exactly one partition
                for other_partition in 0..self.num_partitions {
                    if partition_idx != other_partition {
                        let other_node = agent_idx * self.num_partitions + other_partition;
                        weights[[node_idx, other_node]] -= 500.0;
                    }
                }
            }
        }
        
        weights
    }

    /// Count cross-partition queries given current assignment
    fn count_cross_partition_queries(
        &self,
        assignments: &[(String, i32)], // (agent_id, partition)
        query_affinity: &[QueryAffinity],
    ) -> usize {
        let assignment_map: HashMap<String, i32> = assignments.iter().cloned().collect();
        
        query_affinity
            .iter()
            .filter(|affinity| {
                let partition_i = assignment_map.get(&affinity.agent_i);
                let partition_j = assignment_map.get(&affinity.agent_j);
                
                match (partition_i, partition_j) {
                    (Some(p1), Some(p2)) => p1 != p2,
                    _ => false,
                }
            })
            .map(|a| a.co_query_count)
            .sum()
    }

    /// Calculate optimal partition assignments
    pub fn optimize_partitions(
        &self,
        agent_ids: &[String],
        query_affinity: &[QueryAffinity],
        current_partition: i32,
        agent_loads: Option<&[f64]>,
    ) -> PartitionOptimization {
        use std::time::Instant;
        let start = Instant::now();
        
        // Default loads (even distribution)
        let default_loads = vec![0.5f64; self.num_partitions];
        let loads = agent_loads.unwrap_or(&default_loads);
        
        // Build weight matrix
        let num_agents = agent_ids.len();
        let weights = self.build_partition_matrix(
            num_agents,
            query_affinity,
            current_partition,
            loads,
        );
        
        // Current assignments (all in current partition)
        let current_assignments: Vec<(String, i32)> = agent_ids
            .iter()
            .map(|id| (id.clone(), current_partition))
            .collect();
        
        let current_cross = self.count_cross_partition_queries(&current_assignments, query_affinity);
        
        // Optimize
        let spins = self.quantum.optimize_parallel(&weights);
        
        // Decode assignments
        let mut new_assignments: Vec<(String, i32)> = Vec::new();
        let mut moves: Vec<RebalancingPlan> = Vec::new();
        
        for (agent_idx, agent_id) in agent_ids.iter().enumerate() {
            // Find which partition this agent is assigned to
            for partition_idx in 0..self.num_partitions {
                let node_idx = agent_idx * self.num_partitions + partition_idx;
                if spins[node_idx] == 1 {
                    let new_partition = partition_idx as i32;
                    new_assignments.push((agent_id.clone(), new_partition));
                    
                    if new_partition != current_partition {
                        // Calculate expected improvement
                        let improvement = weights[[node_idx, node_idx]];
                        
                        moves.push(RebalancingPlan {
                            agent_id: agent_id.clone(),
                            from_partition: current_partition,
                            to_partition: new_partition,
                            reason: format!(
                                "Better affinity fit in partition {} ({} co-queries)",
                                new_partition,
                                query_affinity.len()
                            ),
                            expected_improvement: improvement,
                        });
                    }
                    break;
                }
            }
        }
        
        let estimated_cross = self.count_cross_partition_queries(&new_assignments, query_affinity);
        let improvement = (current_cross as f64 - estimated_cross as f64).max(0.0);
        
        PartitionOptimization {
            total_moves: moves.len(),
            moves,
            current_cross_partition_queries: current_cross,
            estimated_cross_partition_queries: estimated_cross,
            estimated_improvement: improvement,
            optimization_time_ms: start.elapsed().as_millis() as u64,
        }
    }

    /// Generate mock query affinity for testing
    pub fn mock_query_affinity(agent_ids: &[String]) -> Vec<QueryAffinity> {
        use rand::Rng;
        let mut rng = rand::thread_rng();
        let mut affinities = Vec::new();
        
        for i in 0..agent_ids.len() {
            for j in (i + 1)..agent_ids.len() {
                if rng.gen_bool(0.3) { // 30% chance of affinity
                    let count = rng.gen_range(1..10);
                    affinities.push(QueryAffinity {
                        agent_i: agent_ids[i].clone(),
                        agent_j: agent_ids[j].clone(),
                        co_query_count: count,
                        affinity_score: count as f64 / 10.0,
                    });
                }
            }
        }
        
        affinities
    }
}
