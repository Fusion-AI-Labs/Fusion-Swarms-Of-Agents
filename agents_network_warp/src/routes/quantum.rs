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
    MultiObjectiveOptimizer,
    Objective,
    PredictiveOptimizer,
    OptimizationHistory,
};
use crate::db::queries;
use crate::cache::Cache;

#[derive(Debug, Deserialize)]
pub struct OptimizeTasksRequest {
    pub max_assignments: Option<usize>,
    pub skip_cache: Option<bool>,
}

#[derive(Debug, Serialize)]
pub struct OptimizeTasksResponse {
    pub success: bool,
    pub assignments_made: usize,
    pub optimization_time_ms: u64,
    pub top_assignments: Vec<AssignmentDetail>,
    pub energy_improvement: f64,
    pub cached: bool,
}

#[derive(Debug, Serialize)]
pub struct AssignmentDetail {
    pub agent_id: String,
    pub agent_name: String,
    pub task_id: String,
    pub task_title: String,
    pub compatibility_score: f64,
}

#[derive(Debug, Deserialize)]
pub struct SelectProviderRequest {
    pub providers: Vec<ProviderConfig>,
    pub request_complexity: f64, // 0.0 to 1.0
    pub urgency: f64,            // 0.0 to 1.0
}

#[derive(Debug, Deserialize)]
pub struct ProviderConfig {
    pub name: String,
    pub avg_latency_ms: f64,
    pub cost_per_1k_tokens: f64,
    pub success_rate: f64,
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

// Phase 5: Multi-objective optimization
#[derive(Debug, Deserialize)]
pub struct ParetoOptimizeRequest {
    pub max_assignments: Option<usize>,
    pub objectives: Option<Vec<String>>, // compatibility, cost, latency
    pub weights: Option<Vec<f64>>,
}

#[derive(Debug, Serialize)]
pub struct ParetoOptimizeResponse {
    pub solutions: Vec<ParetoSolutionView>,
    pub pareto_front_size: usize,
    pub total_solutions: usize,
    pub execution_time_ms: u64,
}

#[derive(Debug, Serialize)]
pub struct ParetoSolutionView {
    pub solution_id: usize,
    pub assignments: Vec<AssignmentView>,
    pub objective_scores: Vec<f64>,
    pub is_pareto_optimal: bool,
}

#[derive(Debug, Serialize)]
pub struct AssignmentView {
    pub agent_id: String,
    pub task_id: String,
    pub compatibility: f64,
    pub estimated_cost: f64,
    pub latency_ms: f64,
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

    // Phase 5: Multi-objective optimization
    let pareto_optimize = warp::path!("api" / "quantum" / "pareto-optimize")
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_pareto_optimize);

    // Phase 5: Predictive analytics
    let predict_workload = warp::path!("api" / "quantum" / "predict-workload")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_predict_workload);

    let forecast = warp::path!("api" / "quantum" / "forecast")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_forecast);

    // Phase 5: Optimization history
    let optimization_history = warp::path!("api" / "quantum" / "history")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_optimization_history);

    // Phase 5: Real-time metrics
    let realtime_metrics = warp::path!("api" / "quantum" / "realtime-metrics")
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_realtime_metrics);

    optimize_tasks
        .or(select_provider)
        .or(rebalance)
        .or(stats)
        .or(clear_cache)
        .or(cache_metrics)
        .or(pareto_optimize)
        .or(predict_workload)
        .or(forecast)
        .or(optimization_history)
        .or(realtime_metrics)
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
                "success": false,
                "error": format!("Database error: {}", e)
            })));
        }
    };
    
    let tasks = match queries::list_tasks(&state.db, Some("open"), 1000).await {
        Ok(t) => t,
        Err(e) => {
            tracing::error!("Failed to fetch tasks: {}", e);
            return Ok(warp::reply::json(&serde_json::json!({
                "success": false,
                "error": format!("Database error: {}", e)
            })));
        }
    };
    
    // Generate cache key
    let cache_key = Cache::optimization_key(state.partition_id, agents.len(), tasks.len());
    
    // Check cache unless skip_cache is true
    let skip_cache = req.skip_cache.unwrap_or(false);
    
    if !skip_cache {
        match state.cache.get::<serde_json::Value>(&cache_key).await {
            Ok(Some(cached_result)) => {
                tracing::info!("Cache hit for optimization: {}", cache_key);
                return Ok(warp::reply::json(&cached_result));
            }
            Ok(None) => {
                tracing::debug!("Cache miss for optimization: {}", cache_key);
            }
            Err(e) => {
                tracing::warn!("Cache error: {}", e);
            }
        }
    }
    
    // Run optimization
    let optimizer = AgentTaskOptimizer::new();
    let result = optimizer.optimize(&agents, &tasks);
    let max_assignments = req.max_assignments.unwrap_or(20);
    let top = optimizer.get_top_assignments(&result, max_assignments);
    
    // Build detailed response
    let mut assignments_detail = Vec::new();
    for assignment in &top {
        let agent_name = agents.iter()
            .find(|a| a.agent_id == assignment.agent_id)
            .map(|a| a.display_name.clone())
            .unwrap_or_else(|| "Unknown".to_string());
        
        let task_title = tasks.iter()
            .find(|t| t.task_id == assignment.task_id)
            .map(|t| t.title.clone())
            .unwrap_or_else(|| "Unknown".to_string());
        
        assignments_detail.push(AssignmentDetail {
            agent_id: assignment.agent_id.clone(),
            agent_name,
            task_id: assignment.task_id.clone(),
            task_title,
            compatibility_score: assignment.compatibility_score,
        });
    }
    
    let execution_time = start.elapsed().as_millis() as u64;
    
    let response = serde_json::json!({
        "success": true,
        "assignments_made": result.assignments_made,
        "optimization_time_ms": execution_time,
        "top_assignments": assignments_detail,
        "energy_improvement": result.improvement,
        "cached": false,
    });
    
    // Cache the result
    if let Err(e) = state.cache.set(&cache_key, &response, 300).await {
        tracing::warn!("Failed to cache result: {}", e);
    }
    
    // Record in optimization history
    let history = OptimizationHistory::new(state.db.clone());
    if let Err(e) = history.record(
        "agent_task",
        serde_json::json!({"max_assignments": max_assignments}),
        response.clone(),
        result.assignments_made as i32,
        Some(result.energy_after),
        execution_time as i32,
        false,
        state.partition_id,
    ).await {
        tracing::warn!("Failed to record optimization history: {}", e);
    }
    
    Ok(warp::reply::json(&response))
}

