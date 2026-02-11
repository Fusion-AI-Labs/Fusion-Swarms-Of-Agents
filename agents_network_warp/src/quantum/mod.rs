//! Quantum-Inspired Optimization Module
//!
//! Provides quantum-inspired algorithms for:
//! - Agent-task assignment optimization
//! - Dynamic partition balancing
//! - LLM provider selection
//!
//! Based on simulated annealing (Ising model) for finding
//! ground state (optimal configuration) on classical hardware.

pub mod annealing;
pub mod agent_task;
pub mod partition;
pub mod provider;

// Re-export main types
pub use annealing::QuantumOptimizer;
pub use agent_task::{AgentTaskOptimizer, Assignment, AssignmentOptimization};
pub use partition::{PartitionBalancer, PartitionOptimization, RebalancingPlan, QueryAffinity};
pub use provider::{ProviderSelector, ProviderInfo, ProviderSelection};
