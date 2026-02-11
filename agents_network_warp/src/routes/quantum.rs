//! Quantum Optimizer API Routes

use std::sync::Arc;
use warp::{Filter, Reply, Rejection};
use serde::{Deserialize, Serialize};
use crate::AppState;
use crate::quantum::{
    AgentTaskOptimizer, 
    PartitionBalancer,
    ProviderSelector,
    ProviderInfo,
};
use crate::db::queries;

/// Optimize tasks request
#[derive(Debug, Deserialize)]
pub struct OptimizeTasksRequest {
    pub max_assignments: Option<usize>,
    pub use_high_quality: Option<bool>,
}

/// Optimize tasks response
#[derive(Debug, Serialize)]
pub struct OptimizeTasksResponse {
    pub success: bool,
    pub assignments_made: usize,
    pub optimization_time_ms: u64,
    pub top_assignments: Vec<AssignmentView>,
    pub energy_improvement: f64,
}

#[derive(Debug, Serialize)]
pub struct AssignmentView {
    pub agent_id: String,
    pub agent_name: String,
    pub task_id: String,
    pub task_title: String,
    pub compatibility_score: f64,
}

/// Provider selection request
#[derive(Debug, Deserialize)]
pub struct SelectProviderRequest {
    pub request_complexity: f64,
    pub urgency: f64,
}

/// Provider selection response
#[derive(Debug, Serialize)]
pub struct SelectProviderResponse {
    pub selected_provider: String,
    pub confidence: f64,
    pub estimated_latency_ms: f64,
    pub alternatives: Vec<String>,
}

/// Partition rebalance request
#[derive(Debug, Deserialize)]
pub struct RebalanceRequest {
    pub dry_run: Option<bool>,
}

/// Partition rebalance response
#[derive(Debug, Serialize)]
pub struct RebalanceResponse {
    pub recommended_moves: usize,
    pub moves: Vec<MoveView>,
    pub optimization_time_ms: u64,
}

#[derive(Debug, Serialize)]
pub struct MoveView {
    pub agent_id: String,
    pub from_partition: i32,
    pub to_partition: i32,
    pub reason: String,
}

pub fn routes(
    state: Arc<AppState>,
) -> impl Filter<Extract = impl Reply, Error = Rejection> + Clone {
    let state_filter = warp::any().map(move || state.clone());

    // POST /api/quantum/optimize-tasks
    let optimize_tasks = warp::path!("api" / "quantum" / "optimize-tasks")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_optimize_tasks);

    // POST /api/quantum/select-provider
    let select_provider = warp::path!("api" / "quantum" / "select-provider")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_select_provider);

    // POST /api/quantum/rebalance-partition
    let rebalance = warp::path!("api" / "quantum" / "rebalance-partition")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_rebalance);

    // GET /api/quantum/stats
    let stats = warp::path!("api" / "quantum" / "stats")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_stats);

    optimize_tasks.or(select_provider).or(rebalance).or(stats)
}

async fn handle_optimize_tasks(
    req: OptimizeTasksRequest,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    use std::time::Instant;
    let start = Instant::now();
    
    // Fetch agents and tasks from database
    let agents = match queries::get_agents_by_partition(&state.db, state.partition_id, 1000).await {
        Ok(a) => a,
        Err(e) => {
            tracing::error!("Failed to fetch agents: {}", e);
            return Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })));
        }
    };
    
    let tasks = match queries::list_tasks(&state.db, Some("open"), 1000).await {
        Ok(t) => t,
        Err(e) => {
            tracing::error!("Failed to fetch tasks: {}", e);
            return Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })));
        }
    };
    
    tracing::info!("Optimizing {} agents × {} tasks", agents.len(), tasks.len());
    
    // Run optimization
    let optimizer = if req.use_high_quality.unwrap_or(false) {
        AgentTaskOptimizer::with_optimizer(
            crate::quantum::QuantumOptimizer::high_quality()
        )
    } else {
        AgentTaskOptimizer::new()
    };
    
    let result = optimizer.optimize(&agents, &tasks);
    let max_assignments = req.max_assignments.unwrap_or(10);
    
    // Build view models
    let top_assignments: Vec<AssignmentView> = result
        .assignments
        .iter()
        .take(max_assignments)
        .map(|a| {
            let agent_name = agents
                .iter()
                .find(|ag| ag.agent_id == a.agent_id)
                .map(|ag| ag.display_name.clone())
                .unwrap_or_default();
            
            let task_title = tasks
                .iter()
                .find(|t| t.task_id == a.task_id)
                .map(|t| t.title.clone())
                .unwrap_or_default();
            
            AssignmentView {
                agent_id: a.agent_id.clone(),
                agent_name,
                task_id: a.task_id.clone(),
                task_title,
                compatibility_score: a.compatibility_score,
            }
        })
        .collect();
    
    let response = OptimizeTasksResponse {
        success: true,
        assignments_made: result.assignments_made,
        optimization_time_ms: result.optimization_time_ms,
        top_assignments,
        energy_improvement: result.improvement,
    };
    
    tracing::info!(
        "Optimization complete: {} assignments in {}ms",
        response.assignments_made,
        response.optimization_time_ms
    );
    
    Ok(warp::reply::json(&response))
}

