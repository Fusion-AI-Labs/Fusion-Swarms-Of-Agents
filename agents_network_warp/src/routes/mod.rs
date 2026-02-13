use std::sync::Arc;
use warp::{Filter, Reply, Rejection};
use crate::AppState;

mod agents;
mod tasks;
mod quantum;

pub fn create_routes(
    state: Arc<AppState>,
) -> impl Filter<Extract = impl Reply, Error = Rejection> + Clone {
    // Root route - welcome page
    let root = warp::path::end()
        .and(warp::get())
        .map(|| {
            warp::reply::html(r#"
<!DOCTYPE html>
<html>
<head>
    <title>Quantum Optimizer v0.5.0</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; }
        h1 { color: #2563eb; }
        .endpoint { background: #f3f4f6; padding: 10px; margin: 10px 0; border-radius: 5px; }
        code { background: #e5e7eb; padding: 2px 6px; border-radius: 3px; }
        .status { color: #059669; font-weight: bold; }
    </style>
</head>
<body>
    <h1>🚀 Quantum Optimizer v0.5.0</h1>
    <p class="status">✅ System Operational</p>
    
    <h2>Quick Links</h2>
    <ul>
        <li><a href="/health">Health Check</a></li>
        <li><a href="/api/quantum/stats">System Stats</a></li>
        <li><a href="/api/quantum/cache-metrics">Cache Metrics</a></li>
        <li><a href="/api/quantum/realtime-metrics">Real-time Metrics</a></li>
    </ul>
    
    <h2>API Endpoints</h2>
    <div class="endpoint"><code>POST /api/quantum/optimize-tasks</code> - Agent-task assignment</div>
    <div class="endpoint"><code>POST /api/quantum/select-provider</code> - LLM provider selection</div>
    <div class="endpoint"><code>POST /api/quantum/rebalance-partition</code> - Partition optimization</div>
    <div class="endpoint"><code>POST /api/quantum/pareto-optimize</code> - Multi-objective optimization</div>
    <div class="endpoint"><code>GET /api/quantum/predict-workload</code> - Workload prediction</div>
    <div class="endpoint"><code>GET /api/quantum/forecast</code> - 24-hour forecast</div>
    <div class="endpoint"><code>GET /api/quantum/history</code> - Optimization history</div>
    
    <h2>Documentation</h2>
    <p>See <code>QUANTUM_OPTIMIZER_DOCUMENTATION.md</code> for complete documentation.</p>
    
    <hr>
    <p><small>GOD Agents Network | Built with Rust + Warp</small></p>
</body>
</html>
"#)
        });

    let health = warp::path!("health")
        .and(warp::get())
        .map(|| warp::reply::json(&serde_json::json!({
            "status": "ok",
            "service": "agents_network_warp",
            "version": "0.5.0",
            "features": ["quantum-optimization", "redis-caching", "pareto-optimization", "predictive-analytics"]
        })));

    let agents = agents::routes(state.clone());
    let tasks = tasks::routes(state.clone());
    let quantum_routes = quantum::routes(state);

    root.or(health).or(agents).or(tasks).or(quantum_routes)
        .with(warp::cors()
            .allow_any_origin()
            .allow_methods(vec!["GET", "POST", "OPTIONS"])
            .allow_headers(vec!["Content-Type"]))
}
