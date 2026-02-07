//! Data models for the Unlimited Memory system.
//!
//! Mirrors claude-mem's TypeScript types, ported to Rust structs with Serde.

use serde::{Deserialize, Serialize};

// ── Observation Types ────────────────────────────────────────────

/// The category of an observation.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum ObservationType {
    Decision,
    Bugfix,
    Feature,
    Refactor,
    Discovery,
    Change,
    Memory,   // manually saved memory
    System,   // system-generated observation
}

impl ObservationType {
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::Decision => "decision",
            Self::Bugfix => "bugfix",
            Self::Feature => "feature",
            Self::Refactor => "refactor",
            Self::Discovery => "discovery",
            Self::Change => "change",
            Self::Memory => "memory",
            Self::System => "system",
        }
    }

    pub fn from_str(s: &str) -> Self {
        match s.to_lowercase().as_str() {
            "decision" => Self::Decision,
            "bugfix" => Self::Bugfix,
            "feature" => Self::Feature,
            "refactor" => Self::Refactor,
            "discovery" => Self::Discovery,
            "change" => Self::Change,
            "memory" => Self::Memory,
            "system" => Self::System,
            _ => Self::Discovery,
        }
    }
}

// ── Session ──────────────────────────────────────────────────────

/// A memory session — one per agent conversation / task execution.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Session {
    pub id: i64,
    pub session_id: String,
    pub project: String,
    pub agent_name: Option<String>,
    pub agent_number: Option<i32>,
    pub user_prompt: Option<String>,
    pub created_at: String,
    pub created_at_epoch: i64,
    pub completed_at: Option<String>,
    pub completed_at_epoch: Option<i64>,
    pub status: SessionStatus,
    pub metadata_json: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum SessionStatus {
    Active,
    Completed,
    Failed,
}

impl SessionStatus {
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::Active => "active",
            Self::Completed => "completed",
            Self::Failed => "failed",
        }
    }

    pub fn from_str(s: &str) -> Self {
        match s {
            "completed" => Self::Completed,
            "failed" => Self::Failed,
            _ => Self::Active,
        }
    }
}

/// Input for creating a new session.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreateSessionInput {
    pub session_id: String,
    pub project: String,
    pub agent_name: Option<String>,
    pub agent_number: Option<i32>,
    pub user_prompt: Option<String>,
    pub metadata_json: Option<String>,
}

// ── Observation ──────────────────────────────────────────────────

/// A single observation — what the agent noticed, decided, or learned.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Observation {
    pub id: i64,
    pub session_id: String,
    pub project: String,
    pub obs_type: String,
    pub title: Option<String>,
    pub subtitle: Option<String>,
    pub text: Option<String>,
    pub narrative: Option<String>,
    pub facts: Option<String>,      // JSON array
    pub concepts: Option<String>,   // JSON array
    pub files_read: Option<String>, // JSON array
    pub files_modified: Option<String>, // JSON array
    pub source_files: Option<String>,
    pub prompt_number: Option<i32>,
    pub discovery_tokens: i32,
    pub created_at: String,
    pub created_at_epoch: i64,
}

/// Input for storing a new observation.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StoreObservationInput {
    pub session_id: String,
    pub project: String,
    #[serde(rename = "type")]
    pub obs_type: String,
    pub title: Option<String>,
    pub subtitle: Option<String>,
    pub text: Option<String>,
    pub narrative: Option<String>,
    pub facts: Option<Vec<String>>,
    pub concepts: Option<Vec<String>>,
    pub files_read: Option<Vec<String>>,
    pub files_modified: Option<Vec<String>>,
    pub prompt_number: Option<i32>,
    pub discovery_tokens: Option<i32>,
}

/// Compact observation result for search index (Layer 1 — low token cost).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ObservationIndex {
    pub id: i64,
    pub title: Option<String>,
    pub obs_type: String,
    pub project: String,
    pub created_at: String,
    pub rank: Option<f64>,
}

// ── Session Summary ──────────────────────────────────────────────

