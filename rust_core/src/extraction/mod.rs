//! Fusion Swarms Of Agents - HTML to JSON Extraction Module
//! 
//! This module provides structured data extraction from HTML content
//! using locally-hosted LLM models via Ollama integration.
//!
//! # Features
//! - HTML cleaning and preprocessing
//! - Schema-guided JSON extraction
//! - Ollama API integration
//! - Batch processing support
//! - Pydantic-style validation
//!
//! # Example
//! ```rust,no_run
//! use fusion_core::extraction::{HtmlExtractor, ExtractorConfig, Schema};
//!
//! let config = ExtractorConfig::default();
//! let extractor = HtmlExtractor::new(config);
//!
//! let schema = Schema::from_json(r#"{"type": "object", "properties": {"title": {"type": "string"}}}"#).unwrap();
//! let html = "<html><body><h1>Hello World</h1></body></html>";
//!
//! let result = extractor.extract(html, &schema).await.unwrap();
//! ```

pub mod cleaner;
pub mod extractor;
pub mod ollama;
pub mod schema;
pub mod types;

pub use cleaner::{HtmlCleaner, clean_html};
pub use extractor::{ExtractorConfig, HtmlExtractor};
pub use ollama::{OllamaClient, OllamaConfig, OllamaModel};
pub use schema::Schema;
pub use types::{ExtractionError, ExtractionResult, FieldType};

use serde::{Deserialize, Serialize};

/// Default model for extraction tasks
pub const DEFAULT_EXTRACTION_MODEL: &str = "qwen3-coder:latest";

/// Default context window for extraction
pub const DEFAULT_CONTEXT_WINDOW: usize = 128_000;

/// Default temperature for deterministic output
pub const DEFAULT_TEMPERATURE: f32 = 0.0;

/// Provider configuration for HTML extraction
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExtractionProviderConfig {
    /// Provider name
    pub name: String,
    /// Display name
    pub display_name: String,
    /// Default model
    pub default_model: String,
    /// Fallback model
    pub fallback_model: String,
    /// Task type
    pub task: String,
    /// Context window size
    pub context_window: usize,
    /// Whether schema is supported
    pub supports_schema: bool,
    /// Whether HTML cleaning is recommended
    pub requires_cleaning: bool,
    /// Recommended temperature
    pub recommended_temp: f32,
    /// Recommended max tokens
    pub recommended_max_tokens: usize,
}

impl Default for ExtractionProviderConfig {
    fn default() -> Self {
        Self {
            name: "fusion_html_extractor".to_string(),
            display_name: "Fusion Swarms HTML Extractor".to_string(),
            default_model: DEFAULT_EXTRACTION_MODEL.to_string(),
            fallback_model: "glm-4.7-flash:latest".to_string(),
            task: "html_to_json_extraction".to_string(),
            context_window: DEFAULT_CONTEXT_WINDOW,
            supports_schema: true,
            requires_cleaning: true,
            recommended_temp: DEFAULT_TEMPERATURE,
            recommended_max_tokens: 8192,
        }
    }
}

/// Get the default provider configuration
pub fn get_provider_config() -> ExtractionProviderConfig {
    ExtractionProviderConfig::default()
}

/// Convenience function for one-shot extraction
pub async fn extract_from_html(
    html: &str,
    schema: &Schema,
) -> Result<serde_json::Value, ExtractionError> {
    let extractor = HtmlExtractor::default();
    let output = extractor.extract(html, schema).await?;
    Ok(output.data)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_config() {
        let config = ExtractionProviderConfig::default();
        assert_eq!(config.name, "fusion_html_extractor");
        assert_eq!(config.default_model, "qwen3-coder:latest");
        assert_eq!(config.context_window, 128_000);
    }

    #[test]
    fn test_get_provider_config() {
        let config = get_provider_config();
        assert!(config.supports_schema);
        assert!(config.requires_cleaning);
    }
}
