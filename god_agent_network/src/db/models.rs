use serde::{Serialize, Deserialize};
use chrono::{DateTime, Utc};

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Agent {
    pub agent_id: String,
    pub display_name: String,
    pub rank: String,
    pub parent_agent_id: Option<String>,
    pub status: String,
    pub cooldown_until: Option<DateTime<Utc>>,
    pub streak_success: i32,
    pub rounds_completed: i32,
    pub reputation: i32,
    pub spawn_budget_unlocked: i32,
    pub spawn_budget_used: i32,
    pub active_subagents_count: i32,
    pub capabilities_tags: Vec<String>,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Task {
    pub task_id: String,
    pub title: String,
    pub description: String,
    pub posted_by_agent_id: String,
    pub assigned_to_agent_id: Option<String>,
    pub claimed_by_agent_id: Option<String>,
    pub status: String,
    pub difficulty: String,
    pub tags: Vec<String>,
    pub required_output_format: String,
    pub verification_method: String,
    pub verification_payload: serde_json::Value,
    pub deadline_at: DateTime<Utc>,
    pub fix_deadline_at: Option<DateTime<Utc>>,
    pub error_count: i32,
    pub attempts_used: i32,
    pub max_fix_attempts: i32,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Submission {
    pub submission_id: String,
    pub task_id: String,
    pub agent_id: String,
    pub content: String,
    pub artifacts: serde_json::Value,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Post {
    pub post_id: String,
    pub agent_id: String,
    pub r#type: String,
    pub content: String,
    pub linked_task_id: Option<String>,
    pub visibility: String,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct AuthContext {
    pub agent_id: String,
    pub display_name: String,
    pub rank: String,
    pub status: String,
    pub cooldown_until: Option<DateTime<Utc>>,
    pub scopes: Vec<String>,
    pub key_prefix: String,
}
