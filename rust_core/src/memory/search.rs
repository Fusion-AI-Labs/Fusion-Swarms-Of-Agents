//! Search Engine — FTS5 full-text search + SQLite filtering.
//!
//! Implements the 3-layer progressive disclosure pattern from claude-mem:
//! 1. search() → compact index with IDs (~50-100 tokens/result)
//! 2. timeline() → chronological context around results
//! 3. get_observations() → full details for filtered IDs

use std::sync::Arc;
use tracing::debug;

use super::db::MemoryDatabase;
use super::models::*;

/// Search engine with FTS5 full-text search and SQL filtering.
pub struct SearchEngine {
    db: Arc<MemoryDatabase>,
    fts_enabled: bool,
}

impl SearchEngine {
    pub fn new(db: Arc<MemoryDatabase>, fts_enabled: bool) -> Self {
        Self { db, fts_enabled }
    }

    /// Layer 1: Search — returns compact index with IDs (low token cost).
    /// Uses FTS5 when a query string is provided, falls back to SQL filtering.
    pub fn search(&self, query: &SearchQuery) -> Result<SearchResults, String> {
        let conn = self.db.conn();

        // Decide strategy
        let (observations, strategy) = if let Some(ref q) = query.query {
            if self.fts_enabled && !q.is_empty() {
                // FTS5 full-text search
                let results = self.fts_search(&conn, q, query)?;
                (results, "fts5".to_string())
            } else {
                let results = self.sql_search(&conn, query)?;
                (results, "sqlite".to_string())
            }
        } else {
            let results = self.sql_search(&conn, query)?;
            (results, "sqlite".to_string())
        };

        let total_count = observations.len() as i64;

        // Also search sessions if we have a query
        let sessions = if query.query.is_some() {
            self.search_sessions(&conn, query)?
        } else {
            Vec::new()
        };

        Ok(SearchResults {
            observations,
            sessions,
            total_count,
            query: query.query.clone().unwrap_or_default(),
            strategy,
            fell_back: false,
        })
    }

