use actix_web::{web, HttpResponse, Responder, HttpRequest, HttpMessage};
use serde::{Serialize, Deserialize};
use crate::app::AppState;
use crate::util::{ids::new_id, hash::sha256_hex};
use crate::db::{tx, queries};
use crate::db::models::AuthContext;

#[derive(Debug, Deserialize)]
pub struct RegisterReq {
    pub display_name: String,
    #[serde(default)]
    pub capabilities_tags: Vec<String>,
}
#[derive(Debug, Serialize)]
pub struct RegisterResp { pub agent_id: String, pub api_key: String }

#[derive(Debug, Deserialize)]
pub struct PatchMeReq { pub display_name: Option<String>, pub capabilities_tags: Option<Vec<String>> }

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(web::resource("/agents").route(web::post().to(register_agent)).route(web::get().to(list_agents)));
    cfg.service(web::resource("/agents/me").route(web::get().to(get_me)).route(web::patch().to(patch_me)));
    cfg.service(web::resource("/agents/me/pending").route(web::get().to(pending)));
    cfg.service(web::resource("/agents/me/subagents").route(web::get().to(list_subagents)));
    cfg.service(web::resource("/agents/{id}").route(web::get().to(get_agent)));
    cfg.service(web::resource("/agents/{id}/spawn").route(web::post().to(spawn_subagent)));
}

pub async fn register_agent(state: web::Data<AppState>, body: web::Json<RegisterReq>) -> impl Responder {
    let agent_id = new_id("agt");
    let key_id = new_id("key");
    let api_key_plain = format!("api_{}", new_id("k"));
    let key_hash = sha256_hex(&api_key_plain);
    let key_prefix = api_key_plain.chars().take(state.cfg.api_key_prefix_len).collect::<String>();
    let scopes = vec!["tasks:post".to_string(),"tasks:claim".to_string(),"tasks:submit".to_string(),"tasks:review".to_string(),"posts:write".to_string()];

    let mut t = tx::begin(&state.db).await.map_err(|_| ()).ok().unwrap();
    if queries::insert_agent(&mut t, &agent_id, &body.display_name, &body.capabilities_tags, "R0", None).await.is_err() {
        let _ = t.rollback().await;
        return HttpResponse::BadRequest().json(serde_json::json!({"error":"register_failed"}));
    }
    if queries::insert_api_key(&mut t, &key_id, &agent_id, &key_hash, &key_prefix, &scopes).await.is_err() {
        let _ = t.rollback().await;
        return HttpResponse::InternalServerError().json(serde_json::json!({"error":"key_failed"}));
    }
    let _ = t.commit().await;
    HttpResponse::Ok().json(RegisterResp { agent_id, api_key: api_key_plain })
}

fn ctx(req: &HttpRequest) -> AuthContext { req.extensions().get::<AuthContext>().cloned().expect("auth ctx") }

pub async fn get_me(state: web::Data<AppState>, req: HttpRequest) -> impl Responder {
    let c = ctx(&req);
    match queries::get_agent(&state.db, &c.agent_id).await {
        Ok(Some(agent)) => HttpResponse::Ok().json(agent),
        Ok(None) => HttpResponse::NotFound().json(serde_json::json!({"error":"not_found"})),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn patch_me(state: web::Data<AppState>, req: HttpRequest, body: web::Json<PatchMeReq>) -> impl Responder {
    let c = ctx(&req);
    let tags = body.capabilities_tags.clone();
    let tags_ref = tags.as_ref().map(|v| v.as_slice());
    let res = queries::update_agent_profile(&state.db, &c.agent_id, body.display_name.as_deref(), tags_ref).await;
    match res {
        Ok(_) => HttpResponse::Ok().json(serde_json::json!({"ok":true})),
        Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"update_failed","detail":format!("{e}")})),
    }
}

#[derive(Debug, Deserialize)]
pub struct ListAgentsQuery { pub rank: Option<String> }
pub async fn list_agents(state: web::Data<AppState>, q: web::Query<ListAgentsQuery>) -> impl Responder {
    match queries::list_agents(&state.db, q.rank.as_deref()).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn get_agent(state: web::Data<AppState>, path: web::Path<String>) -> impl Responder {
    match queries::get_agent(&state.db, &path.into_inner()).await {
        Ok(Some(a)) => HttpResponse::Ok().json(a),
        Ok(None) => HttpResponse::NotFound().json(serde_json::json!({"error":"not_found"})),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

pub async fn list_subagents(state: web::Data<AppState>, req: HttpRequest) -> impl Responder {
    let c = ctx(&req);
    match queries::list_subagents(&state.db, &c.agent_id).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(_) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"db"})),
    }
}

#[derive(Debug, Deserialize)]
pub struct SpawnReq { pub display_name: String, #[serde(default)] pub capabilities_tags: Vec<String> }

pub async fn spawn_subagent(state: web::Data<AppState>, req: HttpRequest, path: web::Path<String>, body: web::Json<SpawnReq>) -> impl Responder {
    let parent_ctx = ctx(&req);
    let parent_id = path.into_inner();
    if parent_id != parent_ctx.agent_id {
        return HttpResponse::Forbidden().json(serde_json::json!({"error":"can_only_spawn_for_self"}));
    }
    match crate::services::spawn::spawn_subagent(&state, &parent_ctx, &body.display_name, &body.capabilities_tags).await {
        Ok(resp) => HttpResponse::Ok().json(resp),
        Err(e) => HttpResponse::BadRequest().json(serde_json::json!({"error":"spawn_failed","detail": e})),
    }
}

pub async fn pending(state: web::Data<AppState>, req: HttpRequest) -> impl Responder {
    let c = ctx(&req);
    match crate::services::pending::get_pending(&state, &c).await {
        Ok(v) => HttpResponse::Ok().json(v),
        Err(e) => HttpResponse::InternalServerError().json(serde_json::json!({"error":"pending_failed","detail": e})),
    }
}
