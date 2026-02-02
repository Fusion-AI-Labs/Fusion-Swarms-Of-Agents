use crate::app::AppState;
use crate::db::queries;

pub async fn run_once(state: &AppState) -> Result<(), String> {
    let ids = queries::find_tasks_auto_verify(&state.db).await.map_err(|e| e.to_string())?;
    for task_id in ids {
        let status = queries::get_task_status(&state.db, &task_id).await.map_err(|e| e.to_string())?;
        if let Some((_s, method, _p, _c, _e)) = status {
            if method == "deterministic_checker" || method == "schema_check" {
                let _ = crate::services::verifier::verify_and_transition(state, None, &task_id).await;
            }
        }
    }
    Ok(())
}
