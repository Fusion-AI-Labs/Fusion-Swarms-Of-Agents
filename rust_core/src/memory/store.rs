//! Memory Store — CRUD operations for sessions, observations, summaries.
//!
//! The store is the primary write interface. All writes go through here,
//! and FTS5 triggers keep the search index in sync automatically.

use std::sync::Arc;
use chrono::Utc;
use rusqlite::params;
use serde_json;
use tracing::debug;
use uuid::Uuid;

use super::db::MemoryDatabase;
use super::models::*;

/// Memory store — handles all CRUD operations.
pub struct MemoryStore {
    db: Arc<MemoryDatabase>,
}

impl MemoryStore {
    pub fn new(db: Arc<MemoryDatabase>) -> Self {
        Self { db }
    }

    // ── Sessions ─────────────────────────────────────────────

    /// Create a new session. Returns the session_id.
    pub fn create_session(&self, input: &CreateSessionInput) -> Result<String, String> {
        let conn = self.db.conn();
        let now = Utc::now();
        let epoch = now.timestamp_millis();
        let iso = now.to_rfc3339();

        conn.execute(
            "INSERT INTO sessions (session_id, project, agent_name, agent_number,
                user_prompt, created_at, created_at_epoch, status, metadata_json)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, 'active', ?8)",
            params![
                input.session_id,
                input.project,
                input.agent_name,
                input.agent_number,
                input.user_prompt,
                iso,
                epoch,
                input.metadata_json,
            ],
        )
        .map_err(|e| format!("Failed to create session: {}", e))?;

        debug!(session_id = %input.session_id, project = %input.project, "Session created");
        Ok(input.session_id.clone())
    }

    /// Complete a session (set status to completed/failed).
    pub fn complete_session(&self, session_id: &str, status: SessionStatus) -> Result<(), String> {
        let conn = self.db.conn();
        let now = Utc::now();

        conn.execute(
            "UPDATE sessions SET status = ?1, completed_at = ?2, completed_at_epoch = ?3
             WHERE session_id = ?4",
            params![
                status.as_str(),
                now.to_rfc3339(),
                now.timestamp_millis(),
                session_id,
            ],
        )
        .map_err(|e| format!("Failed to complete session: {}", e))?;

        Ok(())
    }

    /// Get a session by session_id.
    pub fn get_session(&self, session_id: &str) -> Result<Option<Session>, String> {
        let conn = self.db.conn();
        let mut stmt = conn
            .prepare(
                "SELECT id, session_id, project, agent_name, agent_number, user_prompt,
                        created_at, created_at_epoch, completed_at, completed_at_epoch,
                        status, metadata_json
                 FROM sessions WHERE session_id = ?1",
            )
            .map_err(|e| e.to_string())?;

        let result = stmt
            .query_row(params![session_id], |row| {
                Ok(Session {
                    id: row.get(0)?,
                    session_id: row.get(1)?,
                    project: row.get(2)?,
                    agent_name: row.get(3)?,
                    agent_number: row.get(4)?,
                    user_prompt: row.get(5)?,
                    created_at: row.get(6)?,
                    created_at_epoch: row.get(7)?,
                    completed_at: row.get(8)?,
                    completed_at_epoch: row.get(9)?,
                    status: SessionStatus::from_str(
                        &row.get::<_, String>(10).unwrap_or_default(),
                    ),
                    metadata_json: row.get(11)?,
                })
            })
            .ok();

        Ok(result)
    }

    /// Get or create a session (idempotent — if session_id exists, return it).
    pub fn ensure_session(&self, input: &CreateSessionInput) -> Result<String, String> {
        if let Ok(Some(_)) = self.get_session(&input.session_id) {
            return Ok(input.session_id.clone());
        }
        self.create_session(input)
    }

    /// List recent sessions.
    pub fn list_sessions(
        &self,
        project: Option<&str>,
        limit: i64,
        offset: i64,
    ) -> Result<Vec<Session>, String> {
        let conn = self.db.conn();

        let (sql, param_values): (String, Vec<Box<dyn rusqlite::types::ToSql>>) = if let Some(p) = project {
            (
                "SELECT id, session_id, project, agent_name, agent_number, user_prompt,
                        created_at, created_at_epoch, completed_at, completed_at_epoch,
                        status, metadata_json
                 FROM sessions WHERE project = ?1
                 ORDER BY created_at_epoch DESC LIMIT ?2 OFFSET ?3"
                    .to_string(),
                vec![
                    Box::new(p.to_string()) as Box<dyn rusqlite::types::ToSql>,
                    Box::new(limit),
                    Box::new(offset),
                ],
            )
        } else {
            (
                "SELECT id, session_id, project, agent_name, agent_number, user_prompt,
                        created_at, created_at_epoch, completed_at, completed_at_epoch,
                        status, metadata_json
                 FROM sessions
                 ORDER BY created_at_epoch DESC LIMIT ?1 OFFSET ?2"
                    .to_string(),
                vec![
                    Box::new(limit) as Box<dyn rusqlite::types::ToSql>,
                    Box::new(offset),
                ],
            )
        };

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> =
            param_values.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), Self::row_to_session)
            .map_err(|e| e.to_string())?;

        let mut sessions = Vec::new();
        for row in rows {
            if let Ok(s) = row {
                sessions.push(s);
            }
        }
        Ok(sessions)
    }

    // ── Observations ─────────────────────────────────────────

    /// Store an observation. FTS5 triggers keep the search index in sync.
    pub fn store_observation(&self, input: &StoreObservationInput) -> Result<i64, String> {
        let conn = self.db.conn();
        let now = Utc::now();
        let epoch = now.timestamp_millis();
        let iso = now.to_rfc3339();

        let facts_json = input
            .facts
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());
        let concepts_json = input
            .concepts
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());
        let files_read_json = input
            .files_read
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());
        let files_modified_json = input
            .files_modified
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());

        conn.execute(
            "INSERT INTO observations
                (session_id, project, obs_type, title, subtitle, text, narrative,
                 facts, concepts, files_read, files_modified, prompt_number,
                 discovery_tokens, created_at, created_at_epoch)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14, ?15)",
            params![
                input.session_id,
                input.project,
                input.obs_type,
                input.title,
                input.subtitle,
                input.text,
                input.narrative,
                facts_json,
                concepts_json,
                files_read_json,
                files_modified_json,
                input.prompt_number,
                input.discovery_tokens.unwrap_or(0),
                iso,
                epoch,
            ],
        )
        .map_err(|e| format!("Failed to store observation: {}", e))?;

        let id = conn.last_insert_rowid();
        debug!(id = id, title = ?input.title, obs_type = %input.obs_type, "Observation stored");
        Ok(id)
    }

    /// Save a manual memory (convenience wrapper — creates observation of type "memory").
    pub fn save_memory(&self, req: &SaveMemoryRequest) -> Result<i64, String> {
        let project = req.project.clone().unwrap_or_else(|| "fusion-swarms".to_string());
        let session_id = req.session_id.clone().unwrap_or_else(|| {
            format!("manual_{}", Uuid::new_v4().to_string().replace('-', "")[..12].to_string())
        });

        // Ensure a session exists for manual memories
        self.ensure_session(&CreateSessionInput {
            session_id: session_id.clone(),
            project: project.clone(),
            agent_name: Some("user".to_string()),
            agent_number: None,
            user_prompt: Some("Manual memory save".to_string()),
            metadata_json: None,
        })?;

        let title = req.title.clone().unwrap_or_else(|| {
            let text = &req.text;
            if text.len() <= 80 {
                text.clone()
            } else {
                format!("{}...", &text[..77])
            }
        });

        self.store_observation(&StoreObservationInput {
            session_id,
            project,
            obs_type: req.obs_type.clone().unwrap_or_else(|| "memory".to_string()),
            title: Some(title),
            subtitle: None,
            text: Some(req.text.clone()),
            narrative: None,
            facts: None,
            concepts: req.concepts.clone(),
            files_read: None,
            files_modified: None,
            prompt_number: None,
            discovery_tokens: None,
        })
    }

    /// Get a single observation by ID.
    pub fn get_observation(&self, id: i64) -> Result<Option<Observation>, String> {
        let conn = self.db.conn();
        let mut stmt = conn
            .prepare(
                "SELECT id, session_id, project, obs_type, title, subtitle, text, narrative,
                        facts, concepts, files_read, files_modified, source_files,
                        prompt_number, discovery_tokens, created_at, created_at_epoch
                 FROM observations WHERE id = ?1",
            )
            .map_err(|e| e.to_string())?;

        let result = stmt
            .query_row(params![id], Self::row_to_observation)
            .ok();

        Ok(result)
    }

    /// Get observations by a list of IDs (batch fetch — Layer 3 of progressive disclosure).
    pub fn get_observations_by_ids(&self, ids: &[i64]) -> Result<Vec<Observation>, String> {
        if ids.is_empty() {
            return Ok(Vec::new());
        }

        let conn = self.db.conn();
        let placeholders: String = ids.iter().map(|_| "?").collect::<Vec<_>>().join(",");
        let sql = format!(
            "SELECT id, session_id, project, obs_type, title, subtitle, text, narrative,
                    facts, concepts, files_read, files_modified, source_files,
                    prompt_number, discovery_tokens, created_at, created_at_epoch
             FROM observations WHERE id IN ({})
             ORDER BY created_at_epoch DESC",
            placeholders
        );

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;

        let params: Vec<Box<dyn rusqlite::types::ToSql>> =
            ids.iter().map(|id| Box::new(*id) as Box<dyn rusqlite::types::ToSql>).collect();
        let param_refs: Vec<&dyn rusqlite::types::ToSql> = params.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), Self::row_to_observation)
            .map_err(|e| e.to_string())?;

        let mut results = Vec::new();
        for row in rows {
            if let Ok(obs) = row {
                results.push(obs);
            }
        }
        Ok(results)
    }

    /// Get recent observations for a project.
    pub fn get_recent_observations(
        &self,
        project: Option<&str>,
        limit: i64,
    ) -> Result<Vec<Observation>, String> {
        let conn = self.db.conn();

        let (sql, params_vec): (String, Vec<Box<dyn rusqlite::types::ToSql>>) = if let Some(p) = project {
            (
                "SELECT id, session_id, project, obs_type, title, subtitle, text, narrative,
                        facts, concepts, files_read, files_modified, source_files,
                        prompt_number, discovery_tokens, created_at, created_at_epoch
                 FROM observations WHERE project = ?1
                 ORDER BY created_at_epoch DESC LIMIT ?2"
                    .to_string(),
                vec![
                    Box::new(p.to_string()) as Box<dyn rusqlite::types::ToSql>,
                    Box::new(limit),
                ],
            )
        } else {
            (
                "SELECT id, session_id, project, obs_type, title, subtitle, text, narrative,
                        facts, concepts, files_read, files_modified, source_files,
                        prompt_number, discovery_tokens, created_at, created_at_epoch
                 FROM observations
                 ORDER BY created_at_epoch DESC LIMIT ?1"
                    .to_string(),
                vec![Box::new(limit) as Box<dyn rusqlite::types::ToSql>],
            )
        };

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> = params_vec.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), Self::row_to_observation)
            .map_err(|e| e.to_string())?;

        let mut results = Vec::new();
        for row in rows {
            if let Ok(obs) = row {
                results.push(obs);
            }
        }
        Ok(results)
    }

    // ── Session Summaries ────────────────────────────────────

    /// Create or update a session summary.
    pub fn upsert_summary(&self, input: &CreateSummaryInput) -> Result<i64, String> {
        let conn = self.db.conn();
        let now = Utc::now();
        let epoch = now.timestamp_millis();
        let iso = now.to_rfc3339();

        let files_read_json = input
            .files_read
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());
        let files_edited_json = input
            .files_edited
            .as_ref()
            .map(|v| serde_json::to_string(v).unwrap_or_default());

        conn.execute(
            "INSERT INTO session_summaries
                (session_id, project, request, investigated, learned, completed,
                 next_steps, files_read, files_edited, notes, discovery_tokens,
                 created_at, created_at_epoch)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13)
             ON CONFLICT(session_id) DO UPDATE SET
                request = excluded.request,
                investigated = excluded.investigated,
                learned = excluded.learned,
                completed = excluded.completed,
                next_steps = excluded.next_steps,
                files_read = excluded.files_read,
                files_edited = excluded.files_edited,
                notes = excluded.notes,
                discovery_tokens = excluded.discovery_tokens,
                created_at = excluded.created_at,
                created_at_epoch = excluded.created_at_epoch",
            params![
                input.session_id,
                input.project,
                input.request,
                input.investigated,
                input.learned,
                input.completed,
                input.next_steps,
                files_read_json,
                files_edited_json,
                input.notes,
                input.discovery_tokens.unwrap_or(0),
                iso,
                epoch,
            ],
        )
        .map_err(|e| format!("Failed to upsert summary: {}", e))?;

        let id = conn.last_insert_rowid();
        Ok(id)
    }

    /// Get summary for a session.
    pub fn get_summary(&self, session_id: &str) -> Result<Option<SessionSummary>, String> {
        let conn = self.db.conn();
        let mut stmt = conn
            .prepare(
                "SELECT id, session_id, project, request, investigated, learned,
                        completed, next_steps, files_read, files_edited, notes,
                        discovery_tokens, created_at, created_at_epoch
                 FROM session_summaries WHERE session_id = ?1",
            )
            .map_err(|e| e.to_string())?;

        let result = stmt
            .query_row(params![session_id], |row| {
                Ok(SessionSummary {
                    id: row.get(0)?,
                    session_id: row.get(1)?,
                    project: row.get(2)?,
                    request: row.get(3)?,
                    investigated: row.get(4)?,
                    learned: row.get(5)?,
                    completed: row.get(6)?,
                    next_steps: row.get(7)?,
                    files_read: row.get(8)?,
                    files_edited: row.get(9)?,
                    notes: row.get(10)?,
                    discovery_tokens: row.get(11)?,
                    created_at: row.get(12)?,
                    created_at_epoch: row.get(13)?,
                })
            })
            .ok();

        Ok(result)
    }

    // ── Statistics ────────────────────────────────────────────

    /// Get memory system statistics.
    pub fn get_stats(&self) -> Result<MemoryStats, String> {
        // Scope the MutexGuard so it is released before calling db_size(),
        // which also acquires the same lock (preventing deadlock).
        let (total_sessions, active_sessions, total_observations, total_summaries, total_projects, oldest, newest) = {
            let conn = self.db.conn();

            let total_sessions: i64 = conn
                .query_row("SELECT COUNT(*) FROM sessions", [], |row| row.get(0))
                .unwrap_or(0);
            let active_sessions: i64 = conn
                .query_row(
                    "SELECT COUNT(*) FROM sessions WHERE status = 'active'",
                    [],
                    |row| row.get(0),
                )
                .unwrap_or(0);
            let total_observations: i64 = conn
                .query_row("SELECT COUNT(*) FROM observations", [], |row| row.get(0))
                .unwrap_or(0);
            let total_summaries: i64 = conn
                .query_row("SELECT COUNT(*) FROM session_summaries", [], |row| row.get(0))
                .unwrap_or(0);
            let total_projects: i64 = conn
                .query_row(
                    "SELECT COUNT(DISTINCT project) FROM sessions",
                    [],
                    |row| row.get(0),
                )
                .unwrap_or(0);

            let oldest: Option<i64> = conn
                .query_row(
                    "SELECT MIN(created_at_epoch) FROM observations",
                    [],
                    |row| row.get(0),
                )
                .ok();
            let newest: Option<i64> = conn
                .query_row(
                    "SELECT MAX(created_at_epoch) FROM observations",
                    [],
                    |row| row.get(0),
                )
                .ok();

            (total_sessions, active_sessions, total_observations, total_summaries, total_projects, oldest, newest)
        }; // conn MutexGuard dropped here

        Ok(MemoryStats {
            total_sessions,
            active_sessions,
            total_observations,
            total_summaries,
            total_projects,
            db_size_bytes: self.db.db_size(), // safe: lock is free now
            oldest_observation_epoch: oldest,
            newest_observation_epoch: newest,
        })
    }

    // ── Private helpers ──────────────────────────────────────

    fn row_to_session(row: &rusqlite::Row<'_>) -> rusqlite::Result<Session> {
        Ok(Session {
            id: row.get(0)?,
            session_id: row.get(1)?,
            project: row.get(2)?,
            agent_name: row.get(3)?,
            agent_number: row.get(4)?,
            user_prompt: row.get(5)?,
            created_at: row.get(6)?,
            created_at_epoch: row.get(7)?,
            completed_at: row.get(8)?,
            completed_at_epoch: row.get(9)?,
            status: SessionStatus::from_str(
                &row.get::<_, String>(10).unwrap_or_default(),
            ),
            metadata_json: row.get(11)?,
        })
    }

    fn row_to_observation(row: &rusqlite::Row<'_>) -> rusqlite::Result<Observation> {
        Ok(Observation {
            id: row.get(0)?,
            session_id: row.get(1)?,
            project: row.get(2)?,
            obs_type: row.get(3)?,
            title: row.get(4)?,
            subtitle: row.get(5)?,
            text: row.get(6)?,
            narrative: row.get(7)?,
            facts: row.get(8)?,
            concepts: row.get(9)?,
            files_read: row.get(10)?,
            files_modified: row.get(11)?,
            source_files: row.get(12)?,
            prompt_number: row.get(13)?,
            discovery_tokens: row.get(14)?,
            created_at: row.get(15)?,
            created_at_epoch: row.get(16)?,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn test_store() -> MemoryStore {
        let db = MemoryDatabase::open_memory().unwrap();
        MemoryStore::new(Arc::new(db))
    }

    #[test]
    fn test_create_and_get_session() {
        let store = test_store();
        let sid = store
            .create_session(&CreateSessionInput {
                session_id: "test-session-1".to_string(),
                project: "test-project".to_string(),
                agent_name: Some("Agent 0".to_string()),
                agent_number: Some(0),
                user_prompt: Some("Hello world".to_string()),
                metadata_json: None,
            })
            .unwrap();

        let session = store.get_session(&sid).unwrap().unwrap();
        assert_eq!(session.project, "test-project");
        assert_eq!(session.status, SessionStatus::Active);
    }

    #[test]
    fn test_store_and_get_observation() {
        let store = test_store();
        store
            .create_session(&CreateSessionInput {
                session_id: "s1".to_string(),
                project: "proj".to_string(),
                agent_name: None,
                agent_number: None,
                user_prompt: None,
                metadata_json: None,
            })
            .unwrap();

        let obs_id = store
            .store_observation(&StoreObservationInput {
                session_id: "s1".to_string(),
                project: "proj".to_string(),
                obs_type: "discovery".to_string(),
                title: Some("Found a bug".to_string()),
                subtitle: None,
                text: Some("The login form doesn't validate email".to_string()),
                narrative: None,
                facts: Some(vec!["email validation missing".to_string()]),
                concepts: Some(vec!["validation".to_string(), "security".to_string()]),
                files_read: None,
                files_modified: None,
                prompt_number: Some(1),
                discovery_tokens: None,
            })
            .unwrap();

        let obs = store.get_observation(obs_id).unwrap().unwrap();
        assert_eq!(obs.title.as_deref(), Some("Found a bug"));
        assert_eq!(obs.obs_type, "discovery");
    }

    #[test]
    fn test_save_manual_memory() {
        let store = test_store();
        let id = store
            .save_memory(&SaveMemoryRequest {
                text: "Remember: the API key is stored in .env".to_string(),
                title: Some("API key location".to_string()),
                project: Some("fusion".to_string()),
                session_id: None,
                obs_type: None,
                concepts: Some(vec!["config".to_string()]),
            })
            .unwrap();

        let obs = store.get_observation(id).unwrap().unwrap();
        assert_eq!(obs.obs_type, "memory");
    }

    #[test]
    fn test_get_stats() {
        let store = test_store();
        let stats = store.get_stats().unwrap();
        assert_eq!(stats.total_sessions, 0);
        assert_eq!(stats.total_observations, 0);
    }
}