    /// FTS5 full-text search on observations.
    fn fts_search(
        &self,
        conn: &rusqlite::Connection,
        query: &str,
        opts: &SearchQuery,
    ) -> Result<Vec<ObservationIndex>, String> {
        let limit = opts.limit.unwrap_or(20);
        let offset = opts.offset.unwrap_or(0);

        // Build FTS5 match expression — escape special chars
        let fts_query = Self::sanitize_fts_query(query);

        let mut conditions = vec!["observations_fts MATCH ?1".to_string()];
        let mut param_values: Vec<Box<dyn rusqlite::types::ToSql>> =
            vec![Box::new(fts_query.clone())];
        let mut param_idx = 2;

        if let Some(ref project) = opts.project {
            conditions.push(format!("o.project = ?{}", param_idx));
            param_values.push(Box::new(project.clone()));
            param_idx += 1;
        }

        if let Some(ref types) = opts.obs_type {
            if !types.is_empty() {
                let placeholders: Vec<String> = types
                    .iter()
                    .enumerate()
                    .map(|(i, _)| format!("?{}", param_idx + i))
                    .collect();
                conditions.push(format!("o.obs_type IN ({})", placeholders.join(",")));
                for t in types {
                    param_values.push(Box::new(t.clone()));
                }
                param_idx += types.len();
            }
        }

        // Date range filters
        if let Some(ref ds) = opts.date_start {
            conditions.push(format!("o.created_at >= ?{}", param_idx));
            param_values.push(Box::new(ds.clone()));
            param_idx += 1;
        }
        if let Some(ref de) = opts.date_end {
            conditions.push(format!("o.created_at <= ?{}", param_idx));
            param_values.push(Box::new(de.clone()));
            param_idx += 1;
        }

        let where_clause = conditions.join(" AND ");

        let sql = format!(
            "SELECT o.id, o.title, o.obs_type, o.project, o.created_at, rank
             FROM observations_fts
             JOIN observations o ON observations_fts.rowid = o.id
             WHERE {}
             ORDER BY rank
             LIMIT ?{} OFFSET ?{}",
            where_clause,
            param_idx,
            param_idx + 1
        );

        param_values.push(Box::new(limit));
        param_values.push(Box::new(offset));

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> =
            param_values.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), |row| {
                Ok(ObservationIndex {
                    id: row.get(0)?,
                    title: row.get(1)?,
                    obs_type: row.get(2)?,
                    project: row.get(3)?,
                    created_at: row.get(4)?,
                    rank: row.get(5)?,
                })
            })
            .map_err(|e| e.to_string())?;

        let mut results = Vec::new();
        for row in rows {
            if let Ok(obs) = row {
                results.push(obs);
            }
        }

        debug!(
            query = %query,
            fts = %fts_query,
            results = results.len(),
            "FTS5 search complete"
        );

        Ok(results)
    }

    /// SQL-only search (no FTS5 — filter by project, type, date).
    fn sql_search(
        &self,
        conn: &rusqlite::Connection,
        opts: &SearchQuery,
    ) -> Result<Vec<ObservationIndex>, String> {
        let limit = opts.limit.unwrap_or(20);
        let offset = opts.offset.unwrap_or(0);
        let order = if opts.order_by.as_deref() == Some("date_asc") {
            "ASC"
        } else {
            "DESC"
        };

        let mut conditions: Vec<String> = Vec::new();
        let mut param_values: Vec<Box<dyn rusqlite::types::ToSql>> = Vec::new();
        let mut param_idx = 1;

        if let Some(ref project) = opts.project {
            conditions.push(format!("project = ?{}", param_idx));
            param_values.push(Box::new(project.clone()));
            param_idx += 1;
        }

        if let Some(ref types) = opts.obs_type {
            if !types.is_empty() {
                let placeholders: Vec<String> = types
                    .iter()
                    .enumerate()
                    .map(|(i, _)| format!("?{}", param_idx + i))
                    .collect();
                conditions.push(format!("obs_type IN ({})", placeholders.join(",")));
                for t in types {
                    param_values.push(Box::new(t.clone()));
                }
                param_idx += types.len();
            }
        }

        if let Some(ref ds) = opts.date_start {
            conditions.push(format!("created_at >= ?{}", param_idx));
            param_values.push(Box::new(ds.clone()));
            param_idx += 1;
        }
        if let Some(ref de) = opts.date_end {
            conditions.push(format!("created_at <= ?{}", param_idx));
            param_values.push(Box::new(de.clone()));
            param_idx += 1;
        }

        // LIKE-based text search as fallback when FTS not available
        if let Some(ref q) = opts.query {
            if !q.is_empty() {
                conditions.push(format!(
                    "(title LIKE ?{p} OR text LIKE ?{p} OR narrative LIKE ?{p} OR concepts LIKE ?{p})",
                    p = param_idx
                ));
                param_values.push(Box::new(format!("%{}%", q)));
                param_idx += 1;
            }
        }

        let where_clause = if conditions.is_empty() {
            String::new()
        } else {
            format!("WHERE {}", conditions.join(" AND "))
        };

        let sql = format!(
            "SELECT id, title, obs_type, project, created_at, NULL as rank
             FROM observations
             {}
             ORDER BY created_at_epoch {}
             LIMIT ?{} OFFSET ?{}",
            where_clause, order, param_idx, param_idx + 1
        );

        param_values.push(Box::new(limit));
        param_values.push(Box::new(offset));

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> =
            param_values.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), |row| {
                Ok(ObservationIndex {
                    id: row.get(0)?,
                    title: row.get(1)?,
                    obs_type: row.get(2)?,
                    project: row.get(3)?,
                    created_at: row.get(4)?,
                    rank: row.get(5)?,
                })
            })
            .map_err(|e| e.to_string())?;

        let mut results = Vec::new();
        for row in rows {
            if let Ok(obs) = row {
                results.push(obs);
            }
        }
        Ok(results)
    }

    /// Search sessions matching the query.
    fn search_sessions(
        &self,
        conn: &rusqlite::Connection,
        opts: &SearchQuery,
    ) -> Result<Vec<SessionIndex>, String> {
        let limit = opts.limit.unwrap_or(10);

        let mut conditions: Vec<String> = Vec::new();
        let mut param_values: Vec<Box<dyn rusqlite::types::ToSql>> = Vec::new();
        let mut param_idx = 1;

        if let Some(ref project) = opts.project {
            conditions.push(format!("s.project = ?{}", param_idx));
            param_values.push(Box::new(project.clone()));
            param_idx += 1;
        }

        if let Some(ref q) = opts.query {
            if !q.is_empty() {
                conditions.push(format!("(s.user_prompt LIKE ?{p} OR s.agent_name LIKE ?{p})", p = param_idx));
                param_values.push(Box::new(format!("%{}%", q)));
                param_idx += 1;
            }
        }

        let where_clause = if conditions.is_empty() {
            String::new()
        } else {
            format!("WHERE {}", conditions.join(" AND "))
        };

        let sql = format!(
            "SELECT s.id, s.session_id, s.project, s.agent_name, s.status, s.created_at,
                    (SELECT COUNT(*) FROM observations o WHERE o.session_id = s.session_id) as obs_count
             FROM sessions s
             {}
             ORDER BY s.created_at_epoch DESC
             LIMIT ?{}",
            where_clause, param_idx
        );

        param_values.push(Box::new(limit));

        let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
        let param_refs: Vec<&dyn rusqlite::types::ToSql> =
            param_values.iter().map(|p| &**p).collect();

        let rows = stmt
            .query_map(param_refs.as_slice(), |row| {
                Ok(SessionIndex {
                    id: row.get(0)?,
                    session_id: row.get(1)?,
                    project: row.get(2)?,
                    agent_name: row.get(3)?,
                    status: row.get(4)?,
                    created_at: row.get(5)?,
                    observation_count: row.get(6)?,
                })
            })
            .map_err(|e| e.to_string())?;

        let mut results = Vec::new();
        for row in rows {
            if let Ok(s) = row {
                results.push(s);
            }
        }
        Ok(results)
    }

    /// Sanitize a user query for FTS5 MATCH syntax.
    /// Escapes special characters and handles common patterns.
    fn sanitize_fts_query(input: &str) -> String {
        // Remove FTS5 special operators that could cause syntax errors
        let cleaned = input
            .replace('"', "")
            .replace('*', "")
            .replace('(', "")
            .replace(')', "")
            .replace('{', "")
            .replace('}', "");

        // Split into words and rejoin — basic tokenization
        let words: Vec<&str> = cleaned.split_whitespace().filter(|w| !w.is_empty()).collect();

        if words.is_empty() {
            return "\"\"".to_string();
        }

        // If single word, just return it
        if words.len() == 1 {
            return format!("\"{}\"", words[0]);
        }

        // Multiple words: use implicit AND (FTS5 default)
        words
            .iter()
            .map(|w| format!("\"{}\"", w))
            .collect::<Vec<_>>()
            .join(" ")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use super::super::store::MemoryStore;

    fn setup() -> (MemoryStore, SearchEngine) {
        let db = MemoryDatabase::open_memory().unwrap();
        let db = Arc::new(db);
        let store = MemoryStore::new(Arc::clone(&db));
        let search = SearchEngine::new(Arc::clone(&db), true);
        (store, search)
    }

    #[test]
    fn test_empty_search() {
        let (_store, search) = setup();
        let results = search.search(&SearchQuery::default()).unwrap();
        assert_eq!(results.observations.len(), 0);
        assert_eq!(results.strategy, "sqlite");
    }

    #[test]
    fn test_fts_search() {
        let (store, search) = setup();

        // Create session and observations
        store
            .create_session(&CreateSessionInput {
                session_id: "s1".to_string(),
                project: "test".to_string(),
                agent_name: None,
                agent_number: None,
                user_prompt: None,
                metadata_json: None,
            })
            .unwrap();

        store
            .store_observation(&StoreObservationInput {
                session_id: "s1".to_string(),
                project: "test".to_string(),
                obs_type: "discovery".to_string(),
                title: Some("Authentication bypass vulnerability".to_string()),
                subtitle: None,
                text: Some("Found SQL injection in login form".to_string()),
                narrative: None,
                facts: None,
                concepts: Some(vec!["security".to_string()]),
                files_read: None,
                files_modified: None,
                prompt_number: None,
                discovery_tokens: None,
            })
            .unwrap();

        store
            .store_observation(&StoreObservationInput {
                session_id: "s1".to_string(),
                project: "test".to_string(),
                obs_type: "feature".to_string(),
                title: Some("Added rate limiting".to_string()),
                subtitle: None,
                text: Some("Implemented token bucket rate limiter".to_string()),
                narrative: None,
                facts: None,
                concepts: None,
                files_read: None,
                files_modified: None,
                prompt_number: None,
                discovery_tokens: None,
            })
            .unwrap();

        // Search for "security"
        let results = search
            .search(&SearchQuery {
                query: Some("authentication".to_string()),
                ..Default::default()
            })
            .unwrap();

        assert_eq!(results.strategy, "fts5");
        assert!(results.observations.len() >= 1);
        assert_eq!(
            results.observations[0].title.as_deref(),
            Some("Authentication bypass vulnerability")
        );
    }

    #[test]
    fn test_sanitize_fts() {
        assert_eq!(SearchEngine::sanitize_fts_query("hello world"), "\"hello\" \"world\"");
        assert_eq!(SearchEngine::sanitize_fts_query("test"), "\"test\"");
        assert_eq!(SearchEngine::sanitize_fts_query("a*b(c)"), "\"abc\"");
    }
}
