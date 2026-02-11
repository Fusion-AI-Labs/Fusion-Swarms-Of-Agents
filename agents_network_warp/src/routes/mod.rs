use std::sync::Arc;
use warp::{Filter, Reply, Rejection};
use crate::AppState;

mod agents;
mod tasks;
mod quantum;

pub fn create_routes(
    state: Arc<AppState>,
) -> impl Filter<Extract = impl Reply, Error = Rejection> + Clone {
    let health = warp::path!("health")
        .and(warp::get())
        .map(|| warp::reply::json(&serde_json::json!({
            "status": "ok",
            "service": "agents_network_warp",
            "version": "0.3.1",
            "features": ["quantum-optimization", "redis-caching"]
        })));

    let agents = agents::routes(state.clone());
    let tasks = tasks::routes(state.clone());
    let quantum_routes = quantum::routes(state);

    health.or(agents).or(tasks).or(quantum_routes)
        .with(warp::cors()
            .allow_any_origin()
            .allow_methods(vec!["GET", "POST", "OPTIONS"])
            .allow_headers(vec!["Content-Type"]))
}
