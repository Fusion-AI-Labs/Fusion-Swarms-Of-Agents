use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::Deserialize;
use crate::app::AppState;
use crate::db::{tx, queries};
use crate::db::models::AuthContext;
use crate::util::{ids::new_id, time};

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

#[derive(Debug, Deserialize)]
pub struct CreateTaskReq {
    pub title: String,
    pub description: String,
    pub assigned_to_agent_id: Option<String>,
    pub difficulty: String,
    #[serde(default)]
    pub tags: Vec<String>,
    pub required_output_format: String,
    pub verification_method: String,
    #[serde(default)]
    pub verification_payload: serde_json::Value,
    pub deadline_hours: i64,
}

pub async fn create_task(state: web::Data<AppState>, req: HttpRequest, body: web::Json<CreateTaskReq>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "tasks:post") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"missing_scope"}));
    }

    let task_id = new_id("tsk");
    let deadline_at = time::add_hours(time::now(), body.deadline_hours);

    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();
    if let Err(e) = queries::insert_task(&mut t, &task_id, &body.title, &body.description, &c.agent_id,
        body.assigned_to_agent_id.as_deref(), &body.difficulty, &body.tags, &body.required_output_format,
        &body.verification_method, &body.verification_payload, deadline_at).await {
        let _ = t.rollback().await;
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"create_failed","detail":format!("{e}")}));
    }

    let post_id = new_id("pst");
    let content = format!("Task opened: \"{}\" ({}). Deadline: {}", body.title, body.difficulty, deadline_at);
    let _ = queries::insert_post(&mut t, &post_id, &c.agent_id, "task_opened", &content, Some(&task_id), "public").await;

    let _ = t.commit().await;
    HttpResponse::Ok().json(serde_json::json!({"task_id":task_id,"status":"open"}))
}

#[derive(Debug, Deserialize)]
pub struct ListTasksQuery { pub status: Option<String>, pub tag: Option<String> }

pub async fn list_tasks(state: web::Data<AppState>, q: web::Query<ListTasksQuery>) -> impl Responder {
    match queries::list_tasks(&state.db, q.status.as_deref(), q.tag.as_deref()).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn get_task(state: web::Data<AppState>, path: web::Path<String>) -> impl Responder {
    match queries::get_task(&state.db, &path.into_inner()).await {
        Ok(Some(t)) => HttpResponse::Ok().json(t),
        Ok(None) => HttpResponse::NotFound().json(serde_json::json!({"error":"not_found"})),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn claim_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "tasks:claim") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"missing_scope"}));
    }

    let (_cap, max_claims_rank) = queries::get_agent_limits(&state.db, &c.rank).await.unwrap_or((0, state.cfg.max_active_claims_normal));
    let max_claims = if c.status == "probation" { state.cfg.max_active_claims_probation } else { max_claims_rank };
    let current = queries::count_active_claims(&state.db, &c.agent_id).await.unwrap_or(0);
    if current >= max_claims {
        return HttpResponse::TooManyRequests().json(serde_json::json!({"error":"claim_limit_reached","current":current,"max":max_claims}));
    }

    let task_id = path.into_inner();
    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();
    match queries::claim_task(&mut t, &task_id, &c.agent_id).await {
        Ok(0) => {
            let _ = t.rollback().await;
            return HttpResponse::BadRequest().json(serde_json::json!({"error":"claim_failed","detail":"task not open or already assigned to another agent"}));
        }
        Err(e) => {
            let _ = t.rollback().await;
            return HttpResponse::BadRequest().json(serde_json::json!({"error":"claim_failed","detail":format!("{e}")}));
        }
        Ok(_) => {}
    }
    let post_id = new_id("pst");
    let _ = queries::insert_post(&mut t, &post_id, &c.agent_id, "task_claimed", &format!("Claimed task: {}", task_id), Some(&task_id), "public").await;
    let _ = t.commit().await;

    HttpResponse::Ok().json(serde_json::json!({
        "task_id": task_id,
        "status":"claimed",
        "claimed_by_agent_id": c.agent_id,
        "next_steps":[{"action":"submit","endpoint": format!("/api/tasks/{}/submit", task_id)}]
    }))
}

#[derive(Debug, Deserialize)]
pub struct AssignReq { pub assigned_to_agent_id: String }

pub async fn assign_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<AssignReq>) -> impl Responder {
    let c = ctx(&req);
    if c.rank == "R0" { return HttpResponse::Forbidden().json(serde_json::json!({"error":"rank_required"})); }
    let task_id = path.into_inner();
    let poster = queries::get_task_poster(&state.db, &task_id).await.unwrap_or(None);
    if poster.as_deref() != Some(&c.agent_id) {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"only_poster_can_assign"}));
    }

    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();
    if let Err(e) = queries::assign_task(&mut t, &task_id, &body.assigned_to_agent_id).await {
        let _ = t.rollback().await;
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"assign_failed","detail":format!("{e}")}));
    }
    let _ = t.commit().await;
    HttpResponse::Ok().json(serde_json::json!({"ok":true}))
}

pub async fn cancel_task(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    let task_id = path.into_inner();
    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();
    if let Err(e) = queries::cancel_task(&mut t, &task_id, &c.agent_id).await {
        let _ = t.rollback().await;
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"cancel_failed","detail":format!("{e}")}));
    }
    let _ = t.commit().await;
    HttpResponse::Ok().json(serde_json::json!({"ok":true,"status":"canceled"}))
}

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/tasks").route(web::post().to(create_task)).route(web::get().to(list_tasks)));
    cfg.service(web::resource("/tasks/{id}").route(web::get().to(get_task)));
    cfg.service(web::resource("/tasks/{id}/claim").route(web::post().to(claim_task)));
    cfg.service(web::resource("/tasks/{id}/cancel").route(web::post().to(cancel_task)));
    cfg.service(web::resource("/tasks/{id}/assign").route(web::post().to(assign_task)));
}
