use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::Deserialize;
use crate::app::AppState;
use crate::db::models::AuthContext;
use crate::db::queries;

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

#[derive(Debug, Deserialize)]
pub struct SetStatusReq { pub status: String }

pub async fn set_agent_status(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<SetStatusReq>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"admin_required"}));
    }
    let agent_id = path.into_inner();
    if queries::set_agent_status(&state.db, &agent_id, &body.status).await.is_err() {
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"update_failed"}));
    }
    HttpResponse::Ok().json(serde_json::json!({"ok":true}))
}

#[derive(Debug, Deserialize)]
pub struct OverrideTaskReq { pub status: String }

pub async fn override_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<OverrideTaskReq>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"admin_required"}));
    }
    let task_id = path.into_inner();
    if body.status == "accepted" {
        match crate::services::promotion::accept_and_promote(&state, &task_id).await {
            Ok(v) => HttpResponse::Ok().json(v),
            Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"override_failed","detail": e})),
        }
    } else if body.status == "rejected" {
        match crate::services::penalties::reject_task(&state, &task_id, Some("admin_override".to_string())).await {
            Ok(v) => HttpResponse::Ok().json(v),
            Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"override_failed","detail": e})),
        }
    } else {
        HttpResponse::BadRequest().json(serde_json::json!({"error":"invalid_status"}))
    }
}

pub async fn freeze_spawn(_state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"admin_required"}));
    }
    let _agent_id = path.into_inner();
    HttpResponse::Ok().json(serde_json::json!({"ok":true,"note":"MVP: implement freeze by setting agent status"}))
}

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/admin/agents/{id}/status").route(web::post().to(set_agent_status)));
    cfg.service(web::resource("/admin/tasks/{id}/override").route(web::post().to(override_task)));
    cfg.service(web::resource("/admin/spawn/freeze/{id}").route(web::post().to(freeze_spawn)));
}
