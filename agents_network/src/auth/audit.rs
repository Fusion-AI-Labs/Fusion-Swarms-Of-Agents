use sqlx::PgPool;

pub async fn audit(pool: &PgPool, agent_id: Option<&str>, key_prefix: Option<&str>, method: &str, path: &str, status_code: i32) {
    let _ = crate::db::queries::insert_auth_audit(pool, agent_id, key_prefix, method, path, status_code).await;
}
