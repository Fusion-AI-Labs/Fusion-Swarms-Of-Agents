//! Core types for HTML extraction module

use serde::{Deserialize, Serialize};
use std::fmt;
use thiserror::Error;

/// Errors that can occur during extraction
#[derive(Error, Debug)]
pub enum ExtractionError {
    /// Invalid HTML input
    #[error("Invalid HTML: {0}")]
    InvalidHtml(String),
    
    /// Invalid schema
    #[error("Invalid schema: {0}")]
    InvalidSchema(String),
    
    /// Ollama API error
    #[error("Ollama API error: {0}")]
    OllamaError(String),
    
    /// JSON parsing error
    #[error("JSON parsing error: {0}")]
    JsonParseError(#[from] serde_json::Error),
    
    /// Network error
    #[error("Network error: {0}")]
    NetworkError(#[from] reqwest::Error),
    
    /// Validation error
    #[error("Validation error: {0}")]
    ValidationError(String),
    
    /// Model not available
    #[error("Model not available: {0}")]
    ModelNotAvailable(String),
    
    /// Context too long
    #[error("Content exceeds context window: {len} > {max}")]
    ContextTooLong { len: usize, max: usize },
    
    /// Timeout
    #[error("Request timeout")]
    Timeout,
    
    /// Generic error
    #[error("{0}")]
    Generic(String),
}

/// Result type for extraction operations
pub type ExtractionResult<T> = Result<T, ExtractionError>;

/// JSON Schema field types
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum FieldType {
    String,
    Integer,
    Number,
    Boolean,
    Array,
    Object,
    Null,
}

impl fmt::Display for FieldType {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FieldType::String => write!(f, "string"),
            FieldType::Integer => write!(f, "integer"),
            FieldType::Number => write!(f, "number"),
            FieldType::Boolean => write!(f, "boolean"),
            FieldType::Array => write!(f, "array"),
            FieldType::Object => write!(f, "object"),
            FieldType::Null => write!(f, "null"),
        }
    }
}

/// Schema property definition
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SchemaProperty {
    pub field_type: FieldType,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub format: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub items: Option<Box<SchemaProperty>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub properties: Option<serde_json::Map<String, serde_json::Value>>,
    #[serde(rename = "enum", skip_serializing_if = "Option::is_none")]
    pub enum_values: Option<Vec<serde_json::Value>>,
}

/// Extraction statistics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct ExtractionStats {
    /// Input HTML size in bytes
    pub input_size_bytes: usize,
    /// Cleaned HTML size in bytes
    pub cleaned_size_bytes: usize,
    /// Tokens used for input
    pub input_tokens: usize,
    /// Tokens generated
    pub output_tokens: usize,
    /// Processing time in milliseconds
    pub processing_time_ms: u64,
    /// Model used
    pub model: String,
}

/// Extraction output with metadata
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExtractionOutput {
    /// Extracted data
    pub data: serde_json::Value,
    /// Raw model output (if requested)
    #[serde(skip_serializing_if = "Option::is_none")]
    pub raw_output: Option<String>,
    /// Extraction statistics
    pub stats: ExtractionStats,
    /// Whether validation passed
    pub validation_passed: bool,
    /// Validation errors (if any)
    #[serde(skip_serializing_if = "Option::is_none")]
    pub validation_errors: Option<Vec<String>>,
}

/// Model capability flags
#[derive(Debug, Clone, Copy, Default, Serialize, Deserialize)]
pub struct ModelCapabilities {
    pub supports_json_mode: bool,
    pub supports_tools: bool,
    pub supports_vision: bool,
    pub supports_long_context: bool,
}

/// Ollama model information
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelInfo {
    pub name: String,
    pub size: String,
    pub parameter_count: String,
    pub context_length: usize,
    pub capabilities: ModelCapabilities,
}

/// HTML cleaning statistics
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct CleaningStats {
    /// Original size
    pub original_size: usize,
    /// Cleaned size
    pub cleaned_size: usize,
    /// Scripts removed
    pub scripts_removed: usize,
    /// Styles removed
    pub styles_removed: usize,
    /// Comments removed
    pub comments_removed: usize,
    /// Compression ratio
    pub compression_ratio: f64,
}
