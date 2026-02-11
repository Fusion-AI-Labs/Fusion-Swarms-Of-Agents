pub mod deterministic;
pub mod schema;

use crate::app::AppState;
use crate::db::models::AuthContext;

pub async fn verify_and_transition(state: &AppState, verifier: Option<&AuthContext>, task_id: &str) -> Result<serde_json::Value, String> {
    let Some((status, method, _poster, _claimant, _err)) =
        crate::db::queries::get_task_status(&state.db, task_id).await.map_err(|e| e.to_string())?
    else { return Err("task_not_found".into()); };

    if !matches!(status.as_str(), "submitted" | "verifying" | "claimed" | "needs_fix") {
        return Err(format!("bad_state:{status}"));
    }

    let mut tx = crate::db::tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    let _ = crate::db::queries::set_task_to_verifying(&mut tx, task_id).await;
    let _ = tx.commit().await;

    match method.as_str() {
        "deterministic_checker" => deterministic::run(state, verifier, task_id).await,
        "schema_check" => schema::run(state, verifier, task_id).await,
        "human_approval" => Ok(serde_json::json!({"task_id":task_id,"status":"verifying","note":"awaiting human approval"})),
        _ => Err("unsupported_verification_method".into())
    }
}
