//! Ollama API client for local LLM inference
//!
//! Provides integration with Ollama for running extraction models locally

use super::types::{ExtractionError, ExtractionResult, ModelCapabilities, ModelInfo};
use reqwest::Client;
use serde::{Deserialize, Serialize};
use std::time::Duration;

/// Default Ollama API URL
pub const DEFAULT_OLLAMA_URL: &str = "http://localhost:11434";

/// Default timeout in seconds
pub const DEFAULT_TIMEOUT_SECONDS: u64 = 300;

/// Ollama client configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OllamaConfig {
    /// Base URL for Ollama API
    pub base_url: String,
    /// Request timeout
    pub timeout_seconds: u64,
    /// Default model to use
    pub default_model: String,
    /// Whether to stream responses
    pub stream: bool,
}

impl Default for OllamaConfig {
    fn default() -> Self {
        Self {
            base_url: DEFAULT_OLLAMA_URL.to_string(),
            timeout_seconds: DEFAULT_TIMEOUT_SECONDS,
            default_model: super::DEFAULT_EXTRACTION_MODEL.to_string(),
            stream: false,
        }
    }
}

impl OllamaConfig {
    /// Create config with custom base URL
    pub fn with_url(url: impl Into<String>) -> Self {
        Self {
            base_url: url.into(),
            ..Default::default()
        }
    }

    /// Create config for a specific model
    pub fn with_model(model: impl Into<String>) -> Self {
        Self {
            default_model: model.into(),
            ..Default::default()
        }
    }
}

/// Ollama model information
#[derive(Debug, Clone)]
pub struct OllamaModel {
    /// Model name
    pub name: String,
    /// Model configuration
    config: OllamaConfig,
    /// HTTP client
    client: Client,
}

impl OllamaModel {
    /// Create new model instance
    pub fn new(name: impl Into<String>, config: Option<OllamaConfig>) -> Self {
        let config = config.unwrap_or_default();
        let client = Client::builder()
            .timeout(Duration::from_secs(config.timeout_seconds))
            .build()
            .unwrap_or_default();

        Self {
            name: name.into(),
            config,
            client,
        }
    }

    /// Get model capabilities based on model name
    pub fn capabilities(&self) -> ModelCapabilities {
        let name_lower = self.name.to_lowercase();
        
        ModelCapabilities {
            supports_json_mode: name_lower.contains("qwen") 
                || name_lower.contains("llama3")
                || name_lower.contains("mistral")
                || name_lower.contains("gemma"),
            supports_tools: name_lower.contains("qwen3")
                || name_lower.contains("mistral")
                || name_lower.contains("llama3.2"),
            supports_vision: name_lower.contains("vision") 
                || name_lower.contains("llava")
                || name_lower.contains("gemini"),
            supports_long_context: name_lower.contains("qwen3")
                || name_lower.contains("kimi")
                || name_lower.contains("nemotron")
                || name_lower.contains("128k")
                || name_lower.contains("262k"),
        }
    }
}

/// Ollama API client
pub struct OllamaClient {
    config: OllamaConfig,
    client: Client,
}

impl OllamaClient {
    /// Create new Ollama client
    pub fn new(config: Option<OllamaConfig>) -> Self {
        let config = config.unwrap_or_default();
        let client = Client::builder()
            .timeout(Duration::from_secs(config.timeout_seconds))
            .build()
            .unwrap_or_default();

        Self { config, client }
    }

    /// Create client with default configuration
    pub fn default() -> Self {
        Self::new(None)
    }

    /// Check if Ollama is available
    pub async fn is_available(&self) -> bool {
        self.list_models().await.is_ok()
    }

    /// List available models
    pub async fn list_models(&self) -> ExtractionResult<Vec<ModelInfo>> {
        let url = format!("{}/api/tags", self.config.base_url);
        
        let response = self.client
            .get(&url)
            .send()
            .await
            .map_err(|e| ExtractionError::OllamaError(format!("Failed to connect: {}", e)))?;

        if !response.status().is_success() {
            return Err(ExtractionError::OllamaError(
                format!("API error: {}", response.status())
            ));
        }

        let data: ListModelsResponse = response.json().await
            .map_err(|e| ExtractionError::OllamaError(format!("Parse error: {}", e)))?;

        let models = data.models.into_iter().map(|m| {
            let size = format_size(m.size);
            let parameter_count = extract_parameters(&m.name);
            
            ModelInfo {
                name: m.name,
                size,
                parameter_count,
                context_length: 32768, // Default, would need to inspect details
                capabilities: ModelCapabilities::default(),
            }
        }).collect();

        Ok(models)
    }

    /// Check if a specific model is available
    pub async fn has_model(&self, model_name: &str) -> bool {
        match self.list_models().await {
            Ok(models) => models.iter().any(|m| m.name == model_name),
            Err(_) => false,
        }
    }

