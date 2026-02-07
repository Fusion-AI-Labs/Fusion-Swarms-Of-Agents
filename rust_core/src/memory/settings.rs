//! Settings persistence — JSON file + API endpoints.
//!
//! Mirrors claude-mem's settings.json approach.
//! Stores configuration in the same data directory as the database.

use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use std::sync::RwLock;
use tracing::{info, warn};

/// All user-configurable settings for the memory system.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MemorySettings {
    // ── Context injection settings ─────────────────
    /// How many observations to include in context injection (default: 50)
    pub context_observations: u32,
    /// How many recent sessions to pull observations from (default: 10)
    pub context_session_count: u32,
    /// Which observation types to include (empty = all)
    pub context_observation_types: Vec<String>,
    /// Which concept types to include (empty = all)
    pub context_observation_concepts: Vec<String>,
    /// How many observations show full expanded details (default: 5)
    pub context_full_count: u32,
    /// Which field to expand for full observations: "narrative" or "facts"
    pub context_full_field: String,

    // ── Token economics ────────────────────────────
    /// Show tokens to read each observation
    pub show_read_tokens: bool,
    /// Show tokens spent creating the observation
    pub show_work_tokens: bool,
    /// Show total tokens saved by reusing context
    pub show_savings_amount: bool,

    // ── Display settings ───────────────────────────
    /// Include previous session's summary in context
    pub show_last_summary: bool,
    /// Include previous session's final message in context
    pub show_last_message: bool,

    // ── Tool filtering ─────────────────────────────
    /// Tools to exclude from observation capture
    pub skip_tools: Vec<String>,

    // ── Search settings ────────────────────────────
    /// Default project name
    pub default_project: String,
    /// Maximum token budget for context injection
    pub max_context_tokens: u32,
    /// Search result limit
    pub search_limit: u32,
    /// Enable MCP search server
    pub mcp_search_enabled: bool,

    // ── Worker settings ────────────────────────────
    /// Worker port (for reference — actual port set via env var)
    pub worker_port: u16,
    /// Model for generating observations
    pub model: String,

    // ── Folder context files ───────────────────────
    /// Enable auto-generation of folder CLAUDE.md files
    pub folder_claudemd_enabled: bool,
}

impl Default for MemorySettings {
    fn default() -> Self {
        Self {
            context_observations: 50,
            context_session_count: 10,
            context_observation_types: vec![
                "bugfix".into(), "feature".into(), "refactor".into(),
                "discovery".into(), "decision".into(), "change".into(),
            ],
            context_observation_concepts: vec![
                "how-it-works".into(), "why-it-exists".into(),
                "what-changed".into(), "problem-solution".into(),
                "gotcha".into(), "pattern".into(), "trade-off".into(),
            ],
            context_full_count: 5,
            context_full_field: "narrative".into(),
            show_read_tokens: true,
            show_work_tokens: true,
            show_savings_amount: true,
            show_last_summary: false,
            show_last_message: false,
            skip_tools: vec![
                "SlashCommand".into(),
                "AskUserQuestion".into(),
            ],
            default_project: "fusion-swarms".into(),
            max_context_tokens: 4000,
            search_limit: 20,
            mcp_search_enabled: true,
            worker_port: 37778,
            model: "sonnet".into(),
            folder_claudemd_enabled: false,
        }
    }
}

/// Settings manager — loads and saves settings.json alongside the database.
pub struct SettingsManager {
    path: PathBuf,
    settings: RwLock<MemorySettings>,
}

impl SettingsManager {
    /// Create a new settings manager. Loads from file if it exists, otherwise uses defaults.
    pub fn new(data_dir: &Path) -> Self {
        let path = data_dir.join("settings.json");
        let settings = Self::load_from_file(&path);
        info!(path = %path.display(), "Memory settings loaded");
        Self {
            path,
            settings: RwLock::new(settings),
        }
    }

    /// Get the current settings (read-only clone).
    pub fn get(&self) -> MemorySettings {
        self.settings.read().unwrap().clone()
    }

