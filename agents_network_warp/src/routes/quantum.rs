//! Quantum Optimizer API Routes with Redis Caching

use std::sync::Arc;
use std::collections::HashMap;
use warp::{Filter, Reply, Rejection};
use serde::{Deserialize, Serialize};
use crate::AppState;
use crate::quantum::{
    AgentTaskOptimizer, 
    PartitionBalancer,
    ProviderSelector,
    ProviderInfo,
    Assignment,
    AssignmentOptimization,
    QueryAffinity,
};
use crate::db::queries;
use crate::cache::Cache;

#[derive(Debug, Deserialize)]
pub struct OptimizeTasksRequest {
    pub max_assignments: Option<usize>,
    pub use_high_quality: Option<bool>,
    pub skip_cache: Option<bool>,
}

#[derive(Debug, Serialize)]
pub struct OptimizeTasksResponse {
    pub success: bool,
    pub assignments_made: usize,
    pub optimization_time_ms: u64,
    pub top_assignments: Vec<AssignmentView>,
    pub energy_improvement: f64,
    pub cached: bool,
}

#[derive(Debug, Serialize)]
pub struct AssignmentView {
    pub agent_id: String,
    pub agent_name: String,
    pub task_id: String,
    pub task_title: String,
    pub compatibility_score: f64,
}

#[derive(Debug, Deserialize)]
pub struct SelectProviderRequest {
    pub request_complexity: f64,
    pub urgency: f64,
}

#[derive(Debug, Serialize)]
pub struct SelectProviderResponse {
    pub selected_provider: String,
    pub confidence: f64,
    pub estimated_latency_ms: f64,
    pub alternatives: Vec<String>,
}

#[derive(Debug, Deserialize)]
pub struct RebalanceRequest {
    pub dry_run: Option<bool>,
}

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

    let optimize_tasks = warp::path!("api" / "quantum" / "optimize-tasks")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_optimize_tasks);

    let select_provider = warp::path!("api" / "quantum" / "select-provider")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_select_provider);

    let rebalance = warp::path!("api" / "quantum" / "rebalance-partition")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_rebalance);

    let stats = warp::path!("api" / "quantum" / "stats")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_stats);

    let clear_cache = warp::path!("api" / "quantum" / "clear-cache")
        .and(warp::post())
        .and(state_filter.clone())
        .and_then(handle_clear_cache);

    let cache_metrics = warp::path!("api" / "quantum" / "cache-metrics")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_cache_metrics);

    optimize_tasks
        .or(select_provider)
        .or(rebalance)
        .or(stats)
        .or(clear_cache)
        .or(cache_metrics)
}

async fn handle_optimize_tasks(
    req: OptimizeTasksRequest,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    use std::time::Instant;
    let start = Instant::now();
    
    // Fetch agents and tasks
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
    
    let agent_count = agents.len();
    let task_count = tasks.len();
    
    // Check cache first (unless skip_cache is true)
    let cache_key = Cache::optimization_key(state.partition_id, agent_count, task_count);
    let mut cached = false;
    
    if !req.skip_cache.unwrap_or(false) {
        match state.cache.get::<AssignmentOptimization>(&cache_key).await {
            Ok(Some(cached_result)) => {
                tracing::info!("Cache hit for optimization: {}", cache_key);
                
                let max_assignments = req.max_assignments.unwrap_or(10);
                let top = AgentTaskOptimizer::new().get_top_assignments(&cached_result, max_assignments);
                
                let top_assignments: Vec<AssignmentView> = top
                    .into_iter()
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
                            agent_id: a.agent_id,
                            agent_name,
                            task_id: a.task_id,
                            task_title,
                            compatibility_score: a.compatibility_score,
                        }
                    })
                    .collect();
                
                let response = OptimizeTasksResponse {
                    success: true,
                    assignments_made: cached_result.assignments_made,
                    optimization_time_ms: 0, // From cache
                    top_assignments,
                    energy_improvement: cached_result.improvement,
                    cached: true,
                };
                
                return Ok(warp::reply::json(&response));
            }
            Ok(None) => {
                tracing::info!("Cache miss for optimization: {}", cache_key);
            }
            Err(e) => {
                tracing::warn!("Cache error: {}", e);
            }
        }
    }
    
    // Run optimization
    let optimizer = if req.use_high_quality.unwrap_or(false) {
        AgentTaskOptimizer::with_optimizer(
            crate::quantum::QuantumOptimizer::high_quality()
        )
    } else {
        AgentTaskOptimizer::new()
    };
    
    let result = optimizer.optimize(&agents, &tasks);
    
    // Cache the result (5 minute TTL)
    if let Err(e) = state.cache.set(&cache_key, &result, 300u64).await {
        tracing::warn!("Failed to cache result: {}", e);
    }
    
    let max_assignments = req.max_assignments.unwrap_or(10);
    let top = optimizer.get_top_assignments(&result, max_assignments);
    
    let top_assignments: Vec<AssignmentView> = top
        .into_iter()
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
                agent_id: a.agent_id,
                agent_name,
                task_id: a.task_id,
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
        cached: false,
    };
    
    let duration = start.elapsed().as_millis() as u64;
    tracing::info!(
        "API response in {}ms (optimization took {}ms, cached: false)",
        duration,
        response.optimization_time_ms
    );
    
    Ok(warp::reply::json(&response))
}

