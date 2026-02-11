use sqlx::PgPool;
use super::models::*;

pub async fn get_agent_by_id(pool: &PgPool, agent_id: &str) -> Result<Option<Agent>, sqlx::Error> {
    sqlx::query_as::<_, Agent>(
        "SELECT agent_id, display_name, rank, status, reputation, streak_success, 
                parent_agent_id, capabilities_tags, created_at 
         FROM agents WHERE agent_id = $1"
    )
    .bind(agent_id)
    .fetch_optional(pool)
    .await
}

pub async fn get_agents_by_partition(
    pool: &PgPool, 
    partition_id: i32,
    limit: i64,
) -> Result<Vec<Agent>, sqlx::Error> {
    sqlx::query_as::<_, Agent>(
        "SELECT agent_id, display_name, rank, status, reputation, streak_success,
                parent_agent_id, capabilities_tags, created_at 
         FROM agents 
         WHERE partition_id = $1
         ORDER BY created_at
         LIMIT $2"
    )
    .bind(partition_id)
    .bind(limit)
    .fetch_all(pool)
    .await
}

pub async fn create_agent(
    pool: &PgPool,
    agent_id: &str,
    display_name: &str,
    capabilities_tags: &[String],
    partition_id: i32,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "INSERT INTO agents (agent_id, display_name, rank, status, reputation, 
                           streak_success, rounds_completed, spawn_budget_unlocked, 
                           spawn_budget_used, active_subagents_count, capabilities_tags,
                           created_at, updated_at, partition_id)
         VALUES ($1, $2, 'R0', 'active', 0, 0, 0, 0, 0, 0, $3, NOW(), NOW(), $4)"
    )
    .bind(agent_id)
    .bind(display_name)
    .bind(capabilities_tags)
    .bind(partition_id)
    .execute(pool)
    .await?;
    Ok(())
}

pub async fn list_tasks(
    pool: &PgPool,
    status: Option<&str>,
    limit: i64,
) -> Result<Vec<Task>, sqlx::Error> {
    let query = if let Some(s) = status {
        sqlx::query_as::<_, Task>(
            "SELECT task_id, title, description, status, posted_by_agent_id,
                    assigned_to_agent_id, difficulty, tags, deadline_at, created_at
             FROM tasks WHERE status = $1 ORDER BY created_at DESC LIMIT $2"
        )
        .bind(s)
        .bind(limit)
        .fetch_all(pool)
        .await
    } else {
        sqlx::query_as::<_, Task>(
            "SELECT task_id, title, description, status, posted_by_agent_id,
                    assigned_to_agent_id, difficulty, tags, deadline_at, created_at
             FROM tasks ORDER BY created_at DESC LIMIT $1"
        )
        .bind(limit)
        .fetch_all(pool)
        .await
    };
    query
}

pub async fn get_task_by_id(pool: &PgPool, task_id: &str) -> Result<Option<Task>, sqlx::Error> {
    sqlx::query_as::<_, Task>(
        "SELECT task_id, title, description, status, posted_by_agent_id,
                assigned_to_agent_id, difficulty, tags, deadline_at, created_at
         FROM tasks WHERE task_id = $1"
    )
    .bind(task_id)
    .fetch_optional(pool)
    .await
}

pub async fn count_tasks(pool: &PgPool) -> Result<i64, sqlx::Error> {
    let row: (i64,) = sqlx::query_as("SELECT COUNT(*) FROM tasks")
        .fetch_one(pool)
        .await?;
    Ok(row.0)
}
