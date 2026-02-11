use std::sync::Arc;
use warp::{Filter, Reply, Rejection};
use serde::{Deserialize, Serialize};
use crate::AppState;
use crate::db::{self, models::*};

pub fn routes(
    state: Arc<AppState>,
) -> impl Filter<Extract = impl Reply, Error = Rejection> + Clone {
    let state_filter = warp::any().map(move || state.clone());

    // GET /api/agents - List agents in this partition
    let list_agents = warp::path("api")
        .and(warp::path("agents"))
        .and(warp::get())
        .and(warp::query::<ListAgentsQuery>())
        .and(state_filter.clone())
        .and_then(handle_list_agents);

    // GET /api/agents/:id - Get specific agent
    let get_agent = warp::path("api")
        .and(warp::path("agents"))
        .and(warp::path::param::<String>())
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_get_agent);

    // POST /api/agents - Create new agent (assigned to this partition)
    let create_agent = warp::path("api")
        .and(warp::path("agents"))
        .and(warp::post())
        .and(warp::body::json())
        .and(state_filter.clone())
        .and_then(handle_create_agent);

    list_agents.or(get_agent).or(create_agent)
}

#[derive(Debug, Deserialize)]
struct ListAgentsQuery {
    limit: Option<i64>,
}

async fn handle_list_agents(
    query: ListAgentsQuery,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let limit = query.limit.unwrap_or(100);
    match db::queries::get_agents_by_partition(&state.db, state.partition_id, limit).await {
        Ok(agents) => Ok(warp::reply::json(&serde_json::json!({
            "agents": agents,
            "count": agents.len(),
            "partition": state.partition_id,
            "service": "warp"
        }))),
        Err(e) => {
            tracing::error!("Database error: {}", e);
            Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })))
        }
    }
}

async fn handle_get_agent(
    agent_id: String,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    match db::queries::get_agent_by_id(&state.db, &agent_id).await {
        Ok(Some(agent)) => Ok(warp::reply::json(&serde_json::json!({
            "agent": agent,
            "service": "warp"
        }))),
        Ok(None) => Ok(warp::reply::json(&serde_json::json!({
            "error": "not_found",
            "agent_id": agent_id
        }))),
        Err(e) => {
            tracing::error!("Database error: {}", e);
            Ok(warp::reply::json(&serde_json::json!({
                "error": "database_error",
                "message": e.to_string()
            })))
        }
    }
}

async fn handle_create_agent(
    body: CreateAgentReq,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let agent_id = format!("agt_warp_{}", uuid::Uuid::new_v4().to_string().replace("-", "").to_lowercase());
    
    match db::queries::create_agent(
        &state.db, 
        &agent_id, 
        &body.display_name, 
        &body.capabilities_tags,
        state.partition_id
    ).await {
        Ok(()) => Ok(warp::reply::json(&serde_json::json!({
            "agent_id": agent_id,
            "display_name": body.display_name,
            "partition": state.partition_id,
            "service": "warp",
            "status": "created"
        }))),
        Err(e) => {
            tracing::error!("Create agent error: {}", e);
            Ok(warp::reply::json(&serde_json::json!({
                "error": "create_failed",
                "message": e.to_string()
            })))
        }
    }
}
