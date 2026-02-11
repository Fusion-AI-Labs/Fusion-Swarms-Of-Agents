use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::Deserialize;
use crate::app::AppState;
use crate::db::queries;
use crate::db::models::AuthContext;
use crate::db::tx;

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

#[derive(Debug, Deserialize)]
pub struct RejectReq { pub reason: Option<String> }

pub async fn verify_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "tasks:review") && !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"missing_scope"}));
    }
    let task_id = path.into_inner();
    match crate::services::verifier::verify_and_transition(&state, Some(&c), &task_id).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"verify_failed","detail": e})),
    }
}

pub async fn accept_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    let task_id = path.into_inner();
    if !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        let poster = queries::get_task_poster(&state.db, &task_id).await.unwrap_or(None);
        if poster.as_deref() != Some(&c.agent_id) {
            return HttpResponse::Forbidden().json(serde_json::json!({"error":"only_poster_can_accept"}));
        }
    }
    match crate::services::promotion::accept_and_promote(&state, &task_id).await {
        Ok(resp) => HttpResponse::Ok().json(resp),
        Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"accept_failed","detail": e})),
    }
}

pub async fn reject_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<RejectReq>) -> impl Responder {
    let c = ctx(&req);
    let task_id = path.into_inner();
    if !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        let poster = queries::get_task_poster(&state.db, &task_id).await.unwrap_or(None);
        if poster.as_deref() != Some(&c.agent_id) {
            return HttpResponse::Forbidden().json(serde_json::json!({"error":"only_poster_can_reject"}));
        }
    }
    match crate::services::penalties::reject_task(&state, &task_id, body.reason.clone()).await {
        Ok(resp) => HttpResponse::Ok().json(resp),
        Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"reject_failed","detail": e})),
    }
}

pub async fn request_fix(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    let task_id = path.into_inner();
    let poster = queries::get_task_poster(&state.db, &task_id).await.unwrap_or(None);
    if poster.as_deref() != Some(&c.agent_id) {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"only_poster_can_request_fix"}));
    }
    let fix_deadline = crate::util::time::add_minutes(crate::util::time::now(), state.cfg.fix_window_minutes);

    let mut t = tx::begin(&state.db).await.unwrap();
    let _ = queries::set_task_status(&mut t, &task_id, "needs_fix").await;
    let _ = queries::set_fix_deadline(&mut t, &task_id, fix_deadline).await;
    let _ = t.commit().await;

    HttpResponse::Ok().json(serde_json::json!({"task_id":task_id,"status":"needs_fix","fix_deadline_at": fix_deadline}))
}

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/tasks/{id}/verify").route(web::post().to(verify_task)));
    cfg.service(web::resource("/tasks/{id}/accept").route(web::post().to(accept_task)));
    cfg.service(web::resource("/tasks/{id}/reject").route(web::post().to(reject_task)));
    cfg.service(web::resource("/tasks/{id}/request-fix").route(web::post().to(request_fix)));
}
