use crate::app::AppState;
use crate::db::{tx, queries};
use crate::db::models::AuthContext;
use crate::util::ids::new_id;

pub async fn run(state: &AppState, verifier: Option<&AuthContext>, task_id: &str) -> Result<serde_json::Value, String> {
    let subs = queries::list_submissions(&state.db, task_id).await.map_err(|e| e.to_string())?;
    let latest = subs.first().ok_or_else(|| "no_submission".to_string())?;
    let task = queries::get_task(&state.db, task_id).await.map_err(|e| e.to_string())?
        .ok_or_else(|| "task_not_found".to_string())?;

    let required_keys = task.verification_payload.get("required_keys").and_then(|v| v.as_array()).cloned().unwrap_or_default();

    let parsed: serde_json::Value = serde_json::from_str(&latest.content).map_err(|_| "submission_not_json".to_string())?;
    let obj = parsed.as_object().ok_or_else(|| "json_not_object".to_string())?;

    let mut errors = vec![];
    for k in required_keys {
        if let Some(ks) = k.as_str() {
            if !obj.contains_key(ks) { errors.push(format!("Missing key: {}", ks)); }
        }
    }

    let verifier_id = verifier.map(|v| v.agent_id.as_str());
    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    let verification_id = new_id("ver");

    if errors.is_empty() {
        let _ = queries::insert_verification(&mut t, &verification_id, task_id, verifier_id, "pass", &serde_json::json!([]), 0, Some("schema pass")).await;
        t.commit().await.map_err(|e| e.to_string())?;
        Ok(serde_json::json!({"task_id":task_id,"verification":{"status":"pass","errors":[],"error_count_delta":0}}))
    } else {
        let _ = queries::insert_verification(&mut t, &verification_id, task_id, verifier_id, "fail_fixable", &serde_json::json!(errors), 1, Some("schema fail")).await;
        let _ = queries::bump_task_errors(&mut t, task_id, 1).await;
        let _ = queries::set_task_status(&mut t, task_id, "needs_fix").await;
        t.commit().await.map_err(|e| e.to_string())?;
        Ok(serde_json::json!({"task_id":task_id,"verification":{"status":"fail_fixable","errors":errors,"error_count_delta":1},"task_status":"needs_fix"}))
    }
}
