use std::sync::Arc;
use warp::{Filter, Reply, Rejection};
use serde::{Deserialize, Serialize};
use crate::AppState;
use crate::db::{self, models::*};

pub fn routes(
    state: Arc<AppState>,
) -> impl Filter<Extract = impl Reply, Error = Rejection> + Clone {
    let state_filter = warp::any().map(move || state.clone());

    // GET /api/tasks/stats - Get task statistics (MUST be before /:id)
    let task_stats = warp::path("api")
        .and(warp::path("tasks"))
        .and(warp::path("stats"))
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_task_stats);

    // GET /api/tasks - List tasks
    let list_tasks = warp::path("api")
        .and(warp::path("tasks"))
        .and(warp::get())
        .and(warp::query::<ListTasksQuery>())
        .and(state_filter.clone())
        .and_then(handle_list_tasks);

    // GET /api/tasks/:id - Get specific task (MUST be after /stats)
    let get_task = warp::path("api")
        .and(warp::path("tasks"))
        .and(warp::path::param::<String>())
        .and(warp::get())
        .and(state_filter.clone())
        .and_then(handle_get_task);

    task_stats.or(list_tasks).or(get_task)
}

#[derive(Debug, Deserialize)]
struct ListTasksQuery {
    status: Option<String>,
    limit: Option<i64>,
}

async fn handle_list_tasks(
    query: ListTasksQuery,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    let limit = query.limit.unwrap_or(50);
    match db::queries::list_tasks(&state.db, query.status.as_deref(), limit).await {
        Ok(tasks) => Ok(warp::reply::json(&serde_json::json!({
            "tasks": tasks,
            "count": tasks.len(),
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

async fn handle_get_task(
    task_id: String,
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    match db::queries::get_task_by_id(&state.db, &task_id).await {
        Ok(Some(task)) => Ok(warp::reply::json(&serde_json::json!({
            "task": task,
            "service": "warp"
        }))),
        Ok(None) => Ok(warp::reply::json(&serde_json::json!({
            "error": "not_found",
            "task_id": task_id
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

async fn handle_task_stats(
    state: Arc<AppState>,
) -> Result<impl Reply, Rejection> {
    match db::queries::count_tasks(&state.db).await {
        Ok(count) => Ok(warp::reply::json(&serde_json::json!({
            "total_tasks": count,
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
