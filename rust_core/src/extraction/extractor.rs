//! Main HTML extraction engine

use super::{
    cleaner::{clean_html, HtmlCleaner},
    ollama::{ChatMessage, GenerateOptions, OllamaClient, OllamaConfig},
    schema::Schema,
    types::{CleaningStats, ExtractionError, ExtractionOutput, ExtractionResult, ExtractionStats},
};
use regex::Regex;
use serde_json::Value;
use std::time::Instant;
use tracing::{debug, info, warn};

/// Extraction configuration
#[derive(Debug, Clone)]
pub struct ExtractorConfig {
    /// Ollama configuration
    pub ollama: OllamaConfig,
    /// Model to use
    pub model: String,
    /// Whether to clean HTML
    pub clean_html: bool,
    /// Temperature for generation
    pub temperature: f32,
    /// Max tokens to generate
    pub max_tokens: i32,
    /// Context window size
    pub context_window: usize,
    /// Whether to return raw output
    pub return_raw: bool,
    /// Whether to validate output
    pub validate_output: bool,
}

impl Default for ExtractorConfig {
    fn default() -> Self {
        Self {
            ollama: OllamaConfig::default(),
            model: super::DEFAULT_EXTRACTION_MODEL.to_string(),
            clean_html: true,
            temperature: 0.0,
            max_tokens: 8192,
            context_window: super::DEFAULT_CONTEXT_WINDOW,
            return_raw: false,
            validate_output: true,
        }
    }
}

impl ExtractorConfig {
    /// Create config for a specific model
    pub fn with_model(model: impl Into<String>) -> Self {
        Self {
            model: model.into(),
            ..Default::default()
        }
    }

    /// Set temperature
    pub fn temperature(mut self, temp: f32) -> Self {
        self.temperature = temp;
        self
    }

    /// Set max tokens
    pub fn max_tokens(mut self, tokens: i32) -> Self {
        self.max_tokens = tokens;
        self
    }

    /// Disable HTML cleaning
    pub fn no_clean(mut self) -> Self {
        self.clean_html = false;
        self
    }
}

/// HTML Extractor - main interface for extraction
pub struct HtmlExtractor {
    config: ExtractorConfig,
    client: OllamaClient,
    cleaner: HtmlCleaner,
}

impl HtmlExtractor {
    /// Create new extractor with configuration
    pub fn new(config: ExtractorConfig) -> Self {
        let client = OllamaClient::new(Some(config.ollama.clone()));
        let cleaner = HtmlCleaner::new();

        Self {
            config,
            client,
            cleaner,
        }
    }

    /// Create with default configuration
    pub fn default() -> Self {
        Self::new(ExtractorConfig::default())
    }

    /// Check if the extractor is ready (Ollama available)
    pub async fn is_ready(&self) -> bool {
        self.client.is_available().await
    }

