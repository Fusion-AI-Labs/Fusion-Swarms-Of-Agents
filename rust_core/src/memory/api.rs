//! HTTP API — warp-based REST endpoints for the memory system.
//!
//! Endpoints:
//!   GET  /api/memory/search?query=...&project=...&limit=...
//!   GET  /api/memory/timeline?anchor=...&depth_before=...&depth_after=...
//!   POST /api/memory/observations/batch  { ids: [1,2,3] }
//!   POST /api/memory/save               { text: "...", title: "..." }
//!   GET  /api/memory/context?project=...
//!   GET  /api/memory/stats
//!   GET  /api/memory/sessions?project=...&limit=...
//!   GET  /api/memory/health

use std::sync::Arc;
use serde::{Deserialize, Serialize};
use warp::Filter;
use tracing::info;

use super::models::*;
use super::MemorySystem;

/// Start the memory API server on the configured port.
pub async fn start_api(system: Arc<MemorySystem>) -> Result<(), Box<dyn std::error::Error>> {
    let port = system.config.api_port;
    let sys = system.clone();

    // Health check
    let health = warp::path!("api" / "memory" / "health")
        .and(warp::get())
        .map(|| warp::reply::json(&serde_json::json!({"ok": true, "service": "fusion-memory"})));

    // Stats
    let sys_stats = sys.clone();
    let stats = warp::path!("api" / "memory" / "stats")
        .and(warp::get())
        .map(move || {
            match sys_stats.store.get_stats() {
                Ok(s) => warp::reply::json(&ApiResponse::ok(s)),
                Err(e) => warp::reply::json(&ApiResponse::<MemoryStats>::err(e)),
            }
        });

    // Search (Layer 1)
    let sys_search = sys.clone();
    let search = warp::path!("api" / "memory" / "search")
        .and(warp::get())
        .and(warp::query::<SearchQueryParams>())
        .map(move |params: SearchQueryParams| {
            let query = SearchQuery {
                query: params.query,
                project: params.project,
                obs_type: params.obs_type.map(|t| t.split(',').map(|s| s.trim().to_string()).collect()),
                limit: params.limit,
                offset: params.offset,
                order_by: params.order_by,
                ..Default::default()
            };
            match sys_search.search.search(&query) {
                Ok(results) => warp::reply::json(&ApiResponse::ok(results)),
                Err(e) => warp::reply::json(&ApiResponse::<SearchResults>::err(e)),
            }
        });

    // Timeline (Layer 2)
    let sys_timeline = sys.clone();
    let timeline = warp::path!("api" / "memory" / "timeline")
        .and(warp::get())
        .and(warp::query::<TimelineQueryParams>())
        .map(move |params: TimelineQueryParams| {
            let query = TimelineQuery {
                anchor: params.anchor,
                anchor_query: params.query,
                depth_before: params.depth_before,
                depth_after: params.depth_after,
                project: params.project,
            };
            match sys_timeline.timeline.get_timeline(&query) {
                Ok(items) => {
                    let formatted = sys_timeline.timeline.format_timeline(&items);
                    warp::reply::json(&ApiResponse::ok(TimelineResponse { items, formatted }))
                }
                Err(e) => warp::reply::json(&ApiResponse::<TimelineResponse>::err(e)),
            }
        });

    // Get observations by IDs (Layer 3)
    let sys_obs = sys.clone();
    let observations_batch = warp::path!("api" / "memory" / "observations" / "batch")
        .and(warp::post())
        .and(warp::body::json())
        .map(move |body: BatchObsRequest| {
            match sys_obs.store.get_observations_by_ids(&body.ids) {
                Ok(observations) => warp::reply::json(&ApiResponse::ok(observations)),
                Err(e) => warp::reply::json(&ApiResponse::<Vec<Observation>>::err(e)),
            }
        });

    // Save memory
    let sys_save = sys.clone();
    let save_memory = warp::path!("api" / "memory" / "save")
        .and(warp::post())
        .and(warp::body::json())
        .map(move |req: SaveMemoryRequest| {
            match sys_save.store.save_memory(&req) {
                Ok(id) => warp::reply::json(&ApiResponse::ok(SaveMemoryResponse { id })),
                Err(e) => warp::reply::json(&ApiResponse::<SaveMemoryResponse>::err(e)),
            }
        });

    // Context generation (uses settings for configurable injection)
    let sys_ctx = sys.clone();
    let context = warp::path!("api" / "memory" / "context")
        .and(warp::get())
        .and(warp::query::<ContextQueryParams>())
        .map(move |params: ContextQueryParams| {
            let project = params.project.as_deref().unwrap_or("fusion-swarms");
            let settings = sys_ctx.settings.get();
            match sys_ctx.context.build_context_with_settings(
                project,
                params.session_id.as_deref(),
                params.query.as_deref(),
                &settings,
            ) {
                Ok(ctx) => warp::reply::json(&ApiResponse::ok(ctx)),
                Err(e) => warp::reply::json(&ApiResponse::<MemoryContext>::err(e)),
            }
        });

    // Sessions list
    let sys_sessions = sys.clone();
    let sessions = warp::path!("api" / "memory" / "sessions")
        .and(warp::get())
        .and(warp::query::<SessionsQueryParams>())
        .map(move |params: SessionsQueryParams| {
            let limit = params.limit.unwrap_or(20);
            let offset = params.offset.unwrap_or(0);
            match sys_sessions.store.list_sessions(params.project.as_deref(), limit, offset) {
                Ok(sessions) => warp::reply::json(&ApiResponse::ok(sessions)),
                Err(e) => warp::reply::json(&ApiResponse::<Vec<Session>>::err(e)),
            }
        });

    // Create session
    let sys_create_sess = sys.clone();
    let create_session = warp::path!("api" / "memory" / "sessions")
        .and(warp::post())
        .and(warp::body::json())
        .map(move |input: CreateSessionInput| {
            match sys_create_sess.store.ensure_session(&input) {
                Ok(sid) => warp::reply::json(&ApiResponse::ok(serde_json::json!({"session_id": sid}))),
                Err(e) => warp::reply::json(&ApiResponse::<serde_json::Value>::err(e)),
            }
        });

    // Store observation
    let sys_store_obs = sys.clone();
    let store_observation = warp::path!("api" / "memory" / "observations")
        .and(warp::post())
        .and(warp::body::json())
        .map(move |input: StoreObservationInput| {
            match sys_store_obs.store.store_observation(&input) {
                Ok(id) => warp::reply::json(&ApiResponse::ok(serde_json::json!({"id": id}))),
                Err(e) => warp::reply::json(&ApiResponse::<serde_json::Value>::err(e)),
            }
        });

    // Complete a session
    let sys_complete = sys.clone();
    let complete_session = warp::path!("api" / "memory" / "sessions" / String / "complete")
        .and(warp::post())
        .map(move |session_id: String| {
            match sys_complete.store.complete_session(&session_id, super::models::SessionStatus::Completed) {
                Ok(()) => warp::reply::json(&ApiResponse::ok(
                    serde_json::json!({"session_id": session_id, "status": "completed"})
                )),
                Err(e) => warp::reply::json(&ApiResponse::<serde_json::Value>::err(e)),
            }
        });

    // Get settings
    let sys_get_settings = sys.clone();
    let get_settings = warp::path!("api" / "memory" / "settings")
        .and(warp::get())
        .map(move || {
            let settings = sys_get_settings.settings.get();
            warp::reply::json(&ApiResponse::ok(settings))
        });

    // Update settings (full replace)
    let sys_put_settings = sys.clone();
    let put_settings = warp::path!("api" / "memory" / "settings")
        .and(warp::put())
        .and(warp::body::json())
        .map(move |new_settings: super::settings::MemorySettings| {
            match sys_put_settings.settings.update(new_settings.clone()) {
                Ok(()) => warp::reply::json(&ApiResponse::ok(new_settings)),
                Err(e) => warp::reply::json(&ApiResponse::<super::settings::MemorySettings>::err(e)),
            }
        });

    // Merge partial settings
    let sys_patch_settings = sys.clone();
    let patch_settings = warp::path!("api" / "memory" / "settings")
        .and(warp::patch())
        .and(warp::body::json())
        .map(move |partial: serde_json::Value| {
            match sys_patch_settings.settings.merge(partial) {
                Ok(merged) => warp::reply::json(&ApiResponse::ok(merged)),
                Err(e) => warp::reply::json(&ApiResponse::<super::settings::MemorySettings>::err(e)),
            }
        });

    // Combine all routes
    let cors = warp::cors()
        .allow_any_origin()
        .allow_methods(vec!["GET", "POST", "PUT", "PATCH", "OPTIONS"])
        .allow_headers(vec!["Content-Type", "Accept"]);

    let routes = health
        .or(stats)
        .or(search)
        .or(timeline)
        .or(observations_batch)
        .or(save_memory)
        .or(context)
        .or(sessions)
        .or(create_session)
        .or(store_observation)
        .or(complete_session)
        .or(get_settings)
        .or(put_settings)
        .or(patch_settings)
        .with(cors);

    info!(port = port, "Fusion Memory API starting");
    warp::serve(routes).run(([127, 0, 0, 1], port)).await;

    Ok(())
}

// ── Query parameter structs ──────────────────────────────────────

#[derive(Debug, Deserialize)]
pub struct SearchQueryParams {
    pub query: Option<String>,
    pub project: Option<String>,
    pub obs_type: Option<String>,
    pub limit: Option<i64>,
    pub offset: Option<i64>,
    pub order_by: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct TimelineQueryParams {
    pub anchor: Option<i64>,
    pub query: Option<String>,
    pub depth_before: Option<i64>,
    pub depth_after: Option<i64>,
    pub project: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct BatchObsRequest {
    pub ids: Vec<i64>,
}

#[derive(Debug, Serialize)]
pub struct SaveMemoryResponse {
    pub id: i64,
}

#[derive(Debug, Serialize)]
pub struct TimelineResponse {
    pub items: Vec<TimelineItem>,
    pub formatted: String,
}

#[derive(Debug, Deserialize)]
pub struct ContextQueryParams {
    pub project: Option<String>,
    pub session_id: Option<String>,
    pub query: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct SessionsQueryParams {
    pub project: Option<String>,
    pub limit: Option<i64>,
    pub offset: Option<i64>,
}