    /// Generate completion
    pub async fn generate(
        &self,
        model: &str,
        prompt: &str,
        options: Option<GenerateOptions>,
    ) -> ExtractionResult<GenerateResponse> {
        let url = format!("{}/api/generate", self.config.base_url);

        let request = GenerateRequest {
            model: model.to_string(),
            prompt: prompt.to_string(),
            stream: Some(false),
            options: options.map(|o| o.to_ollama_options()),
            format: Some("json".to_string()),
        };

        let response = self.client
            .post(&url)
            .json(&request)
            .send()
            .await
            .map_err(|e| ExtractionError::OllamaError(format!("Request failed: {}", e)))?;

        if !response.status().is_success() {
            let error_text = response.text().await.unwrap_or_default();
            return Err(ExtractionError::OllamaError(
                format!("Generation failed: {}", error_text)
            ));
        }

        let data: GenerateResponse = response.json().await
            .map_err(|e| ExtractionError::OllamaError(format!("Parse error: {}", e)))?;

        Ok(data)
    }

    /// Generate with chat API (better for instruction following)
    pub async fn chat(
        &self,
        model: &str,
        messages: Vec<ChatMessage>,
        options: Option<GenerateOptions>,
    ) -> ExtractionResult<ChatResponse> {
        let url = format!("{}/api/chat", self.config.base_url);

        let request = ChatRequest {
            model: model.to_string(),
            messages,
            stream: Some(false),
            format: Some("json".to_string()),
            options: options.map(|o| o.to_ollama_options()),
        };

        let response = self.client
            .post(&url)
            .json(&request)
            .send()
            .await
            .map_err(|e| ExtractionError::OllamaError(format!("Request failed: {}", e)))?;

        if !response.status().is_success() {
            let error_text = response.text().await.unwrap_or_default();
            return Err(ExtractionError::OllamaError(
                format!("Chat failed: {}", error_text)
            ));
        }

        let data: ChatResponse = response.json().await
            .map_err(|e| ExtractionError::OllamaError(format!("Parse error: {}", e)))?;

        Ok(data)
    }

    /// Pull a model (download)
    pub async fn pull_model(&self, model_name: &str) -> ExtractionResult<()> {
        let url = format!("{}/api/pull", self.config.base_url);

        let request = PullRequest {
            name: model_name.to_string(),
            stream: Some(false),
        };

        let response = self.client
            .post(&url)
            .json(&request)
            .send()
            .await
            .map_err(|e| ExtractionError::OllamaError(format!("Pull failed: {}", e)))?;

        if !response.status().is_success() {
            return Err(ExtractionError::OllamaError(
                format!("Failed to pull model: {}", response.status())
            ));
        }

        Ok(())
    }

    /// Get model details
    pub async fn model_info(&self, model_name: &str) -> ExtractionResult<ModelDetails> {
        let url = format!("{}/api/show", self.config.base_url);

        let request = ShowRequest {
            name: model_name.to_string(),
        };

        let response = self.client
            .post(&url)
            .json(&request)
            .send()
            .await
            .map_err(|e| ExtractionError::OllamaError(format!("Request failed: {}", e)))?;

        if !response.status().is_success() {
            return Err(ExtractionError::OllamaError(
                format!("Model not found: {}", model_name)
            ));
        }

        let data: ModelDetails = response.json().await
            .map_err(|e| ExtractionError::OllamaError(format!("Parse error: {}", e)))?;

        Ok(data)
    }
}

/// Generate options for Ollama
#[derive(Debug, Clone, Default)]
pub struct GenerateOptions {
    pub temperature: Option<f32>,
    pub num_ctx: Option<usize>,
    pub num_predict: Option<i32>,
    pub top_p: Option<f32>,
    pub top_k: Option<i32>,
    pub repeat_penalty: Option<f32>,
}

impl GenerateOptions {
    pub fn for_extraction() -> Self {
        Self {
            temperature: Some(0.0),
            num_ctx: Some(128000),
            num_predict: Some(8192),
            top_p: Some(0.9),
            top_k: Some(40),
            repeat_penalty: Some(1.0),
        }
    }

    pub fn with_temperature(mut self, temp: f32) -> Self {
        self.temperature = Some(temp);
        self
    }

    pub fn with_context(mut self, ctx: usize) -> Self {
        self.num_ctx = Some(ctx);
        self
    }

    fn to_ollama_options(self) -> serde_json::Map<String, serde_json::Value> {
        let mut map = serde_json::Map::new();
        
        if let Some(v) = self.temperature {
            map.insert("temperature".to_string(), serde_json::json!(v));
        }
        if let Some(v) = self.num_ctx {
            map.insert("num_ctx".to_string(), serde_json::json!(v));
        }
        if let Some(v) = self.num_predict {
            map.insert("num_predict".to_string(), serde_json::json!(v));
        }
        if let Some(v) = self.top_p {
            map.insert("top_p".to_string(), serde_json::json!(v));
        }
        if let Some(v) = self.top_k {
            map.insert("top_k".to_string(), serde_json::json!(v));
        }
        if let Some(v) = self.repeat_penalty {
            map.insert("repeat_penalty".to_string(), serde_json::json!(v));
        }
        
        map
    }
}