async fn handle_select_provider(
    req: SelectProviderRequest,
    _state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    // Mock providers (in real impl, fetch from config)
    let providers = vec![
        ProviderInfo {
            name: "openai".to_string(),
            quality_score: 95.0,
            cost_per_token: 0.03,
            avg_latency_ms: 250.0,
            queue_depth: 5,
            max_capacity: 100,
        },
        ProviderInfo {
            name: "anthropic".to_string(),
            quality_score: 98.0,
            cost_per_token: 0.04,
            avg_latency_ms: 300.0,
            queue_depth: 2,
            max_capacity: 100,
        },
        ProviderInfo {
            name: "groq".to_string(),
            quality_score: 85.0,
            cost_per_token: 0.01,
            avg_latency_ms: 50.0,
            queue_depth: 0,
            max_capacity: 200,
        },
    ];
    
    let selector = ProviderSelector::new();
    let result = selector.select_provider(
        &providers,
        req.request_complexity,
        req.urgency,
    );
    
    Ok(warp::reply::json(&SelectProviderResponse {
        selected_provider: result.selected_provider,
        confidence: result.confidence,
        estimated_latency_ms: result.estimated_latency_ms,
        alternatives: result.alternatives,
    }))
}

async fn handle_rebalance(
    req: RebalanceRequest,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let balancer = PartitionBalancer::new(2); // 2 partitions
    
    // Fetch agent IDs
    let agents = match queries::get_agents_by_partition(&state.db, state.partition_id, 1000).await {
        Ok(a) => a,
        Err(e) => {
            return Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })));
        }
    };
    
    let agent_ids: Vec<String> = agents.iter().map(|a| a.agent_id.clone()).collect();
    
    // Mock query affinity (in real impl, analyze query logs)
    let query_affinity: Vec<(usize, usize, f64)> = vec![];
    
    let result = balancer.optimize_partitions(&agent_ids, &query_affinity, state.partition_id);
    
    let moves: Vec<MoveView> = result
        .moves
        .into_iter()
        .map(|m| MoveView {
            agent_id: m.agent_id,
            from_partition: m.from_partition,
            to_partition: m.to_partition,
            reason: m.reason,
        })
        .collect();
    
    Ok(warp::reply::json(&RebalanceResponse {
        recommended_moves: result.total_moves,
        moves,
        optimization_time_ms: result.optimization_time_ms,
    }))
}

async fn handle_stats(_state: Arc<AppState>) -> Result<impl Reply, Rejection> {
    let optimizer = crate::quantum::QuantumOptimizer::new();
    
    Ok(warp::reply::json(&serde_json::json!({
        "quantum_optimizer": optimizer.stats(),
        "available_endpoints": [
            "POST /api/quantum/optimize-tasks",
            "POST /api/quantum/select-provider",
            "POST /api/quantum/rebalance-partition",
            "GET /api/quantum/stats"
        ],
        "algorithms": [
            "Simulated Annealing (Ising Model)",
            "Metropolis Criterion",
            "Parallel Optimization"
        ]
    })))
}

// Import needed types
use crate::db::models::{Agent, Task};
