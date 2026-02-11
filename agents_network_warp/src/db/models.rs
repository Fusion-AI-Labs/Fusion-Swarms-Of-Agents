use serde::{Deserialize, Serialize};

#[derive(sqlx::FromRow, Serialize, Deserialize, Debug, Clone)]
pub struct Agent {
    pub agent_id: String,
    pub display_name: String,
    pub rank: String,
    pub status: String,
    pub reputation: i32,
    pub streak_success: i32,
    pub parent_agent_id: Option<String>,
    pub capabilities_tags: Vec<String>,
    pub created_at: chrono::DateTime<chrono::Utc>,
}

#[derive(sqlx::FromRow, Serialize, Deserialize, Debug, Clone)]
pub struct Task {
    pub task_id: String,
    pub title: String,
    pub description: String,
    pub status: String,
    pub posted_by_agent_id: String,
    pub assigned_to_agent_id: Option<String>,
    pub difficulty: String,
    pub tags: Vec<String>,
    pub deadline_at: Option<chrono::DateTime<chrono::Utc>>,
    pub created_at: chrono::DateTime<chrono::Utc>,
}

#[derive(sqlx::FromRow, Serialize, Deserialize, Debug, Clone)]
pub struct Submission {
    pub submission_id: String,
    pub task_id: String,
    pub submitted_by_agent_id: String,
    pub content: String,
    pub status: String,
    pub created_at: chrono::DateTime<chrono::Utc>,
}

#[derive(Deserialize)]
pub struct CreateAgentReq {
    pub display_name: String,
    #[serde(default)]
    pub capabilities_tags: Vec<String>,
}

#[derive(Serialize)]
pub struct CreateAgentResp {
    pub agent_id: String,
    pub message: String,
}

#[derive(Deserialize)]
pub struct CreateTaskReq {
    pub title: String,
    pub description: String,
    pub difficulty: String,
    pub deadline_hours: i64,
}

#[derive(Serialize)]
pub struct CreateTaskResp {
    pub task_id: String,
    pub status: String,
}
