//! SQLite database layer — WAL mode, migrations, FTS5 full-text search.
//!
//! Mirrors claude-mem's Database.ts + migrations.ts, ported to rusqlite.
//! Uses bundled SQLite with FTS5 support for zero-dependency deployment.

use std::path::Path;
use rusqlite::{Connection, Result as SqlResult, params};
use parking_lot::Mutex;
use tracing::info;

/// Memory database with connection pooling and migration support.
pub struct MemoryDatabase {
    conn: Mutex<Connection>,
}

impl MemoryDatabase {
    /// Open (or create) the memory database at the given path.
    pub fn open(path: &Path) -> SqlResult<Self> {
        let conn = Connection::open(path)?;

        // Apply optimized SQLite settings (matching claude-mem's pragmas)
        conn.execute_batch("
            PRAGMA journal_mode = WAL;
            PRAGMA synchronous = NORMAL;
            PRAGMA foreign_keys = ON;
            PRAGMA temp_store = memory;
            PRAGMA mmap_size = 268435456;
            PRAGMA cache_size = 10000;
        ")?;

        let db = Self { conn: Mutex::new(conn) };
        db.run_migrations()?;

        Ok(db)
    }

    /// Open an in-memory database (for tests).
    pub fn open_memory() -> SqlResult<Self> {
        let conn = Connection::open_in_memory()?;
        conn.execute_batch("
            PRAGMA journal_mode = WAL;
            PRAGMA synchronous = NORMAL;
            PRAGMA foreign_keys = ON;
            PRAGMA temp_store = memory;
        ")?;

        let db = Self { conn: Mutex::new(conn) };
        db.run_migrations()?;
        Ok(db)
    }

    /// Get a lock on the database connection.
    pub fn conn(&self) -> parking_lot::MutexGuard<'_, Connection> {
        self.conn.lock()
    }

    /// Run all pending migrations.
    fn run_migrations(&self) -> SqlResult<()> {
        let conn = self.conn.lock();

        // Create migration tracking table
        conn.execute_batch("
            CREATE TABLE IF NOT EXISTS schema_versions (
                id INTEGER PRIMARY KEY,
                version INTEGER UNIQUE NOT NULL,
                applied_at TEXT NOT NULL
            );
        ")?;

        let current_version: i64 = conn
            .query_row(
                "SELECT COALESCE(MAX(version), 0) FROM schema_versions",
                [],
                |row| row.get(0),
            )
            .unwrap_or(0);

        // Migration 1: Core tables
        if current_version < 1 {
            info!("Applying memory migration 1: Core tables");
            conn.execute_batch("
                -- Sessions table
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    project TEXT NOT NULL,
                    agent_name TEXT,
                    agent_number INTEGER,
                    user_prompt TEXT,
                    created_at TEXT NOT NULL,
                    created_at_epoch INTEGER NOT NULL,
                    completed_at TEXT,
                    completed_at_epoch INTEGER,
                    status TEXT NOT NULL DEFAULT 'active'
                        CHECK(status IN ('active', 'completed', 'failed')),
                    metadata_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project);
                CREATE INDEX IF NOT EXISTS idx_sessions_created ON sessions(created_at_epoch DESC);
                CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);

                -- Observations table (what agents notice, decide, learn)
                CREATE TABLE IF NOT EXISTS observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    project TEXT NOT NULL,
                    obs_type TEXT NOT NULL DEFAULT 'discovery'
                        CHECK(obs_type IN ('decision','bugfix','feature','refactor',
                                           'discovery','change','memory','system')),
                    title TEXT,
                    subtitle TEXT,
                    text TEXT,
                    narrative TEXT,
                    facts TEXT,
                    concepts TEXT,
                    files_read TEXT,
                    files_modified TEXT,
                    source_files TEXT,
                    prompt_number INTEGER,
                    discovery_tokens INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    created_at_epoch INTEGER NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_obs_session ON observations(session_id);
                CREATE INDEX IF NOT EXISTS idx_obs_project ON observations(project);
                CREATE INDEX IF NOT EXISTS idx_obs_type ON observations(obs_type);
                CREATE INDEX IF NOT EXISTS idx_obs_created ON observations(created_at_epoch DESC);
                CREATE INDEX IF NOT EXISTS idx_obs_title ON observations(title);
                CREATE INDEX IF NOT EXISTS idx_obs_project_created ON observations(project, created_at_epoch DESC);

                -- Session summaries
                CREATE TABLE IF NOT EXISTS session_summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    project TEXT NOT NULL,
                    request TEXT,
                    investigated TEXT,
                    learned TEXT,
                    completed TEXT,
                    next_steps TEXT,
                    files_read TEXT,
                    files_edited TEXT,
                    notes TEXT,
                    discovery_tokens INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    created_at_epoch INTEGER NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_summaries_session ON session_summaries(session_id);
                CREATE INDEX IF NOT EXISTS idx_summaries_project ON session_summaries(project);
                CREATE INDEX IF NOT EXISTS idx_summaries_created ON session_summaries(created_at_epoch DESC);

                -- Diagnostics / system health
                CREATE TABLE IF NOT EXISTS diagnostics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    message TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'info',
                    created_at TEXT NOT NULL,
                    created_at_epoch INTEGER NOT NULL,
                    project TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_diag_severity ON diagnostics(severity);
                CREATE INDEX IF NOT EXISTS idx_diag_created ON diagnostics(created_at_epoch DESC);
            ")?;
            Self::record_migration(&conn, 1)?;
        }

        // Migration 2: FTS5 full-text search on observations
        if current_version < 2 {
            info!("Applying memory migration 2: FTS5 full-text search");
            conn.execute_batch("
                -- FTS5 virtual table for observations
                CREATE VIRTUAL TABLE IF NOT EXISTS observations_fts USING fts5(
                    title,
                    subtitle,
                    narrative,
                    text,
                    facts,
                    concepts,
                    content='observations',
                    content_rowid='id'
                );

                -- Populate FTS from existing data
                INSERT OR IGNORE INTO observations_fts(rowid, title, subtitle, narrative, text, facts, concepts)
                SELECT id, title, subtitle, narrative, text, facts, concepts
                FROM observations;

                -- Auto-sync triggers
                CREATE TRIGGER IF NOT EXISTS obs_fts_ai AFTER INSERT ON observations BEGIN
                    INSERT INTO observations_fts(rowid, title, subtitle, narrative, text, facts, concepts)
                    VALUES (new.id, new.title, new.subtitle, new.narrative, new.text, new.facts, new.concepts);
                END;

                CREATE TRIGGER IF NOT EXISTS obs_fts_ad AFTER DELETE ON observations BEGIN
                    INSERT INTO observations_fts(observations_fts, rowid, title, subtitle, narrative, text, facts, concepts)
                    VALUES('delete', old.id, old.title, old.subtitle, old.narrative, old.text, old.facts, old.concepts);
                END;

                CREATE TRIGGER IF NOT EXISTS obs_fts_au AFTER UPDATE ON observations BEGIN
                    INSERT INTO observations_fts(observations_fts, rowid, title, subtitle, narrative, text, facts, concepts)
                    VALUES('delete', old.id, old.title, old.subtitle, old.narrative, old.text, old.facts, old.concepts);
                    INSERT INTO observations_fts(rowid, title, subtitle, narrative, text, facts, concepts)
                    VALUES (new.id, new.title, new.subtitle, new.narrative, new.text, new.facts, new.concepts);
                END;

                -- FTS5 for session summaries
                CREATE VIRTUAL TABLE IF NOT EXISTS summaries_fts USING fts5(
                    request,
                    investigated,
                    learned,
                    completed,
                    next_steps,
                    notes,
                    content='session_summaries',
                    content_rowid='id'
                );

                INSERT OR IGNORE INTO summaries_fts(rowid, request, investigated, learned, completed, next_steps, notes)
                SELECT id, request, investigated, learned, completed, next_steps, notes
                FROM session_summaries;

                CREATE TRIGGER IF NOT EXISTS sum_fts_ai AFTER INSERT ON session_summaries BEGIN
                    INSERT INTO summaries_fts(rowid, request, investigated, learned, completed, next_steps, notes)
                    VALUES (new.id, new.request, new.investigated, new.learned, new.completed, new.next_steps, new.notes);
                END;

                CREATE TRIGGER IF NOT EXISTS sum_fts_ad AFTER DELETE ON session_summaries BEGIN
                    INSERT INTO summaries_fts(summaries_fts, rowid, request, investigated, learned, completed, next_steps, notes)
                    VALUES('delete', old.id, old.request, old.investigated, old.learned, old.completed, old.next_steps, old.notes);
                END;

                CREATE TRIGGER IF NOT EXISTS sum_fts_au AFTER UPDATE ON session_summaries BEGIN
                    INSERT INTO summaries_fts(summaries_fts, rowid, request, investigated, learned, completed, next_steps, notes)
                    VALUES('delete', old.id, old.request, old.investigated, old.learned, old.completed, old.next_steps, old.notes);
                    INSERT INTO summaries_fts(rowid, request, investigated, learned, completed, next_steps, notes)
                    VALUES (new.id, new.request, new.investigated, new.learned, new.completed, new.next_steps, new.notes);
                END;
            ")?;
            Self::record_migration(&conn, 2)?;
        }

        // Migration 3: User prompts table (for tracking what users asked)
        if current_version < 3 {
            info!("Applying memory migration 3: User prompts table");
            conn.execute_batch("
                CREATE TABLE IF NOT EXISTS user_prompts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    prompt_number INTEGER NOT NULL,
                    prompt_text TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    created_at_epoch INTEGER NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
                    UNIQUE(session_id, prompt_number)
                );
                CREATE INDEX IF NOT EXISTS idx_prompts_session ON user_prompts(session_id);
                CREATE INDEX IF NOT EXISTS idx_prompts_created ON user_prompts(created_at_epoch DESC);
            ")?;
            Self::record_migration(&conn, 3)?;
        }

        info!(version = current_version.max(3), "Memory database migrations complete");
        Ok(())
    }

    fn record_migration(conn: &Connection, version: i64) -> SqlResult<()> {
        conn.execute(
            "INSERT INTO schema_versions (version, applied_at) VALUES (?1, datetime('now'))",
            params![version],
        )?;
        Ok(())
    }

    /// Get database file size in bytes.
    pub fn db_size(&self) -> u64 {
        let conn = self.conn.lock();
        conn.query_row("SELECT page_count * page_size FROM pragma_page_count(), pragma_page_size()", [], |row| {
            row.get::<_, i64>(0)
        })
        .map(|v| v as u64)
        .unwrap_or(0)
    }

    /// Get the current schema version.
    pub fn schema_version(&self) -> i64 {
        let conn = self.conn.lock();
        conn.query_row(
            "SELECT COALESCE(MAX(version), 0) FROM schema_versions",
            [],
            |row| row.get(0),
        )
        .unwrap_or(0)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_open_memory_db() {
        let db = MemoryDatabase::open_memory().unwrap();
        assert!(db.schema_version() >= 3);
    }

    #[test]
    fn test_migrations_idempotent() {
        let db = MemoryDatabase::open_memory().unwrap();
        let v1 = db.schema_version();
        // Running migrations again should be a no-op
        db.run_migrations().unwrap();
        assert_eq!(db.schema_version(), v1);
    }
}
