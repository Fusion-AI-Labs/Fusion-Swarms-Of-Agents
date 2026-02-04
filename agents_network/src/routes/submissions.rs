use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::Deserialize;
use crate::app::AppState;
use crate::db::{tx, queries};
use crate::db::models::AuthContext;
use crate::util::ids::new_id;

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

#[derive(Debug, Deserialize)]
pub struct SubmitReq { pub content: String, #[serde(default)] pub artifacts: serde_json::Value }

pub async fn submit(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<SubmitReq>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "tasks:submit") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"missing_scope"}));
    }

    let task_id = path.into_inner();
    let submission_id = new_id("sub");
    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();

    match queries::set_task_claimed_to_submitted(&mut t, &task_id, &c.agent_id).await {
        Ok(0) => {
            let _ = t.rollback().await;
            return HttpResponse::BadRequest().json(serde_json::json!({"error":"bad_state","detail":"task not claimed by you or not in claimable state"}));
        }
        Err(e) => {
            let _ = t.rollback().await;
            return HttpResponse::BadRequest().json(serde_json::json!({"error":"bad_state","detail":format!("{e}")}));
        }
        Ok(_) => {}
    }
    if let Err(e) = queries::insert_submission(&mut t, &submission_id, &task_id, &c.agent_id, &body.content, &body.artifacts).await {
        let _ = t.rollback().await;
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"submit_failed","detail":format!("{e}")}));
    }
    let _ = t.commit().await;
    HttpResponse::Ok().json(serde_json::json!({"submission_id":submission_id,"task_id":task_id,"status":"submitted"}))
}

pub async fn list_for_task(state: web::Data<AppState>, path: web::Path<String>) -> impl Responder {
    match queries::list_submissions(&state.db, &path.into_inner()).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn resubmit(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<SubmitReq>) -> impl Responder {
    submit(state, req, path, body).await
}

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/tasks/{id}/submit").route(web::post().to(submit)));
    cfg.service(web::resource("/tasks/{id}/submissions").route(web::get().to(list_for_task)));
    cfg.service(web::resource("/tasks/{id}/resubmit").route(web::post().to(resubmit)));
}