    /// Extract structured data from HTML
    pub async fn extract(&self, html: &str, schema: &Schema) -> ExtractionResult<ExtractionOutput> {
        let start = Instant::now();

        // Step 1: Clean HTML
        let cleaned_html = if self.config.clean_html {
            debug!("Cleaning HTML...");
            clean_html(html)
        } else {
            html.to_string()
        };
        let cleaning_stats = CleaningStats::default();

        // Step 2: Check context length
        let estimated_tokens = self.estimate_tokens(&cleaned_html);
        if estimated_tokens > self.config.context_window {
            return Err(ExtractionError::ContextTooLong {
                len: estimated_tokens,
                max: self.config.context_window,
            });
        }

        // Step 3: Build prompt
        let messages = self.build_messages(&cleaned_html, schema);

        // Step 4: Generate
        debug!("Generating extraction...");
        let options = GenerateOptions::for_extraction()
            .with_temperature(self.config.temperature)
            .with_context(self.config.context_window);

        let response = self
            .client
            .chat(&self.config.model, messages, Some(options))
            .await?;

        let raw_output = response.message.content;
        let processing_time = start.elapsed().as_millis() as u64;

        // Step 5: Parse JSON
        let parsed = if self.config.return_raw {
            Value::String(raw_output.clone())
        } else {
            self.parse_json_output(&raw_output)?
        };

        // Step 6: Validate if requested
        let (validation_passed, validation_errors) = if self.config.validate_output && !self.config.return_raw {
            match schema.validate(&parsed) {
                Ok(_) => (true, None),
                Err(e) => {
                    warn!("Validation failed: {}", e);
                    (false, Some(vec![e.to_string()]))
                }
            }
        } else {
            (true, None)
        };

        // Build output
        let output = ExtractionOutput {
            data: parsed,
            raw_output: if self.config.return_raw {
                None
            } else {
                Some(raw_output)
            },
            stats: ExtractionStats {
                input_size_bytes: html.len(),
                cleaned_size_bytes: cleaned_html.len(),
                input_tokens: response.prompt_eval_count as usize,
                output_tokens: response.eval_count as usize,
                processing_time_ms: processing_time,
                model: self.config.model.clone(),
            },
            validation_passed,
            validation_errors,
        };

        info!(
            "Extraction complete: {} -> {} tokens in {}ms",
            output.stats.input_size_bytes,
            output.stats.output_tokens,
            processing_time
        );

        Ok(output)
    }

    /// Extract batch of HTML documents
    pub async fn extract_batch(
        &self,
        items: Vec<(&str, &Schema)>,
    ) -> Vec<ExtractionResult<ExtractionOutput>> {
        let mut results = Vec::with_capacity(items.len());

        for (i, (html, schema)) in items.iter().enumerate() {
            debug!("Processing batch item {}/{}", i + 1, items.len());
            
            match self.extract(html, schema).await {
                Ok(result) => results.push(Ok(result)),
                Err(e) => {
                    warn!("Batch item {} failed: {}", i, e);
                    results.push(Err(e));
                }
            }
        }

        results
    }

    /// Extract with raw string output
    pub async fn extract_raw(&self, html: &str, schema: &Schema) -> ExtractionResult<String> {
        let mut config = self.config.clone();
        config.return_raw = true;
        
        let extractor = HtmlExtractor::new(config);
        let output = extractor.extract(html, schema).await?;
        
        Ok(output.data.as_str().unwrap_or_default().to_string())
    }

    /// Build prompt messages for extraction
    fn build_messages(&self, html: &str, schema: &Schema) -> Vec<ChatMessage> {
        let schema_json = schema.to_json();

        let system_prompt = "You are a helpful assistant specialized in extracting structured data from HTML. Always respond with valid JSON that matches the provided schema exactly.";

        let user_prompt = format!(
            r#"You are going to be given a JSON schema following the standardized JSON Schema format. You are going to be given an HTML page and you are going to apply the schema to the HTML page however you see it as applicable and return the results in a JSON object.

The schema is as follows:

{}

Here is the HTML page:

{}

IMPORTANT: Return ONLY valid JSON that conforms to the schema. Do not include any explanation, markdown formatting, or additional text."#,
            schema_json, html
        );

        vec![
            ChatMessage::system(system_prompt),
            ChatMessage::user(user_prompt),
        ]
    }