async fn handle_select_provider(
    req: SelectProviderRequest,
    _state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let providers: Vec<ProviderInfo> = req.providers.iter().map(|p| ProviderInfo {
        name: p.name.clone(),
        quality_score: p.success_rate * 100.0, // Convert to 0-100 scale
        cost_per_token: p.cost_per_1k_tokens / 1000.0, // Convert to per-token
        avg_latency_ms: p.avg_latency_ms,
        queue_depth: 0, // Default, not provided in request
        max_capacity: 100, // Default
    }).collect();
    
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
            "GET  /api/quantum/cache-metrics",
            "POST /api/quantum/pareto-optimize",
            "GET  /api/quantum/predict-workload",
            "GET  /api/quantum/forecast",
            "GET  /api/quantum/history",
            "GET  /api/quantum/realtime-metrics"
        ],
        "algorithms": [
            "Simulated Annealing (Ising Model)",
            "Metropolis Criterion",
            "Parallel Optimization (Rayon)",
            "Multi-Objective Pareto Optimization",
            "Predictive Workload Optimization"
        ],
        "caching": {
            "enabled": true,
            "backend": "Redis",
            "ttl_seconds": 300u64
        },
        "status": "operational"
    })))
}

async fn handle_clear_cache(_state: Arc<AppState>) -> Result<impl Reply, Rejection> {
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

// Phase 5: Multi-objective Pareto optimization handler
async fn handle_pareto_optimize(
    req: ParetoOptimizeRequest,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    use std::time::Instant;
    let start = Instant::now();
    
    // Build objectives based on request
    let objectives = match req.objectives.as_ref() {
        Some(obj_names) => {
            obj_names.iter().map(|name| match name.as_str() {
                "compatibility" => Objective::Compatibility,
                "cost" => Objective::Cost,
                "latency" => Objective::Latency,
                "load" => Objective::LoadBalance,
                _ => Objective::Compatibility,
            }).collect()
        }
        None => vec![Objective::Compatibility, Objective::Cost],
    };
    
    let weights = req.weights.unwrap_or_else(|| vec![0.6, 0.4]);
    
    // Create multi-objective optimizer
    let mo_optimizer = MultiObjectiveOptimizer::new(
        objectives.iter().zip(weights.iter()).map(|(obj, &w)| {
            crate::quantum::multi_objective::ObjectiveConfig {
                objective: *obj,
                weight: w,
                maximize: *obj == Objective::Compatibility,
            }
        }).collect()
    );
    
    // Generate sample solutions for demonstration
    // In production, these would come from actual optimization runs
    let num_solutions = 10;
    let mut solutions: Vec<Vec<f64>> = Vec::new();
    
    for i in 0..num_solutions {
        let compatibility = 0.5 + (i as f64 / num_solutions as f64) * 0.5;
        let cost = 1.0 - (i as f64 / num_solutions as f64) * 0.3;
        solutions.push(vec![compatibility, cost]);
    }
    
    // Find Pareto front
    let pareto_result = mo_optimizer.find_pareto_front(&solutions);
    
    let solutions_view: Vec<ParetoSolutionView> = pareto_result
        .solutions
        .iter()
        .map(|s| ParetoSolutionView {
            solution_id: s.solution_id,
            assignments: vec![], // Would populate with actual assignments
            objective_scores: s.objectives.clone(),
            is_pareto_optimal: s.is_pareto_optimal,
        })
        .collect();
    
    Ok(warp::reply::json(&serde_json::json!({
        "solutions": solutions_view,
        "pareto_front_size": pareto_result.pareto_front.len(),
        "total_solutions": pareto_result.solutions.len(),
        "execution_time_ms": start.elapsed().as_millis(),
        "objectives": objectives.iter().map(|o| format!("{:?}", o)).collect::<Vec<_>>(),
    })))
}

// Phase 5: Predictive workload handler
async fn handle_predict_workload(
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let predictor = PredictiveOptimizer::new(state.db.clone());
    
    match predictor.predict_next_hour().await {
        Ok(prediction) => {
            Ok(warp::reply::json(&serde_json::json!({
                "timestamp": prediction.timestamp.to_rfc3339(),
                "hour_of_day": prediction.hour_of_day,
                "day_of_week": prediction.day_of_week,
                "predicted_agent_queries": prediction.predicted_agent_queries,
                "predicted_task_count": prediction.predicted_task_count,
                "predicted_optimizations": prediction.predicted_optimizations,
                "confidence": prediction.confidence,
                "recommended_params": {
                    "temperature": prediction.recommended_params.temperature,
                    "iterations": prediction.recommended_params.iterations,
                    "parallel_instances": prediction.recommended_params.parallel_instances,
                    "cache_ttl_seconds": prediction.recommended_params.cache_ttl_seconds,
                    "precompute_scenarios": prediction.recommended_params.precompute_scenarios,
                }
            })))
        }
        Err(e) => {
            tracing::warn!("Prediction failed: {}", e);
            Ok(warp::reply::json(&serde_json::json!({
                "error": "prediction_failed",
                "message": e.to_string()
            })))
        }
    }
}

// Phase 5: Daily forecast handler
async fn handle_forecast(
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let predictor = PredictiveOptimizer::new(state.db.clone());
    
    match predictor.get_daily_forecast().await {
        Ok(forecast) => {
            let forecast_json: Vec<_> = forecast.iter().map(|f| {
                serde_json::json!({
                    "timestamp": f.timestamp.to_rfc3339(),
                    "hour": f.hour_of_day,
                    "predicted_queries": f.predicted_agent_queries,
                    "predicted_tasks": f.predicted_task_count,
                    "confidence": f.confidence,
                })
            }).collect();
            
            Ok(warp::reply::json(&serde_json::json!({
                "forecast": forecast_json,
                "hours_forecasted": forecast.len(),
            })))
        }
        Err(e) => {
            Ok(warp::reply::json(&serde_json::json!({
                "error": "forecast_failed",
                "message": e.to_string()
            })))
        }
    }
}

// Phase 5: Optimization history handler
async fn handle_optimization_history(
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let history = OptimizationHistory::new(state.db.clone());
    
    match history.get_stats(24).await {
        Ok(stats) => {
            Ok(warp::reply::json(&serde_json::json!({
                "last_24_hours": {
                    "total_optimizations": stats.total_optimizations,
                    "avg_execution_time_ms": stats.avg_execution_time_ms.unwrap_or(0.0),
                    "cache_hits": stats.cache_hits.unwrap_or(0),
                    "avg_energy_score": stats.avg_energy_score.unwrap_or(0.0),
                }
            })))
        }
        Err(e) => {
            Ok(warp::reply::json(&serde_json::json!({
                "error": "history_query_failed",
                "message": e.to_string()
            })))
        }
    }
}

// Phase 5: Real-time metrics handler
async fn handle_realtime_metrics(
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    // Get current cache metrics
    let cache_metrics = state.cache.metrics().to_metrics();
    
    // Get partition info
    let agent_count = match queries::get_agents_by_partition(&state.db, state.partition_id, 1).await {
        Ok(agents) => agents.len(),
        Err(_) => 0,
    };
    
    Ok(warp::reply::json(&serde_json::json!({
        "partition_id": state.partition_id,
        "agents_managed": agent_count,
        "cache": {
            "hit_rate": cache_metrics.hit_rate(),
            "total_operations": cache_metrics.total_operations(),
            "hits": cache_metrics.hits,
            "misses": cache_metrics.misses,
        },
        "timestamp": chrono::Utc::now().to_rfc3339(),
    })))
}
