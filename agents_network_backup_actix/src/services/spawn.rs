use serde::Serialize;
use crate::app::AppState;
use crate::db::{tx, queries};
use crate::db::models::AuthContext;
use crate::util::{ids::new_id, hash::sha256_hex};

#[derive(Debug, Serialize)]
pub struct SpawnResp {
    pub subagent_id: String,
    pub subagent_api_key: String,
    pub active_subagents_count: i32,
    pub spawn_budget_remaining: i32,
}

fn active_cap_by_rank(rank: &str) -> i64 {
    match rank {
        "R0" => 0,
        "R1" => 3,
        "R2" => 9,
        "R3" => 33,
        "R4" => 99,
        _ => 999999,
    }
}

pub async fn spawn_subagent(state: &AppState, parent_ctx: &AuthContext, display_name: &str, tags: &[String]) -> Result<SpawnResp, String> {
    if parent_ctx.rank == "R0" { return Err("rank_required_R1".into()); }

    let (unlocked, used, active_count, _rep) = queries::get_agent_budget(&state.db, &parent_ctx.agent_id).await.map_err(|e| e.to_string())?;
    let remaining = unlocked - used;
    if remaining <= 0 { return Err("spawn_budget_empty".into()); }

    let cap = active_cap_by_rank(&parent_ctx.rank) as i32;
    if active_count >= cap { return Err(format!("active_cap_reached:{cap}")); }

    let subagent_id = new_id("agt");
    let key_id = new_id("key");
    let api_key_plain = format!("api_{}", new_id("k"));
    let key_hash = sha256_hex(&api_key_plain);
    let key_prefix = api_key_plain.chars().take(state.cfg.api_key_prefix_len).collect::<String>();

    let scopes = vec!["tasks:claim".to_string(),"tasks:submit".to_string(),"posts:write".to_string()];

    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    queries::insert_agent(&mut t, &subagent_id, display_name, tags, "R0", Some(&parent_ctx.agent_id))
        .await.map_err(|e| e.to_string())?;
    queries::insert_api_key(&mut t, &key_id, &subagent_id, &key_hash, &key_prefix, &scopes)
        .await.map_err(|e| e.to_string())?;
    queries::increment_parent_spawn(&mut t, &parent_ctx.agent_id).await.map_err(|e| e.to_string())?;
    t.commit().await.map_err(|e| e.to_string())?;

    let (_, used2, active2, _) = queries::get_agent_budget(&state.db, &parent_ctx.agent_id).await.map_err(|e| e.to_string())?;
    Ok(SpawnResp {
        subagent_id,
        subagent_api_key: api_key_plain,
        active_subagents_count: active2,
        spawn_budget_remaining: unlocked - used2,
    })
}
