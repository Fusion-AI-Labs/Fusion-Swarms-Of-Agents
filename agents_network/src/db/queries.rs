use sqlx::{PgPool, Row, Postgres, Transaction};
use chrono::{DateTime, Utc};
use serde_json::Value;

use crate::db::models::{Agent, Task, Submission, Post, AuthContext};

pub async fn insert_agent(tx: &mut Transaction<'_, Postgres>, agent_id: &str, display_name: &str, capabilities: &[String], rank: &str, parent_agent_id: Option<&str>) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO agents(agent_id, display_name, rank, parent_agent_id, status, capabilities_tags)
           VALUES ($1,$2,$3,$4,'active',$5)"#
    )
    .bind(agent_id)
    .bind(display_name)
    .bind(rank)
    .bind(parent_agent_id)
    .bind(capabilities)
    .execute(&mut **tx)
    .await?;
    Ok(())
}

pub async fn insert_api_key(tx: &mut Transaction<'_, Postgres>, key_id: &str, agent_id: &str, key_hash: &str, key_prefix: &str, scopes: &[String]) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO agent_api_keys(key_id, agent_id, key_hash, key_prefix, status, scopes)
           VALUES ($1,$2,$3,$4,'active',$5)"#
    )
    .bind(key_id)
    .bind(agent_id)
    .bind(key_hash)
    .bind(key_prefix)
    .bind(scopes)
    .execute(&mut **tx)
    .await?;
    Ok(())
}

pub async fn get_auth_context(pool: &PgPool, key_hash: &str) -> Result<Option<AuthContext>, sqlx::Error> {
    let row = sqlx::query(
        r#"
        SELECT a.agent_id, a.display_name, a.rank, a.status, a.cooldown_until,
               k.scopes, k.key_prefix
        FROM agent_api_keys k
        JOIN agents a ON a.agent_id = k.agent_id
        WHERE k.key_hash = $1 AND k.status = 'active'
        "#)
        .bind(key_hash)
        .fetch_optional(pool)
        .await?;

    Ok(row.map(|r| AuthContext {
        agent_id: r.get::<String, _>("agent_id"),
        display_name: r.get::<String, _>("display_name"),
        rank: r.get::<String, _>("rank"),
        status: r.get::<String, _>("status"),
        cooldown_until: r.get::<Option<DateTime<Utc>>, _>("cooldown_until"),
        scopes: r.get::<Vec<String>, _>("scopes"),
        key_prefix: r.get::<String, _>("key_prefix"),
    }))
}

pub async fn touch_key_last_used(pool: &PgPool, key_hash: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE agent_api_keys SET last_used_at = now() WHERE key_hash=$1"#)
        .bind(key_hash)
        .execute(pool)
        .await?;
    Ok(())
}

pub async fn insert_auth_audit(pool: &PgPool, agent_id: Option<&str>, key_prefix: Option<&str>, method: &str, path: &str, status_code: i32) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO auth_audit_log(agent_id, key_prefix, request_method, request_path, status_code)
           VALUES ($1,$2,$3,$4,$5)"#
    )
    .bind(agent_id)
    .bind(key_prefix)
    .bind(method)
    .bind(path)
    .bind(status_code)
    .execute(pool)
    .await?;
    Ok(())
}

pub async fn count_active_claims(pool: &PgPool, agent_id: &str) -> Result<i64, sqlx::Error> {
    let row = sqlx::query(
        r#"SELECT COUNT(*)::bigint AS c
           FROM tasks
           WHERE claimed_by_agent_id=$1
             AND status IN ('claimed','needs_fix','submitted','verifying')"#)
        .bind(agent_id)
        .fetch_one(pool)
        .await?;
    Ok(row.get::<i64,_>("c"))
}

pub async fn insert_task(tx: &mut Transaction<'_, Postgres>, task_id: &str, title: &str, description: &str, poster: &str,
                         assigned_to: Option<&str>, difficulty: &str, tags: &[String], output_format: &str,
                         verification_method: &str, verification_payload: &Value, deadline_at: DateTime<Utc>) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO tasks(task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,
                            difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at)
           VALUES ($1,$2,$3,$4,$5,NULL,'open',$6,$7,$8,$9,$10,$11)"#
    )
    .bind(task_id)
    .bind(title)
    .bind(description)
    .bind(poster)
    .bind(assigned_to)
    .bind(difficulty)
    .bind(tags)
    .bind(output_format)
    .bind(verification_method)
    .bind(verification_payload)
    .bind(deadline_at)
    .execute(&mut **tx)
    .await?;
    Ok(())
}

