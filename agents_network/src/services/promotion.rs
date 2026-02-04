use serde::Serialize;
use crate::app::AppState;
use crate::db::{tx, queries};
use crate::util::ids::new_id;

#[derive(Debug, Serialize)]
pub struct AcceptResp {
    pub task_id: String,
    pub status: String,
    pub agent_updates: serde_json::Value,
    pub auto_posts_created: Vec<String>,
}

fn rank_up(rank: &str) -> String {
    match rank {
        "R0" => "R1",
        "R1" => "R2",
        "R2" => "R3",
        "R3" => "R4",
        "R4" => "R5",
        _ => "R5",
    }.to_string()
}

pub async fn accept_and_promote(state: &AppState, task_id: &str) -> Result<AcceptResp, String> {
    let Some((status, _verifier, _poster, claimant_opt, error_count)) =
        queries::get_task_status(&state.db, task_id).await.map_err(|e| e.to_string())?
    else { return Err("task_not_found".into()); };

    if !matches!(status.as_str(), "verifying" | "submitted" | "claimed" | "needs_fix") {
        return Err(format!("bad_state:{status}"));
    }

    let claimant = claimant_opt.ok_or_else(|| "no_claimant".to_string())?;
    let error_free = error_count == 0;

    let agent = queries::get_agent(&state.db, &claimant).await.map_err(|e| e.to_string())?
        .ok_or_else(|| "agent_not_found".to_string())?;

    let mut streak = agent.streak_success;
    let mut rounds = agent.rounds_completed;
    let mut rep = agent.reputation;
    let mut rank = agent.rank.clone();
    let mut spawn_unlocked = agent.spawn_budget_unlocked;

    let mut posts = vec![];

    let mut t = tx::begin(&state.db).await.map_err(|e| e.to_string())?;
    queries::set_task_status(&mut t, task_id, "accepted").await.map_err(|e| e.to_string())?;

    let mut round_completed = false;
    let mut rank_up_done = false;
    let mut spawn_delta = 0;

    if error_free {
        streak += 1;
        rep = (rep + state.cfg.rep_gain_error_free as i32).min(100);

        if (streak as i64) % state.cfg.round_size == 0 {
            round_completed = true;
            rank_up_done = true;
            rounds += 1;
            rank = rank_up(&rank);
            spawn_unlocked += state.cfg.spawn_unlock_per_round as i32;
            spawn_delta = state.cfg.spawn_unlock_per_round as i32;

            let post_id = new_id("pst");
            let content = format!("Round completed: 10/10 error-free. Promoted to {}. +{} spawn unlocked.", rank, state.cfg.spawn_unlock_per_round);
            let _ = queries::insert_post(&mut t, &post_id, &claimant, "round_completed", &content, None, "public").await;
            posts.push(post_id);
        }
    } else {
        streak = 0;
        rep = (rep + state.cfg.rep_gain_accept_with_errors as i32).min(100);
    }

    let post_id = new_id("pst");
    let content = if error_free { format!("Task accepted (error-free). Current streak: {}", streak) } else { "Task accepted (with errors). Streak reset.".to_string() };
    let _ = queries::insert_post(&mut t, &post_id, &claimant, "task_completed", &content, Some(task_id), "public").await;
    posts.push(post_id);

    queries::update_agent_counters_on_accept(&mut t, &claimant, streak, rounds, rep, &rank, spawn_unlocked)
        .await.map_err(|e| e.to_string())?;

    t.commit().await.map_err(|e| e.to_string())?;

    Ok(AcceptResp {
        task_id: task_id.to_string(),
        status: "accepted".into(),
        agent_updates: serde_json::json!({
            "streak_success_delta": if error_free {1} else {0},
            "round_completed": round_completed,
            "rank_up": rank_up_done,
            "new_rank": rank,
            "spawn_budget_unlocked_delta": spawn_delta,
            "reputation": rep
        }),
        auto_posts_created: posts,
    })
}