    /// Parse JSON output from model
    fn parse_json_output(&self, raw: &str) -> ExtractionResult<Value> {
        // Try direct parsing first
        match serde_json::from_str::<Value>(raw.trim()) {
            Ok(value) => return Ok(value),
            Err(_) => {}
        }

        // Try to extract JSON from markdown code blocks
        let code_block_re = Regex::new(r"```(?:json)?\s*([\s\S]*?)\s*```").unwrap();
        if let Some(captures) = code_block_re.captures(raw) {
            if let Some(json_str) = captures.get(1) {
                match serde_json::from_str::<Value>(json_str.as_str().trim()) {
                    Ok(value) => return Ok(value),
                    Err(_) => {}
                }
            }
        }

        // Try to find JSON object boundaries
        if let Some(start) = raw.find('{') {
            if let Some(end) = raw.rfind('}') {
                let json_candidate = &raw[start..=end];
                match serde_json::from_str::<Value>(json_candidate) {
                    Ok(value) => return Ok(value),
                    Err(_) => {}
                }
            }
        }

        // Try to find JSON array boundaries
        if let Some(start) = raw.find('[') {
            if let Some(end) = raw.rfind(']') {
                let json_candidate = &raw[start..=end];
                match serde_json::from_str::<Value>(json_candidate) {
                    Ok(value) => return Ok(value),
                    Err(_) => {}
                }
            }
        }

        // Create a JSON parse error - the serde_json::Error doesn't have a custom constructor
        // so we parse invalid JSON to create an error
        Err(ExtractionError::InvalidHtml(format!(
            "Could not parse JSON from model output. Raw output: {}",
            &raw[..raw.len().min(500)]
        )))
    }

    /// Estimate token count (rough approximation)
    fn estimate_tokens(&self, text: &str) -> usize {
        // Rough estimate: ~4 characters per token for English text
        text.len() / 4
    }

    /// Get available models from Ollama
    pub async fn available_models(&self) -> ExtractionResult<Vec<String>> {
        let models = self.client.list_models().await?;
        Ok(models.into_iter().map(|m| m.name).collect())
    }

    /// Check if the configured model is available
    pub async fn has_model(&self) -> bool {
        self.client.has_model(&self.config.model).await
    }
}

/// Convenience function for one-shot extraction
pub async fn extract_from_html(html: &str, schema: &Schema) -> ExtractionResult<Value> {
    let extractor = HtmlExtractor::default();
    let output = extractor.extract(html, schema).await?;
    Ok(output.data)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::extraction::schema::Schema;

    #[test]
    fn test_extractor_config() {
        let config = ExtractorConfig::default();
        assert_eq!(config.model, "qwen3-coder:latest");
        assert_eq!(config.temperature, 0.0);
        assert!(config.clean_html);
    }

    #[test]
    fn test_extractor_config_builder() {
        let config = ExtractorConfig::with_model("llama3.2:latest")
            .temperature(0.5)
            .max_tokens(2048)
            .no_clean();

        assert_eq!(config.model, "llama3.2:latest");
        assert_eq!(config.temperature, 0.5);
        assert_eq!(config.max_tokens, 2048);
        assert!(!config.clean_html);
    }

    #[test]
    fn test_estimate_tokens() {
        let extractor = HtmlExtractor::default();
        let text = "Hello world this is a test";
        let tokens = extractor.estimate_tokens(text);
        assert!(tokens > 0);
        assert!(tokens < text.len());
    }

    #[test]
    fn test_build_messages() {
        let extractor = HtmlExtractor::default();
        let schema = Schema::from_json(r#"{"type": "object", "properties": {"name": {"type": "string"}}}"#).unwrap();
        let html = "<html><body><h1>Test</h1></body></html>";

        let messages = extractor.build_messages(html, &schema);

        assert_eq!(messages.len(), 2);
        assert_eq!(messages[0].role, "system");
        assert_eq!(messages[1].role, "user");
        assert!(messages[1].content.contains("<html>"));
        assert!(messages[1].content.contains("schema"));
    }

    #[test]
    fn test_parse_json_output() {
        let extractor = HtmlExtractor::default();

        // Direct JSON
        let direct = r#"{"name": "test"}"#;
        let result = extractor.parse_json_output(direct).unwrap();
        assert_eq!(result["name"], "test");

        // Markdown code block
        let markdown = "```json\n{\"name\": \"test\"}\n```";
        let result = extractor.parse_json_output(markdown).unwrap();
        assert_eq!(result["name"], "test");

        // Text with JSON
        let with_text = "Here is the result: {\"name\": \"test\"} Hope that helps!";
        let result = extractor.parse_json_output(with_text).unwrap();
        assert_eq!(result["name"], "test");
    }
}