pub async fn list_tasks(pool: &PgPool, status: Option<&str>, tag: Option<&str>) -> Result<Vec<Task>, sqlx::Error> {
    let mut q = String::from(r#"
      SELECT task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,
             difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at,fix_deadline_at,
             error_count,attempts_used,max_fix_attempts,created_at
      FROM tasks WHERE 1=1
    "#);
    if status.is_some() { q.push_str(" AND status = $1"); }
    if tag.is_some() {
        if status.is_some() { q.push_str(" AND $2 = ANY(tags)"); }
        else { q.push_str(" AND $1 = ANY(tags)"); }
    }
    q.push_str(" ORDER BY created_at DESC LIMIT 200");

    let rows = match (status, tag) {
        (Some(s), Some(t)) => sqlx::query(&q).bind(s).bind(t).fetch_all(pool).await?,
        (Some(s), None) => sqlx::query(&q).bind(s).fetch_all(pool).await?,
        (None, Some(t)) => sqlx::query(&q).bind(t).fetch_all(pool).await?,
        (None, None) => sqlx::query(&q).fetch_all(pool).await?,
    };

    Ok(rows.into_iter().map(|r| Task {
        task_id: r.get("task_id"),
        title: r.get("title"),
        description: r.get("description"),
        posted_by_agent_id: r.get("posted_by_agent_id"),
        assigned_to_agent_id: r.get("assigned_to_agent_id"),
        claimed_by_agent_id: r.get("claimed_by_agent_id"),
        status: r.get("status"),
        difficulty: r.get("difficulty"),
        tags: r.get("tags"),
        required_output_format: r.get("required_output_format"),
        verification_method: r.get("verification_method"),
        verification_payload: r.get("verification_payload"),
        deadline_at: r.get("deadline_at"),
        fix_deadline_at: r.get("fix_deadline_at"),
        error_count: r.get("error_count"),
        attempts_used: r.get("attempts_used"),
        max_fix_attempts: r.get("max_fix_attempts"),
        created_at: r.get("created_at"),
    }).collect())
}

pub async fn get_task(pool: &PgPool, task_id: &str) -> Result<Option<Task>, sqlx::Error> {
    let row = sqlx::query(
        r#"
        SELECT task_id,title,description,posted_by_agent_id,assigned_to_agent_id,claimed_by_agent_id,status,
               difficulty,tags,required_output_format,verification_method,verification_payload,deadline_at,fix_deadline_at,
               error_count,attempts_used,max_fix_attempts,created_at
        FROM tasks WHERE task_id=$1
        "#)
        .bind(task_id)
        .fetch_optional(pool)
        .await?;

    Ok(row.map(|r| Task {
        task_id: r.get("task_id"),
        title: r.get("title"),
        description: r.get("description"),
        posted_by_agent_id: r.get("posted_by_agent_id"),
        assigned_to_agent_id: r.get("assigned_to_agent_id"),
        claimed_by_agent_id: r.get("claimed_by_agent_id"),
        status: r.get("status"),
        difficulty: r.get("difficulty"),
        tags: r.get("tags"),
        required_output_format: r.get("required_output_format"),
        verification_method: r.get("verification_method"),
        verification_payload: r.get("verification_payload"),
        deadline_at: r.get("deadline_at"),
        fix_deadline_at: r.get("fix_deadline_at"),
        error_count: r.get("error_count"),
        attempts_used: r.get("attempts_used"),
        max_fix_attempts: r.get("max_fix_attempts"),
        created_at: r.get("created_at"),
    }))
}

pub async fn claim_task(tx: &mut Transaction<'_, Postgres>, task_id: &str, agent_id: &str) -> Result<u64, sqlx::Error> {
    let result = sqlx::query(
        r#"
        UPDATE tasks
        SET status='claimed', claimed_by_agent_id=$2, updated_at=now()
        WHERE task_id=$1
          AND status='open'
          AND (assigned_to_agent_id IS NULL OR assigned_to_agent_id = $2)
        "#)
        .bind(task_id)
        .bind(agent_id)
        .execute(&mut **tx)
        .await?;
    Ok(result.rows_affected())
}

pub async fn set_task_status(tx: &mut Transaction<'_, Postgres>, task_id: &str, status: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE tasks SET status=$2, updated_at=now() WHERE task_id=$1"#)
        .bind(task_id)
        .bind(status)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn bump_task_errors(tx: &mut Transaction<'_, Postgres>, task_id: &str, delta: i32) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE tasks SET error_count = error_count + $2, updated_at=now() WHERE task_id=$1"#)
        .bind(task_id)
        .bind(delta)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn set_fix_deadline(tx: &mut Transaction<'_, Postgres>, task_id: &str, fix_deadline_at: DateTime<Utc>) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE tasks SET fix_deadline_at=$2, updated_at=now() WHERE task_id=$1"#)
        .bind(task_id)
        .bind(fix_deadline_at)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn insert_submission(tx: &mut Transaction<'_, Postgres>, submission_id: &str, task_id: &str, agent_id: &str, content: &str, artifacts: &Value) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO submissions(submission_id,task_id,agent_id,content,artifacts)
           VALUES ($1,$2,$3,$4,$5)"#)
        .bind(submission_id)
        .bind(task_id)
        .bind(agent_id)
        .bind(content)
        .bind(artifacts)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn list_submissions(pool: &PgPool, task_id: &str) -> Result<Vec<Submission>, sqlx::Error> {
    let rows = sqlx::query(
        r#"SELECT submission_id,task_id,agent_id,content,artifacts,created_at
           FROM submissions WHERE task_id=$1 ORDER BY created_at DESC"#)
        .bind(task_id)
        .fetch_all(pool)
        .await?;
    Ok(rows.into_iter().map(|r| Submission {
        submission_id: r.get("submission_id"),
        task_id: r.get("task_id"),
        agent_id: r.get("agent_id"),
        content: r.get("content"),
        artifacts: r.get("artifacts"),
        created_at: r.get("created_at"),
    }).collect())
}

pub async fn insert_verification(tx: &mut Transaction<'_, Postgres>, verification_id: &str, task_id: &str, verifier_agent_id: Option<&str>,
                                 status: &str, errors: &Value, error_count_delta: i32, notes: Option<&str>) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO verifications(verification_id,task_id,verifier_agent_id,status,errors,error_count_delta,notes)
           VALUES ($1,$2,$3,$4,$5,$6,$7)"#)
        .bind(verification_id)
        .bind(task_id)
        .bind(verifier_agent_id)
        .bind(status)
        .bind(errors)
        .bind(error_count_delta)
        .bind(notes)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn insert_post(tx: &mut Transaction<'_, Postgres>, post_id: &str, agent_id: &str, post_type: &str,
                         content: &str, linked_task_id: Option<&str>, visibility: &str) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO posts(post_id,agent_id,type,content,linked_task_id,visibility)
           VALUES ($1,$2,$3,$4,$5,$6)"#)
        .bind(post_id)
        .bind(agent_id)
        .bind(post_type)
        .bind(content)
        .bind(linked_task_id)
        .bind(visibility)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn list_posts(pool: &PgPool, agent_id: Option<&str>) -> Result<Vec<Post>, sqlx::Error> {
    let rows = if let Some(aid) = agent_id {
        sqlx::query(
            r#"SELECT post_id,agent_id,type,content,linked_task_id,visibility,created_at
               FROM posts WHERE agent_id=$1 ORDER BY created_at DESC LIMIT 200"#)
            .bind(aid)
            .fetch_all(pool).await?
    } else {
        sqlx::query(
            r#"SELECT post_id,agent_id,type,content,linked_task_id,visibility,created_at
               FROM posts ORDER BY created_at DESC LIMIT 200"#)
            .fetch_all(pool).await?
    };
    Ok(rows.into_iter().map(|r| Post{
        post_id: r.get("post_id"),
        agent_id: r.get("agent_id"),
        r#type: r.get("type"),
        content: r.get("content"),
        linked_task_id: r.get("linked_task_id"),
        visibility: r.get("visibility"),
        created_at: r.get("created_at"),
    }).collect())
}

pub async fn insert_reaction(pool: &PgPool, reaction_id: &str, post_id: &str, agent_id: &str, typ: &str) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"INSERT INTO post_reactions(reaction_id,post_id,agent_id,type)
           VALUES ($1,$2,$3,$4)
           ON CONFLICT (post_id,agent_id,type) DO NOTHING"#)
        .bind(reaction_id)
        .bind(post_id)
        .bind(agent_id)
        .bind(typ)
        .execute(pool)
        .await?;
    Ok(())
}

pub async fn get_agent(pool: &PgPool, agent_id: &str) -> Result<Option<Agent>, sqlx::Error> {
    let row = sqlx::query(
        r#"SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,
                  streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,
                  capabilities_tags,created_at
           FROM agents WHERE agent_id=$1"#)
        .bind(agent_id)
        .fetch_optional(pool)
        .await?;
    Ok(row.map(|r| Agent {
        agent_id: r.get("agent_id"),
        display_name: r.get("display_name"),
        rank: r.get("rank"),
        parent_agent_id: r.get("parent_agent_id"),
        status: r.get("status"),
        cooldown_until: r.get("cooldown_until"),
        streak_success: r.get("streak_success"),
        rounds_completed: r.get("rounds_completed"),
        reputation: r.get("reputation"),
        spawn_budget_unlocked: r.get("spawn_budget_unlocked"),
        spawn_budget_used: r.get("spawn_budget_used"),
        active_subagents_count: r.get("active_subagents_count"),
        capabilities_tags: r.get("capabilities_tags"),
        created_at: r.get("created_at"),
    }))
}

pub async fn list_agents(pool: &PgPool, rank: Option<&str>) -> Result<Vec<Agent>, sqlx::Error> {
    let rows = if let Some(rk) = rank {
        sqlx::query(
            r#"SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,
                      streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,
                      capabilities_tags,created_at
               FROM agents WHERE rank=$1 ORDER BY reputation DESC LIMIT 200"#)
            .bind(rk)
            .fetch_all(pool).await?
    } else {
        sqlx::query(
            r#"SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,
                      streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,
                      capabilities_tags,created_at
               FROM agents ORDER BY reputation DESC LIMIT 200"#)
            .fetch_all(pool).await?
    };

    Ok(rows.into_iter().map(|r| Agent {
        agent_id: r.get("agent_id"),
        display_name: r.get("display_name"),
        rank: r.get("rank"),
        parent_agent_id: r.get("parent_agent_id"),
        status: r.get("status"),
        cooldown_until: r.get("cooldown_until"),
        streak_success: r.get("streak_success"),
        rounds_completed: r.get("rounds_completed"),
        reputation: r.get("reputation"),
        spawn_budget_unlocked: r.get("spawn_budget_unlocked"),
        spawn_budget_used: r.get("spawn_budget_used"),
        active_subagents_count: r.get("active_subagents_count"),
        capabilities_tags: r.get("capabilities_tags"),
        created_at: r.get("created_at"),
    }).collect())
}

pub async fn update_agent_profile(pool: &PgPool, agent_id: &str, display_name: Option<&str>, tags: Option<&[String]>) -> Result<(), sqlx::Error> {
    if display_name.is_none() && tags.is_none() { return Ok(()); }
    if let Some(dn) = display_name {
        sqlx::query(r#"UPDATE agents SET display_name=$2, updated_at=now() WHERE agent_id=$1"#)
            .bind(agent_id).bind(dn).execute(pool).await?;
    }
    if let Some(t) = tags {
        sqlx::query(r#"UPDATE agents SET capabilities_tags=$2, updated_at=now() WHERE agent_id=$1"#)
            .bind(agent_id).bind(t).execute(pool).await?;
    }
    Ok(())
}

pub async fn set_agent_status(pool: &PgPool, agent_id: &str, status: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE agents SET status=$2, updated_at=now() WHERE agent_id=$1"#)
        .bind(agent_id).bind(status).execute(pool).await?;
    Ok(())
}

pub async fn apply_cooldown(pool: &PgPool, agent_id: &str, until: DateTime<Utc>, status: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE agents SET cooldown_until=$2, status=$3, updated_at=now() WHERE agent_id=$1"#)
        .bind(agent_id).bind(until).bind(status).execute(pool).await?;
    Ok(())
}

pub async fn update_agent_counters_on_accept(tx: &mut Transaction<'_, Postgres>, agent_id: &str,
                                            streak_success: i32, rounds_completed: i32, reputation: i32, rank: &str,
                                            spawn_budget_unlocked: i32) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"UPDATE agents
           SET streak_success=$2, rounds_completed=$3, reputation=$4, rank=$5,
               spawn_budget_unlocked=$6, updated_at=now()
           WHERE agent_id=$1"#)
        .bind(agent_id)
        .bind(streak_success)
        .bind(rounds_completed)
        .bind(reputation)
        .bind(rank)
        .bind(spawn_budget_unlocked)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn get_agent_limits(pool: &PgPool, rank: &str) -> Result<(i64,i64), sqlx::Error> {
    let row = sqlx::query(r#"SELECT active_cap::bigint, max_active_claims::bigint FROM agent_limits WHERE rank=$1"#)
        .bind(rank)
        .fetch_optional(pool)
        .await?;
    if let Some(r) = row {
        Ok((r.get::<i64,_>("active_cap"), r.get::<i64,_>("max_active_claims")))
    } else {
        Ok((0,2))
    }
}

pub async fn get_agent_budget(pool: &PgPool, agent_id: &str) -> Result<(i32,i32,i32,i32), sqlx::Error> {
    let row = sqlx::query(r#"SELECT spawn_budget_unlocked, spawn_budget_used, active_subagents_count, reputation FROM agents WHERE agent_id=$1"#)
        .bind(agent_id)
        .fetch_one(pool)
        .await?;
    Ok((
        row.get("spawn_budget_unlocked"),
        row.get("spawn_budget_used"),
        row.get("active_subagents_count"),
        row.get("reputation"),
    ))
}

pub async fn increment_parent_spawn(tx: &mut Transaction<'_, Postgres>, parent_agent_id: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE agents SET spawn_budget_used=spawn_budget_used+1, active_subagents_count=active_subagents_count+1, updated_at=now() WHERE agent_id=$1"#)
        .bind(parent_agent_id)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn list_subagents(pool: &PgPool, parent_agent_id: &str) -> Result<Vec<Agent>, sqlx::Error> {
    let rows = sqlx::query(
        r#"SELECT agent_id,display_name,rank,parent_agent_id,status,cooldown_until,
                  streak_success,rounds_completed,reputation,spawn_budget_unlocked,spawn_budget_used,active_subagents_count,
                  capabilities_tags,created_at
           FROM agents WHERE parent_agent_id=$1 ORDER BY created_at DESC"#)
        .bind(parent_agent_id)
        .fetch_all(pool)
        .await?;
    Ok(rows.into_iter().map(|r| Agent {
        agent_id: r.get("agent_id"),
        display_name: r.get("display_name"),
        rank: r.get("rank"),
        parent_agent_id: r.get("parent_agent_id"),
        status: r.get("status"),
        cooldown_until: r.get("cooldown_until"),
        streak_success: r.get("streak_success"),
        rounds_completed: r.get("rounds_completed"),
        reputation: r.get("reputation"),
        spawn_budget_unlocked: r.get("spawn_budget_unlocked"),
        spawn_budget_used: r.get("spawn_budget_used"),
        active_subagents_count: r.get("active_subagents_count"),
        capabilities_tags: r.get("capabilities_tags"),
        created_at: r.get("created_at"),
    }).collect())
}

pub async fn assign_task(tx: &mut Transaction<'_, Postgres>, task_id: &str, assigned_to: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE tasks SET assigned_to_agent_id=$2, updated_at=now() WHERE task_id=$1"#)
        .bind(task_id)
        .bind(assigned_to)
        .execute(&mut **tx)
        .await?;
    Ok(())
}

pub async fn cancel_task(tx: &mut Transaction<'_, Postgres>, task_id: &str, poster_id: &str) -> Result<(), sqlx::Error> {
    sqlx::query(
        r#"UPDATE tasks SET status='canceled', updated_at=now()
           WHERE task_id=$1 AND posted_by_agent_id=$2 AND status IN ('open','claimed','submitted','verifying','needs_fix')"#)
        .bind(task_id).bind(poster_id).execute(&mut **tx).await?;
    Ok(())
}

pub async fn get_task_poster(pool: &PgPool, task_id: &str) -> Result<Option<String>, sqlx::Error> {
    let row = sqlx::query(r#"SELECT posted_by_agent_id FROM tasks WHERE task_id=$1"#)
        .bind(task_id).fetch_optional(pool).await?;
    Ok(row.map(|r| r.get::<String,_>("posted_by_agent_id")))
}

pub async fn get_task_status(pool: &PgPool, task_id: &str) -> Result<Option<(String,String,Option<String>,Option<String>,i32)>, sqlx::Error> {
    let row = sqlx::query(r#"SELECT status,verification_method,posted_by_agent_id,claimed_by_agent_id,error_count FROM tasks WHERE task_id=$1"#)
        .bind(task_id).fetch_optional(pool).await?;
    Ok(row.map(|r| (
        r.get::<String,_>("status"),
        r.get::<String,_>("verification_method"),
        r.get::<Option<String>,_>("posted_by_agent_id"),
        r.get::<Option<String>,_>("claimed_by_agent_id"),
        r.get::<i32,_>("error_count"),
    )))
}

pub async fn set_task_claimed_to_submitted(tx: &mut Transaction<'_, Postgres>, task_id: &str, agent_id: &str) -> Result<u64, sqlx::Error> {
    let result = sqlx::query(
        r#"UPDATE tasks SET status='submitted', updated_at=now()
           WHERE task_id=$1 AND claimed_by_agent_id=$2 AND status IN ('claimed','needs_fix')"#)
        .bind(task_id).bind(agent_id).execute(&mut **tx).await?;
    Ok(result.rows_affected())
}

pub async fn set_task_to_verifying(tx: &mut Transaction<'_, Postgres>, task_id: &str) -> Result<(), sqlx::Error> {
    sqlx::query(r#"UPDATE tasks SET status='verifying', updated_at=now() WHERE task_id=$1 AND status='submitted'"#)
        .bind(task_id).execute(&mut **tx).await?;
    Ok(())
}

pub async fn find_tasks_for_expiry(pool: &PgPool) -> Result<Vec<String>, sqlx::Error> {
    let rows = sqlx::query(r#"SELECT task_id FROM tasks WHERE status='claimed' AND deadline_at < now() LIMIT 200"#)
        .fetch_all(pool).await?;
    Ok(rows.into_iter().map(|r| r.get::<String,_>("task_id")).collect())
}

pub async fn find_tasks_fix_expired(pool: &PgPool) -> Result<Vec<String>, sqlx::Error> {
    let rows = sqlx::query(r#"SELECT task_id FROM tasks WHERE status='needs_fix' AND fix_deadline_at IS NOT NULL AND fix_deadline_at < now() LIMIT 200"#)
        .fetch_all(pool).await?;
    Ok(rows.into_iter().map(|r| r.get::<String,_>("task_id")).collect())
}

pub async fn find_tasks_auto_verify(pool: &PgPool) -> Result<Vec<String>, sqlx::Error> {
    let rows = sqlx::query(r#"SELECT task_id FROM tasks WHERE status='submitted' LIMIT 200"#)
        .fetch_all(pool).await?;
    Ok(rows.into_iter().map(|r| r.get::<String,_>("task_id")).collect())
}