async fn handle_select_provider(
    req: SelectProviderRequest,
    _state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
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
    _req: RebalanceRequest,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    use std::time::{Duration, Instant};
    let start = Instant::now();
    
    let balancer = PartitionBalancer::new(2);
    
    // Get all agents across all partitions for global optimization
    let agents = match queries::get_all_agents(&state.db, 1000).await {
        Ok(a) => a,
        Err(e) => {
            return Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })));
        }
    };
    
    // Get query logs for affinity analysis (last 24 hours)
    let since = chrono::Utc::now() - Duration::from_secs(24 * 60 * 60);
    let query_logs = match queries::get_query_logs_for_affinity(&state.db, since, None).await {
        Ok(logs) => logs,
        Err(e) => {
            tracing::warn!("Failed to fetch query logs: {}", e);
            vec![]
        }
    };
    
    // Convert query logs to affinity format
    let mut query_log_entries: Vec<(String, Vec<String>)> = Vec::new();
    for log in &query_logs {
        if let Some(ref agent_ids) = log.result_agent_ids {
            if agent_ids.len() >= 2 {
                query_log_entries.push((log.query_id.to_string(), agent_ids.clone()));
            }
        }
    }
    
    // Analyze query affinity
    let query_affinity = if query_log_entries.is_empty() {
        // Use mock affinity for demonstration if no real data
        tracing::info!("No query log data found, using mock affinity");
        let agent_ids: Vec<String> = agents.iter().map(|a| a.agent_id.clone()).collect();
        PartitionBalancer::mock_query_affinity(&agent_ids)
    } else {
        balancer.analyze_query_affinity(&query_log_entries)
    };
    
    // Get agent load metrics for load-based placement
    let load_metrics = match queries::get_agent_load_metrics(&state.db, state.partition_id).await {
        Ok(metrics) => metrics,
        Err(e) => {
            tracing::warn!("Failed to fetch load metrics: {}", e);
            vec![]
        }
    };
    
    // Build load map for each partition
    let mut partition_loads: HashMap<i32, Vec<f64>> = HashMap::new();
    for agent in &agents {
        let load = load_metrics
            .iter()
            .find(|m| m.agent_id == agent.agent_id)
            .map(|m| m.load_score)
            .unwrap_or(0.0);
        
        partition_loads
            .entry(agent.partition_id)
            .or_insert_with(Vec::new)
            .push(load);
    }
    
    // Calculate average load per partition
    let avg_loads: Vec<f64> = (0..2)
        .map(|pid| {
            let loads = partition_loads.get(&pid).map(|v| v.as_slice()).unwrap_or(&[]);
            if loads.is_empty() {
                0.0
            } else {
                loads.iter().sum::<f64>() / loads.len() as f64
            }
        })
        .collect();
    
    let agent_ids: Vec<String> = agents.iter().map(|a| a.agent_id.clone()).collect();
    
    let result = balancer.optimize_partitions(
        &agent_ids, 
        &query_affinity, 
        state.partition_id, 
        Some(&avg_loads)
    );
    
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
    
    Ok(warp::reply::json(&serde_json::json!({
        "recommended_moves": result.total_moves,
        "moves": moves,
        "optimization_time_ms": result.optimization_time_ms,
        "query_affinity_pairs": query_affinity.len(),
        "cross_partition_queries": {
            "current": result.current_cross_partition_queries,
            "estimated_after": result.estimated_cross_partition_queries,
            "improvement": result.estimated_improvement
        },
        "partition_loads": avg_loads,
        "using_real_data": !query_log_entries.is_empty()
    })))
}

async fn handle_stats(state: Arc<AppState>) -> Result<impl Reply, Rejection> {
    let optimizer = crate::quantum::QuantumOptimizer::new();
    
    // Test Redis connection
    let redis_status = match state.cache.get::<String>("test").await {
        Ok(_) => "connected",
        Err(_) => "error",
    };
    
    Ok(warp::reply::json(&serde_json::json!({
        "quantum_optimizer": optimizer.stats(),
        "redis_status": redis_status,
        "available_endpoints": [
            "POST /api/quantum/optimize-tasks",
            "POST /api/quantum/select-provider",
            "POST /api/quantum/rebalance-partition",
            "GET  /api/quantum/stats",
            "POST /api/quantum/clear-cache",
            "GET  /api/quantum/cache-metrics"
        ],
        "algorithms": [
            "Simulated Annealing (Ising Model)",
            "Metropolis Criterion",
            "Parallel Optimization (Rayon)"
        ],
        "caching": {
            "enabled": true,
            "backend": "Redis",
            "ttl_seconds": 300u64
        },
        "status": "operational"
    })))
}

async fn handle_clear_cache(state: Arc<AppState>) -> Result<impl Reply, Rejection> {
    // This would clear all quantum optimization cache keys
    // For now, just return success
    Ok(warp::reply::json(&serde_json::json!({
        "success": true,
        "message": "Cache clear not fully implemented - restart container to clear"
    })))
}

async fn handle_cache_metrics(state: Arc<AppState>) -> Result<impl Reply, Rejection> {
    let metrics = state.cache.metrics().to_metrics();
    
    Ok(warp::reply::json(&serde_json::json!({
        "cache_metrics": {
            "hits": metrics.hits,
            "misses": metrics.misses,
            "sets": metrics.sets,
            "deletes": metrics.deletes,
            "errors": metrics.errors,
            "hit_rate": metrics.hit_rate(),
            "total_operations": metrics.total_operations(),
        },
        "hit_rate_percentage": format!("{:.1}%", metrics.hit_rate() * 100.0),
    })))
}
