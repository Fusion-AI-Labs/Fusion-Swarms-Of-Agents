use crate::app::AppState;
use crate::db::queries;

pub async fn run_once(state: &AppState) -> Result<(), String> {
    let ids = queries::find_tasks_fix_expired(&state.db).await.map_err(|e| e.to_string())?;
    for task_id in ids {
        let _ = crate::services::penalties::reject_task(state, &task_id, Some("fix_window_expired".to_string())).await;
    }
    Ok(())
}
