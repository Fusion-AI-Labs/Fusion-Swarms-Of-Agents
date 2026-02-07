//! GenUI HTTP API — warp-based REST endpoints for the GenUI system.
//!
//! Endpoints:
//!   GET  /api/genui/health          -> {"ok": true}
//!   GET  /api/genui/components      -> full 59-component catalog
//!   POST /api/genui/analyze         -> content analysis from raw text
//!   POST /api/genui/layout          -> build DashboardSpec from analysis
//!   POST /api/genui/validate        -> validate a DashboardSpec

use warp::Filter;

use super::components::ComponentType;
use super::content_analyzer::ContentAnalyzer;
use super::layout_engine::LayoutEngine;
use super::protocol::{AnalyzeRequest, ApiResponse, LayoutRequest, ValidateRequest};
use super::validator::DashboardValidator;

// ── Server bootstrap ────────────────────────────────────────────

/// Start the GenUI warp server on the given port.
///
/// Binds to `0.0.0.0:{port}` and serves all GenUI routes with
/// permissive CORS headers for development/integration use.
pub async fn start_genui_api(port: u16) {
    let routes = genui_routes();

    let cors = warp::cors()
        .allow_any_origin()
        .allow_methods(vec!["GET", "POST", "OPTIONS"])
        .allow_headers(vec!["Content-Type", "Accept"]);

    let service = routes.with(cors);

    warp::serve(service).run(([0, 0, 0, 0], port)).await;
}

// ── Route composition ───────────────────────────────────────────

/// All GenUI routes composed together.
///
/// Can be mounted into a larger warp application via `.or()`.
pub fn genui_routes(
) -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    let health = health_route();
    let components = components_route();
    let analyze = analyze_route();
    let layout = layout_route();
    let validate = validate_route();

    health
        .or(components)
        .or(analyze)
        .or(layout)
        .or(validate)
}

// ── Individual route definitions ────────────────────────────────

/// GET /api/genui/health -> {"ok": true}
fn health_route() -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    warp::path!("api" / "genui" / "health")
        .and(warp::get())
        .and_then(handle_health)
}

/// GET /api/genui/components -> full component catalog (59 items)
fn components_route() -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    warp::path!("api" / "genui" / "components")
        .and(warp::get())
        .and_then(handle_components)
}

/// POST /api/genui/analyze -> content analysis from {"content": "..."}
fn analyze_route() -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    warp::path!("api" / "genui" / "analyze")
        .and(warp::post())
        .and(warp::body::json())
        .and_then(handle_analyze)
}

/// POST /api/genui/layout -> build DashboardSpec from LayoutRequest
fn layout_route() -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    warp::path!("api" / "genui" / "layout")
        .and(warp::post())
        .and(warp::body::json())
        .and_then(handle_layout)
}

/// POST /api/genui/validate -> validate a DashboardSpec
fn validate_route() -> impl Filter<Extract = impl warp::Reply, Error = warp::Rejection> + Clone {
    warp::path!("api" / "genui" / "validate")
        .and(warp::post())
        .and(warp::body::json())
        .and_then(handle_validate)
}

// ── Handler implementations ─────────────────────────────────────

async fn handle_health() -> Result<impl warp::Reply, warp::Rejection> {
    Ok(warp::reply::json(&serde_json::json!({"ok": true})))
}

async fn handle_components() -> Result<impl warp::Reply, warp::Rejection> {
    let catalog = ComponentType::all();
    Ok(warp::reply::json(&ApiResponse::ok(catalog)))
}

async fn handle_analyze(req: AnalyzeRequest) -> Result<impl warp::Reply, warp::Rejection> {
    let analysis = ContentAnalyzer::analyze(&req.content);
    Ok(warp::reply::json(&ApiResponse::ok(analysis)))
}

async fn handle_layout(req: LayoutRequest) -> Result<impl warp::Reply, warp::Rejection> {
    let spec = LayoutEngine::generate(
        &req.analysis,
        req.surfaces,
        req.title,
        req.theme,
    );
    Ok(warp::reply::json(&ApiResponse::ok(spec)))
}

async fn handle_validate(req: ValidateRequest) -> Result<impl warp::Reply, warp::Rejection> {
    let result = DashboardValidator::validate(&req.spec);
    Ok(warp::reply::json(&ApiResponse::ok(result)))
}