/// Chat message
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ChatMessage {
    pub role: String,
    pub content: String,
}

impl ChatMessage {
    pub fn system(content: impl Into<String>) -> Self {
        Self {
            role: "system".to_string(),
            content: content.into(),
        }
    }

    pub fn user(content: impl Into<String>) -> Self {
        Self {
            role: "user".to_string(),
            content: content.into(),
        }
    }

    pub fn assistant(content: impl Into<String>) -> Self {
        Self {
            role: "assistant".to_string(),
            content: content.into(),
        }
    }
}

// Request/Response types

#[derive(Serialize)]
struct GenerateRequest {
    model: String,
    prompt: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    stream: Option<bool>,
    #[serde(skip_serializing_if = "Option::is_none")]
    options: Option<serde_json::Map<String, serde_json::Value>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    format: Option<String>,
}

#[derive(Deserialize)]
pub struct GenerateResponse {
    pub model: String,
    pub created_at: String,
    pub response: String,
    pub done: bool,
    #[serde(default)]
    pub context: Vec<i32>,
    #[serde(default)]
    pub total_duration: u64,
    #[serde(default)]
    pub load_duration: u64,
    #[serde(default)]
    pub prompt_eval_count: i32,
    #[serde(default)]
    pub eval_count: i32,
}

#[derive(Serialize)]
struct ChatRequest {
    model: String,
    messages: Vec<ChatMessage>,
    #[serde(skip_serializing_if = "Option::is_none")]
    stream: Option<bool>,
    #[serde(skip_serializing_if = "Option::is_none")]
    format: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    options: Option<serde_json::Map<String, serde_json::Value>>,
}

#[derive(Deserialize)]
pub struct ChatResponse {
    pub model: String,
    pub created_at: String,
    pub message: ChatMessage,
    pub done: bool,
    #[serde(default)]
    pub total_duration: u64,
    #[serde(default)]
    pub load_duration: u64,
    #[serde(default)]
    pub prompt_eval_count: i32,
    #[serde(default)]
    pub eval_count: i32,
}

#[derive(Deserialize)]
struct ListModelsResponse {
    models: Vec<ModelTag>,
}

#[derive(Deserialize)]
struct ModelTag {
    name: String,
    size: u64,
}

#[derive(Serialize)]
struct PullRequest {
    name: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    stream: Option<bool>,
}

#[derive(Serialize)]
struct ShowRequest {
    name: String,
}

#[derive(Deserialize)]
pub struct ModelDetails {
    #[serde(default)]
    pub license: String,
    #[serde(default)]
    pub modelfile: String,
    #[serde(default)]
    pub parameters: String,
    #[serde(default)]
    pub template: String,
    #[serde(default)]
    pub details: serde_json::Value,
}

// Helper functions

fn format_size(bytes: u64) -> String {
    const UNITS: &[&str] = &["B", "KB", "MB", "GB", "TB"];
    let mut size = bytes as f64;
    let mut unit_index = 0;
    
    while size >= 1024.0 && unit_index < UNITS.len() - 1 {
        size /= 1024.0;
        unit_index += 1;
    }
    
    format!("{:.1} {}", size, UNITS[unit_index])
}

fn extract_parameters(name: &str) -> String {
    // Try to extract parameter count from model name
    // e.g., "llama3:70b" -> "70B"
    if let Some(pos) = name.find(':') {
        let suffix = &name[pos + 1..];
        if suffix.contains('b') || suffix.contains('B') {
            return suffix.to_uppercase();
        }
    }
    "Unknown".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_format_size() {
        assert_eq!(format_size(512), "512.0 B");
        assert_eq!(format_size(1024), "1.0 KB");
        assert_eq!(format_size(1024 * 1024), "1.0 MB");
        assert_eq!(format_size(1024 * 1024 * 1024), "1.0 GB");
    }

    #[test]
    fn test_extract_parameters() {
        assert_eq!(extract_parameters("llama3:70b"), "70B");
        assert_eq!(extract_parameters("qwen3:30b"), "30B");
        assert_eq!(extract_parameters("unknown"), "Unknown");
    }

    #[test]
    fn test_generate_options() {
        let opts = GenerateOptions::for_extraction();
        assert_eq!(opts.temperature, Some(0.0));
        assert_eq!(opts.num_ctx, Some(128000));
    }

    #[test]
    fn test_chat_message() {
        let system = ChatMessage::system("You are a helpful assistant");
        let user = ChatMessage::user("Hello");
        let assistant = ChatMessage::assistant("Hi there");

        assert_eq!(system.role, "system");
        assert_eq!(user.role, "user");
        assert_eq!(assistant.role, "assistant");
    }

    #[test]
    fn test_ollama_model_capabilities() {
        let model = OllamaModel::new("qwen3-coder:latest", None);
        let caps = model.capabilities();
        
        assert!(caps.supports_json_mode);
        assert!(caps.supports_long_context);
    }
}
