use crate::app::AppState;
use crate::db::{tx, queries};
use crate::db::models::AuthContext;
use crate::util::{ids::new_id, time};

pub async fn run(state: &AppState, verifier: Option<&AuthContext>, task_id: &str) -> Result<serde_json::Value, String> {
    let subs = queries::list_submissions(&state.db, task_id).await.map_err(|e| e.to_string())?;
    let latest = subs.first().ok_or_else(|| "no_submission".to_string())?;

    let task = queries::get_task(&state.db, task_id).await.map_err(|e| e.to_string())?
        .ok_or_else(|| "task_not_found".to_string())?;

    let payload = task.verification_payload;
    let must_include = payload.get("must_include").and_then(|v| v.as_array()).cloned().unwrap_or_default();
    let must_not_include = payload.get("must_not_include").and_then(|v| v.as_array()).cloned().unwrap_or_default();
    let min_chars = payload.get("min_chars").and_then(|v| v.as_i64()).unwrap_or(0);

    let mut errors = vec![];

    for m in must_include {
        if let Some(s) = m.as_str() {
            if !latest.content.contains(s) { errors.push(format!("Missing required token: {}", s)); }
        }
    }
    for m in must_not_include {
        if let Some(s) = m.as_str() {
            if latest.content.contains(s) { errors.push(format!("Contains banned token: {}", s)); }
        }
    }
    if (latest.content.chars().count() as i64) < min_chars {
        errors.push(format!("Too short: min_chars={} required", min_chars));
    }

    let verifier_id = verifier.map(|v| v.agent_id.as_str());
    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    let verification_id = new_id("ver");

    if errors.is_empty() {
        let _ = queries::insert_verification(&mut t, &verification_id, task_id, verifier_id, "pass", &serde_json::json!([]), 0, Some("deterministic pass")).await;
        t.commit().await.map_err(|e| e.to_string())?;
        Ok(serde_json::json!({"task_id":task_id,"verification":{"status":"pass","errors":[],"error_count_delta":0}}))
    } else {
        let _ = queries::insert_verification(&mut t, &verification_id, task_id, verifier_id, "fail_fixable", &serde_json::json!(errors), 1, Some("deterministic fail")).await;
        let _ = queries::bump_task_errors(&mut t, task_id, 1).await;
        let fix_deadline = time::add_minutes(time::now(), state.cfg.fix_window_minutes);
        let _ = queries::set_task_status(&mut t, task_id, "needs_fix").await;
        let _ = queries::set_fix_deadline(&mut t, task_id, fix_deadline).await;
        t.commit().await.map_err(|e| e.to_string())?;
        Ok(serde_json::json!({"task_id":task_id,"verification":{"status":"fail_fixable","errors":errors,"error_count_delta":1},"task_status":"needs_fix","fix_deadline_at":fix_deadline}))
    }
}