/// Structured summary of a session — what was requested, investigated,
/// learned, completed, and next steps.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SessionSummary {
    pub id: i64,
    pub session_id: String,
    pub project: String,
    pub request: Option<String>,
    pub investigated: Option<String>,
    pub learned: Option<String>,
    pub completed: Option<String>,
    pub next_steps: Option<String>,
    pub files_read: Option<String>,
    pub files_edited: Option<String>,
    pub notes: Option<String>,
    pub discovery_tokens: i32,
    pub created_at: String,
    pub created_at_epoch: i64,
}

/// Input for creating a session summary.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreateSummaryInput {
    pub session_id: String,
    pub project: String,
    pub request: Option<String>,
    pub investigated: Option<String>,
    pub learned: Option<String>,
    pub completed: Option<String>,
    pub next_steps: Option<String>,
    pub files_read: Option<Vec<String>>,
    pub files_edited: Option<Vec<String>>,
    pub notes: Option<String>,
    pub discovery_tokens: Option<i32>,
}

// ── Search ───────────────────────────────────────────────────────

/// Search query parameters.
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct SearchQuery {
    pub query: Option<String>,
    pub project: Option<String>,
    pub obs_type: Option<Vec<String>>,
    pub concepts: Option<Vec<String>>,
    pub files: Option<Vec<String>>,
    pub date_start: Option<String>,
    pub date_end: Option<String>,
    pub limit: Option<i64>,
    pub offset: Option<i64>,
    pub order_by: Option<String>, // "date_asc" or "date_desc"
}

/// Search results container.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SearchResults {
    pub observations: Vec<ObservationIndex>,
    pub sessions: Vec<SessionIndex>,
    pub total_count: i64,
    pub query: String,
    pub strategy: String, // "fts5", "sqlite", "hybrid"
    pub fell_back: bool,
}

/// Compact session result for search.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SessionIndex {
    pub id: i64,
    pub session_id: String,
    pub project: String,
    pub agent_name: Option<String>,
    pub status: String,
    pub created_at: String,
    pub observation_count: i64,
}

// ── Timeline ─────────────────────────────────────────────────────

/// A single timeline item (observation, summary, or session marker).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TimelineItem {
    pub id: i64,
    pub item_type: String,     // "observation", "summary", "session_start", "session_end"
    pub title: Option<String>,
    pub subtitle: Option<String>,
    pub obs_type: Option<String>,
    pub project: String,
    pub session_id: String,
    pub created_at_epoch: i64,
    pub created_at: String,
    pub is_anchor: bool,
}

/// Timeline query parameters.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TimelineQuery {
    pub anchor: Option<i64>,       // observation ID to center on
    pub anchor_query: Option<String>, // find anchor by search
    pub depth_before: Option<i64>,
    pub depth_after: Option<i64>,
    pub project: Option<String>,
}

// ── Context ──────────────────────────────────────────────────────

/// Generated context for agent prompt injection.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryContext {
    pub header: String,
    pub recent_observations: Vec<String>,
    pub session_summary: Option<String>,
    pub relevant_memories: Vec<String>,
    pub footer: String,
    pub total_tokens_estimate: usize,
}

// ── API Request/Response ─────────────────────────────────────────

/// API request for saving a manual memory.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SaveMemoryRequest {
    pub text: String,
    pub title: Option<String>,
    pub project: Option<String>,
    pub session_id: Option<String>,
    pub obs_type: Option<String>,
    pub concepts: Option<Vec<String>>,
}

/// Generic API response wrapper.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApiResponse<T: Serialize> {
    pub success: bool,
    pub data: Option<T>,
    pub error: Option<String>,
}

impl<T: Serialize> ApiResponse<T> {
    pub fn ok(data: T) -> Self {
        Self { success: true, data: Some(data), error: None }
    }

    pub fn err(msg: impl Into<String>) -> Self {
        Self { success: false, data: None, error: Some(msg.into()) }
    }
}

// ── Stats ────────────────────────────────────────────────────────

/// Memory system statistics.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemoryStats {
    pub total_sessions: i64,
    pub active_sessions: i64,
    pub total_observations: i64,
    pub total_summaries: i64,
    pub total_projects: i64,
    pub db_size_bytes: u64,
    pub oldest_observation_epoch: Option<i64>,
    pub newest_observation_epoch: Option<i64>,
}
