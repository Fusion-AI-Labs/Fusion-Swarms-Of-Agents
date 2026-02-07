//! Unlimited Memory — Rust port of claude-mem for Fusion Swarms.
//!
//! Provides persistent, searchable memory across all agent sessions:
//! - SQLite storage with WAL mode + FTS5 full-text search
//! - Sessions, observations, summaries with hierarchical structure
//! - Progressive disclosure (3-layer search: index → timeline → details)
//! - Context builder with token budgeting for agent prompt injection
//! - HTTP API for search, save, timeline, and export
//! - Python bridge via WebSocket protocol
//!
//! Inspired by claude-mem (thedotmack/claude-mem), rewritten in Rust for
//! zero-copy performance and native integration with Fusion Core.

pub mod models;
pub mod db;
pub mod store;
pub mod search;
pub mod context;
pub mod timeline;
pub mod api;
pub mod settings;

use std::path::PathBuf;
use std::sync::Arc;
use tracing::info;

pub use db::MemoryDatabase;
pub use models::*;
pub use store::MemoryStore;
pub use search::SearchEngine;
pub use context::ContextBuilder;
pub use timeline::TimelineBuilder;
pub use settings::SettingsManager;

/// Global memory system instance.
static INSTANCE: once_cell::sync::Lazy<Arc<MemorySystem>> =
    once_cell::sync::Lazy::new(|| Arc::new(MemorySystem::new_default()));

/// Configuration for the memory system.
#[derive(Debug, Clone)]
pub struct MemoryConfig {
    /// Path to the SQLite database file.
    pub db_path: PathBuf,
    /// Maximum token budget for context injection.
    pub max_context_tokens: usize,
    /// Default project name when none specified.
    pub default_project: String,
    /// HTTP API port for the memory service.
    pub api_port: u16,
    /// Whether to enable FTS5 full-text search.
    pub enable_fts: bool,
    /// Cache TTL for search results (seconds).
    pub cache_ttl_secs: u64,
}

impl Default for MemoryConfig {
    fn default() -> Self {
        // Use MEMORY_DB_PATH env var if set, otherwise store inside project directory
        let data_dir = std::env::var("MEMORY_DB_PATH")
            .ok()
            .map(|p| PathBuf::from(p))
            .unwrap_or_else(|| {
                // Default: ./data/memory/ (self-contained inside project)
                std::env::current_dir()
                    .unwrap_or_else(|_| PathBuf::from("."))
                    .join("data")
                    .join("memory")
            });

        Self {
            db_path: data_dir.join("fusion_memory.db"),
            max_context_tokens: 4000,
            default_project: "fusion-swarms".to_string(),
            api_port: 37778,
            enable_fts: true,
            cache_ttl_secs: 120,
        }
    }
}

/// The main memory system — owns the database, store, search engine,
/// context builder, and settings manager.
pub struct MemorySystem {
    pub config: MemoryConfig,
    pub store: MemoryStore,
    pub search: SearchEngine,
    pub context: ContextBuilder,
    pub timeline: TimelineBuilder,
    pub settings: SettingsManager,
}

impl MemorySystem {
    /// Create a new memory system with default configuration.
    pub fn new_default() -> Self {
        Self::new(MemoryConfig::default())
    }

    /// Create a new memory system with the given configuration.
    pub fn new(config: MemoryConfig) -> Self {
        // Ensure data directory exists
        let data_dir = config.db_path.parent()
            .map(|p| p.to_path_buf())
            .unwrap_or_else(|| PathBuf::from("."));
        std::fs::create_dir_all(&data_dir).ok();

        let db = MemoryDatabase::open(&config.db_path)
            .expect("Failed to open memory database");
        let db = Arc::new(db);

        let store = MemoryStore::new(Arc::clone(&db));
        let search = SearchEngine::new(Arc::clone(&db), config.enable_fts);
        let context = ContextBuilder::new(Arc::clone(&db), config.max_context_tokens);
        let timeline = TimelineBuilder::new(Arc::clone(&db));
        let settings = SettingsManager::new(&data_dir);

        info!(
            db_path = %config.db_path.display(),
            api_port = config.api_port,
            fts = config.enable_fts,
            "Fusion Memory system initialized"
        );

        Self { config, store, search, context, timeline, settings }
    }

    /// Get the global memory system instance.
    pub fn global() -> Arc<MemorySystem> {
        Arc::clone(&INSTANCE)
    }
}
