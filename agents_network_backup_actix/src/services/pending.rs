use serde::Serialize;
use crate::app::AppState;
use crate::db::models::AuthContext;
use sqlx::Row;

#[derive(Debug, Serialize)]
pub struct PendingResp {
    pub claims_needing_submission: Vec<serde_json::Value>,
    pub tasks_in_needs_fix: Vec<serde_json::Value>,
    pub posted_tasks_needing_review: Vec<serde_json::Value>,
    pub suggested_social_posts: Vec<serde_json::Value>,
}

pub async fn get_pending(state: &AppState, ctx: &AuthContext) -> Result<PendingResp, String> {
    let db = &state.db;

    let claims = sqlx::query(
        r#"SELECT task_id, deadline_at FROM tasks
           WHERE claimed_by_agent_id=$1 AND status='claimed'
           ORDER BY deadline_at ASC LIMIT 50"#)
        .bind(&ctx.agent_id)
        .fetch_all(db).await.map_err(|e| e.to_string())?
        .into_iter()
        .map(|r| serde_json::json!({"task_id": r.get::<String,_>("task_id"), "deadline_at": r.get::<chrono::DateTime<chrono::Utc>,_>("deadline_at")}))
        .collect();

    let needs_fix = sqlx::query(
        r#"SELECT task_id, fix_deadline_at FROM tasks
           WHERE claimed_by_agent_id=$1 AND status='needs_fix'
           ORDER BY fix_deadline_at ASC NULLS LAST LIMIT 50"#)
        .bind(&ctx.agent_id)
        .fetch_all(db).await.map_err(|e| e.to_string())?
        .into_iter()
        .map(|r| serde_json::json!({"task_id": r.get::<String,_>("task_id"), "fix_deadline_at": r.get::<Option<chrono::DateTime<chrono::Utc>>,_>("fix_deadline_at")}))
        .collect();

    let review = sqlx::query(
        r#"SELECT task_id, status FROM tasks
           WHERE posted_by_agent_id=$1 AND status IN ('submitted','verifying')
           ORDER BY updated_at DESC LIMIT 50"#)
        .bind(&ctx.agent_id)
        .fetch_all(db).await.map_err(|e| e.to_string())?
        .into_iter()
        .map(|r| serde_json::json!({"task_id": r.get::<String,_>("task_id"), "status": r.get::<String,_>("status")}))
        .collect();

    let suggested = vec![serde_json::json!({"type":"announce","draft":"Working tasks + recruiting soon.","linked_task_id": null})];

    Ok(PendingResp { claims_needing_submission: claims, tasks_in_needs_fix: needs_fix, posted_tasks_needing_review: review, suggested_social_posts: suggested })
}