    /// Update settings and persist to disk.
    pub fn update(&self, new_settings: MemorySettings) -> Result<(), String> {
        // Write to file first
        Self::save_to_file(&self.path, &new_settings)?;
        // Then update in-memory
        *self.settings.write().unwrap() = new_settings;
        info!(path = %self.path.display(), "Memory settings saved");
        Ok(())
    }

    /// Merge partial settings (only update provided fields).
    pub fn merge(&self, partial: serde_json::Value) -> Result<MemorySettings, String> {
        let mut current = self.get();
        let current_json = serde_json::to_value(&current)
            .map_err(|e| format!("Failed to serialize current settings: {}", e))?;

        // Merge the partial update into current
        let merged = Self::merge_json(current_json, partial);
        current = serde_json::from_value(merged)
            .map_err(|e| format!("Failed to deserialize merged settings: {}", e))?;

        self.update(current.clone())?;
        Ok(current)
    }

    fn merge_json(base: serde_json::Value, overlay: serde_json::Value) -> serde_json::Value {
        match (base, overlay) {
            (serde_json::Value::Object(mut base_map), serde_json::Value::Object(overlay_map)) => {
                for (key, value) in overlay_map {
                    base_map.insert(key, value);
                }
                serde_json::Value::Object(base_map)
            }
            (_, overlay) => overlay,
        }
    }

    fn load_from_file(path: &Path) -> MemorySettings {
        match std::fs::read_to_string(path) {
            Ok(content) => {
                match serde_json::from_str::<MemorySettings>(&content) {
                    Ok(settings) => settings,
                    Err(e) => {
                        warn!("Failed to parse settings.json (using defaults): {}", e);
                        MemorySettings::default()
                    }
                }
            }
            Err(_) => {
                // File doesn't exist yet — use defaults and create the file
                let defaults = MemorySettings::default();
                let _ = Self::save_to_file(path, &defaults);
                defaults
            }
        }
    }

    fn save_to_file(path: &Path, settings: &MemorySettings) -> Result<(), String> {
        // Ensure parent directory exists
        if let Some(parent) = path.parent() {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("Failed to create settings directory: {}", e))?;
        }

        let json = serde_json::to_string_pretty(settings)
            .map_err(|e| format!("Failed to serialize settings: {}", e))?;
        std::fs::write(path, json)
            .map_err(|e| format!("Failed to write settings.json: {}", e))?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::env::temp_dir;

    #[test]
    fn test_default_settings() {
        let settings = MemorySettings::default();
        assert_eq!(settings.context_observations, 50);
        assert_eq!(settings.context_session_count, 10);
        assert_eq!(settings.context_full_count, 5);
        assert_eq!(settings.context_full_field, "narrative");
        assert!(settings.show_read_tokens);
        assert!(!settings.folder_claudemd_enabled);
    }

    #[test]
    fn test_settings_persistence() {
        let dir = temp_dir().join("fusion_test_settings");
        std::fs::create_dir_all(&dir).unwrap();

        let manager = SettingsManager::new(&dir);
        let mut settings = manager.get();
        settings.context_observations = 100;
        settings.default_project = "test-project".into();
        manager.update(settings).unwrap();

        // Reload from disk
        let manager2 = SettingsManager::new(&dir);
        let loaded = manager2.get();
        assert_eq!(loaded.context_observations, 100);
        assert_eq!(loaded.default_project, "test-project");

        // Cleanup
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn test_settings_merge() {
        let dir = temp_dir().join("fusion_test_settings_merge");
        std::fs::create_dir_all(&dir).unwrap();

        let manager = SettingsManager::new(&dir);
        let merged = manager.merge(serde_json::json!({
            "context_observations": 75,
            "model": "opus"
        })).unwrap();

        assert_eq!(merged.context_observations, 75);
        assert_eq!(merged.model, "opus");
        // Unchanged fields should keep defaults
        assert_eq!(merged.context_session_count, 10);

        let _ = std::fs::remove_dir_all(&dir);
    }
}
