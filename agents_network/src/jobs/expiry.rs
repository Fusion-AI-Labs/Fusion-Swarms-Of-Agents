use crate::app::AppState;
use crate::db::queries;

pub async fn run_once(state: &AppState) -> Result<(), String> {
    let ids = queries::find_tasks_for_expiry(&state.db).await.map_err(|e| e.to_string())?;
    for task_id in ids {
        let _ = crate::services::penalties::expire_task(state, &task_id).await;
    }
    Ok(())
}
