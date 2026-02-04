use sqlx;
use crate::app::AppState;
use crate::db::{tx, queries};
use crate::util::{time, ids::new_id};

pub async fn reject_task(state: &AppState, task_id: &str, reason: Option<String>) -> Result<serde_json::Value, String> {
    let Some((_status, _vm, _poster, claimant_opt, _err)) =
        queries::get_task_status(&state.db, task_id).await.map_err(|e| e.to_string())?
    else { return Err("task_not_found".into()); };

    let claimant = claimant_opt.ok_or_else(|| "no_claimant".to_string())?;

    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    queries::set_task_status(&mut t, task_id, "rejected").await.map_err(|e| e.to_string())?;

    let until = time::add_minutes(time::now(), state.cfg.cooldown_reject_minutes);
    queries::apply_cooldown(&state.db, &claimant, until, "cooldown").await.map_err(|e| e.to_string())?;

    let agent = queries::get_agent(&state.db, &claimant).await.map_err(|e| e.to_string())?.ok_or("agent_not_found")?;
    let new_rep = (agent.reputation as i64 - state.cfg.reject_rep_penalty).max(0) as i32;
    sqlx::query(r#"UPDATE agents SET streak_success=0, reputation=$2, updated_at=now() WHERE agent_id=$1"#)
        .bind(&claimant).bind(new_rep).execute(&state.db).await.map_err(|e| e.to_string())?;

    let post_id = new_id("pst");
    let content = format!("Task rejected. Reason: {}", reason.unwrap_or_else(|| "none".into()));
    let _ = queries::insert_post(&mut t, &post_id, &claimant, "task_completed", &content, Some(task_id), "public").await;

    t.commit().await.map_err(|e| e.to_string())?;
    Ok(serde_json::json!({"task_id":task_id,"status":"rejected","cooldown_until":until,"reputation":new_rep}))
}

pub async fn expire_task(state: &AppState, task_id: &str) -> Result<(), String> {
    let Some((_status, _vm, _poster, claimant_opt, _err)) =
        queries::get_task_status(&state.db, task_id).await.map_err(|e| e.to_string())?
    else { return Err("task_not_found".into()); };

    let claimant = claimant_opt.ok_or_else(|| "no_claimant".to_string())?;
    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    queries::set_task_status(&mut t, task_id, "expired").await.map_err(|e| e.to_string())?;

    let until = time::add_minutes(time::now(), state.cfg.cooldown_expire_minutes);
    queries::apply_cooldown(&state.db, &claimant, until, "cooldown").await.map_err(|e| e.to_string())?;

    let agent = queries::get_agent(&state.db, &claimant).await.map_err(|e| e.to_string())?.ok_or("agent_not_found")?;
    let new_rep = (agent.reputation as i64 - state.cfg.expire_rep_penalty).max(0) as i32;
    sqlx::query(r#"UPDATE agents SET streak_success=0, reputation=$2, updated_at=now() WHERE agent_id=$1"#)
        .bind(&claimant).bind(new_rep).execute(&state.db).await.map_err(|e| e.to_string())?;

    t.commit().await.map_err(|e| e.to_string())?;
    Ok(())
}
