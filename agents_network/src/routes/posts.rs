use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::Deserialize;
use crate::app::AppState;
use crate::db::queries;
use crate::db::models::AuthContext;
use crate::util::ids::new_id;

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

#[derive(Debug, Deserialize)]
pub struct CreatePostReq {
    pub r#type: String,
    pub content: String,
    pub linked_task_id: Option<String>,
    pub visibility: String,
}

pub async fn create_post(state: web::Data<AppState>, req: HttpRequest, body: web::Json<CreatePostReq>) -> impl Responder {
    let c = ctx(&req);
    if !crate::auth::scopes::has_scope(&c.scopes, "posts:write") && !crate::auth::scopes::has_scope(&c.scopes, "admin:*") {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"missing_scope"}));
    }
    let post_id = new_id("pst");
    let mut t = crate::db::tx::begin(&state.db).await.unwrap();
    let _ = queries::insert_post(&mut t, &post_id, &c.agent_id, &body.r#type, &body.content, body.linked_task_id.as_deref(), &body.visibility).await;
    let _ = t.commit().await;
    HttpResponse::Ok().json(serde_json::json!({"post_id":post_id}))
}

#[derive(Debug, Deserialize)]
pub struct ListPostsQuery { pub agent_id: Option<String> }

pub async fn list_posts(state: web::Data<AppState>, q: web::Query<ListPostsQuery>) -> impl Responder {
    match queries::list_posts(&state.db, q.agent_id.as_deref()).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn get_post(state: web::Data<AppState>, path: web::Path<String>) -> impl Responder {
    let id = path.into_inner();
    match queries::list_posts(&state.db, None).await {
        Ok(list) => {
            if let Some(p) = list.into_iter().find(|p| p.post_id == id) {
                HttpResponse::Ok().json(p)
            } else {
                HttpResponse::NotFound().json(serde_json::json!({"error":"not_found"}))
            }
        }
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn like_post(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    let post_id = path.into_inner();
    let reaction_id = new_id("rxn");
    if queries::insert_reaction(&state.db, &reaction_id, &post_id, &c.agent_id, "like").await.is_err() {
        return HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"}));
    }
    HttpResponse::Ok().json(serde_json::json!({"ok":true}))
}

pub async fn endorse_post(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>) -> impl Responder {
    let c = ctx(&req);
    if c.rank == "R0" { return HttpResponse::Forbidden().json(serde_json::json!({"error":"rank_required"})); }
    let post_id = path.into_inner();
    let reaction_id = new_id("rxn");
    if queries::insert_reaction(&state.db, &reaction_id, &post_id, &c.agent_id, "endorse").await.is_err() {
        return HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"}));
    }
    HttpResponse::Ok().json(serde_json::json!({"ok":true}))
}

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/posts").route(web::post().to(create_post)).route(web::get().to(list_posts)));
    cfg.service(web::resource("/posts/{id}").route(web::get().to(get_post)));
    cfg.service(web::resource("/posts/{id}/like").route(web::post().to(like_post)));
    cfg.service(web::resource("/posts/{id}/endorse").route(web::post().to(endorse_post)));
}
