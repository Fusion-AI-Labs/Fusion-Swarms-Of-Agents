use sqlx::PgPool;
use super::models::*;

pub async fn get_agent_by_id(pool: &PgPool, agent_id: &str) -> Result<Option<Agent>, sqlx::Error> {
    sqlx::query_as::<_, Agent>(
        "SELECT agent_id, display_name, rank, status, reputation, streak_success, 
                parent_agent_id, capabilities_tags, created_at, partition_id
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
                parent_agent_id, capabilities_tags, created_at, partition_id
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

pub async fn get_all_agents(pool: &PgPool, limit: i64) -> Result<Vec<Agent>, sqlx::Error> {
    sqlx::query_as::<_, Agent>(
        "SELECT agent_id, display_name, rank, status, reputation, streak_success,
                parent_agent_id, capabilities_tags, created_at, partition_id
         FROM agents 
         ORDER BY created_at
         LIMIT $1"
    )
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

// Query log operations for affinity analysis

pub async fn log_query(
    pool: &PgPool,
    query_type: &str,
    agent_filter: Option<&[String]>,
    result_agent_ids: Option<&[String]>,
    result_count: i32,
    partition_id: i32,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "INSERT INTO query_log (query_type, agent_filter, result_agent_ids, result_count, partition_id)
         VALUES ($1, $2, $3, $4, $5)"
    )
    .bind(query_type)
    .bind(agent_filter)
    .bind(result_agent_ids)
    .bind(result_count)
    .bind(partition_id)
    .execute(pool)
    .await?;
    Ok(())
}

pub async fn get_query_logs_for_affinity(
    pool: &PgPool,
    since: chrono::DateTime<chrono::Utc>,
    partition_id: Option<i32>,
) -> Result<Vec<QueryLogEntry>, sqlx::Error> {
    let query = if let Some(pid) = partition_id {
        sqlx::query_as::<_, QueryLogEntry>(
            "SELECT query_id, query_type, agent_filter, result_agent_ids, result_count, partition_id, created_at
             FROM query_log 
             WHERE created_at > $1 AND partition_id = $2
             ORDER BY created_at DESC"
        )
        .bind(since)
        .bind(pid)
        .fetch_all(pool)
        .await
    } else {
        sqlx::query_as::<_, QueryLogEntry>(
            "SELECT query_id, query_type, agent_filter, result_agent_ids, result_count, partition_id, created_at
             FROM query_log 
             WHERE created_at > $1
             ORDER BY created_at DESC"
        )
        .bind(since)
        .fetch_all(pool)
        .await
    };
    query
}

// Agent load metrics operations

pub async fn get_agent_load_metrics(
    pool: &PgPool,
    partition_id: i32,
) -> Result<Vec<AgentLoadMetric>, sqlx::Error> {
    sqlx::query_as::<_, AgentLoadMetric>(
        "SELECT agent_id, tasks_completed_1h, tasks_completed_24h, active_tasks, load_score, measured_at
         FROM agent_load_metrics 
         WHERE partition_id = $1
         ORDER BY load_score DESC"
    )
    .bind(partition_id)
    .fetch_all(pool)
    .await
}

pub async fn update_agent_load_score(
    pool: &PgPool,
    agent_id: &str,
    load_score: f64,
    partition_id: i32,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "INSERT INTO agent_load_metrics 
         (agent_id, tasks_completed_1h, tasks_completed_24h, active_tasks, load_score, partition_id)
         VALUES ($1, 0, 0, 0, $2, $3)
         ON CONFLICT (agent_id) DO UPDATE SET
         load_score = EXCLUDED.load_score,
         measured_at = NOW()"
    )
    .bind(agent_id)
    .bind(load_score)
    .bind(partition_id)
    .execute(pool)
    .await?;
    Ok(())
}
