//! Scraping Module
//!
//! Web scraping configuration, request building, response parsing,
//! rate limiting, proxy rotation, and content extraction.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;
use std::collections::HashMap;

// ─── Configuration ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScrapeConfig {
    pub id: String,
    pub name: String,
    pub targets: Vec<ScrapeTarget>,
    pub rate_limit: RateLimit,
    pub proxy: Option<ProxyConfig>,
    pub headers: HashMap<String, String>,
    pub retry_policy: RetryPolicy,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScrapeTarget {
    pub url: String,
    pub method: HttpMethod,
    pub selectors: Vec<Selector>,
    pub pagination: Option<PaginationRule>,
    pub follow_links: bool,
    pub max_depth: u8,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "UPPERCASE")]
pub enum HttpMethod {
    Get,
    Post,
    Put,
    Delete,
    Head,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Selector {
    pub name: String,
    pub selector_type: SelectorType,
    pub expression: String,
    pub attribute: Option<String>,   // e.g. "href", "src" — None means text content
    pub transform: Option<Transform>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum SelectorType {
    Css,
    Xpath,
    Regex,
    JsonPath,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Transform {
    pub operation: TransformOp,
    pub pattern: Option<String>,
    pub replacement: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum TransformOp {
    Trim,
    Lowercase,
    Uppercase,
    RegexReplace,
    StripHtml,
    ParseNumber,
    ParseDate,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PaginationRule {
    pub next_selector: String,
    pub max_pages: usize,
    pub delay_ms: u64,
}

// ─── Rate Limiting ────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RateLimit {
    pub requests_per_second: f64,
    pub burst_size: u32,
    pub delay_between_pages_ms: u64,
}

impl Default for RateLimit {
    fn default() -> Self {
        Self {
            requests_per_second: 2.0,
            burst_size: 5,
            delay_between_pages_ms: 1000,
        }
    }
}

// ─── Proxy ────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProxyConfig {
    pub proxies: Vec<ProxyEntry>,
    pub rotation: RotationStrategy,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProxyEntry {
    pub url: String,
    pub username: Option<String>,
    pub password: Option<String>,
    pub protocol: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum RotationStrategy {
    RoundRobin,
    Random,
    LeastUsed,
    Sticky,
}

// ─── Retry ────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RetryPolicy {
    pub max_retries: u32,
    pub backoff_ms: u64,
    pub backoff_multiplier: f64,
    pub retry_on_status: Vec<u16>,   // e.g. [429, 500, 502, 503]
}

impl Default for RetryPolicy {
    fn default() -> Self {
        Self {
            max_retries: 3,
            backoff_ms: 1000,
            backoff_multiplier: 2.0,
            retry_on_status: vec![429, 500, 502, 503, 504],
        }
    }
}

// ─── Results ──────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScrapeResult {
    pub config_id: String,
    pub target_url: String,
    pub status_code: u16,
    pub extracted: HashMap<String, Vec<String>>,
    pub links_found: Vec<String>,
    pub page_count: usize,
    pub duration_ms: u64,
    pub errors: Vec<ScrapeError>,
    pub completed_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScrapeError {
    pub url: String,
    pub status: Option<u16>,
    pub message: String,
    pub retryable: bool,
}

/// Batch job tracking
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScrapeJob {
    pub id: String,
    pub config_id: String,
    pub status: JobStatus,
    pub results: Vec<ScrapeResult>,
    pub total_requests: u64,
    pub failed_requests: u64,
    pub started_at: DateTime<Utc>,
    pub finished_at: Option<DateTime<Utc>>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum JobStatus {
    Queued,
    Running,
    Paused,
    Completed,
    Failed,
    Cancelled,
}

// ─── Functions ────────────────────────────────────────────

/// Create a new scrape configuration
pub fn create_config(name: &str) -> ScrapeConfig {
    ScrapeConfig {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        targets: Vec::new(),
        rate_limit: RateLimit::default(),
        proxy: None,
        headers: default_headers(),
        retry_policy: RetryPolicy::default(),
        created_at: Utc::now(),
    }
}

/// Default browser-like request headers
pub fn default_headers() -> HashMap<String, String> {
    let mut h = HashMap::new();
    h.insert("User-Agent".into(), "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36".into());
    h.insert("Accept".into(), "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8".into());
    h.insert("Accept-Language".into(), "en-US,en;q=0.9".into());
    h.insert("Accept-Encoding".into(), "gzip, deflate, br".into());
    h.insert("Connection".into(), "keep-alive".into());
    h
}

/// Add a target to a scrape config
pub fn add_target(config: &mut ScrapeConfig, url: &str, selectors: Vec<Selector>) {
    config.targets.push(ScrapeTarget {
        url: url.to_string(),
        method: HttpMethod::Get,
        selectors,
        pagination: None,
        follow_links: false,
        max_depth: 1,
    });
}

/// Build a CSS selector
pub fn css_selector(name: &str, expression: &str) -> Selector {
    Selector {
        name: name.to_string(),
        selector_type: SelectorType::Css,
        expression: expression.to_string(),
        attribute: None,
        transform: None,
    }
}

/// Build a regex selector
pub fn regex_selector(name: &str, pattern: &str) -> Selector {
    Selector {
        name: name.to_string(),
        selector_type: SelectorType::Regex,
        expression: pattern.to_string(),
        attribute: None,
        transform: None,
    }
}

/// Create a new scrape job from a config
pub fn create_job(config: &ScrapeConfig) -> ScrapeJob {
    ScrapeJob {
        id: Uuid::new_v4().to_string(),
        config_id: config.id.clone(),
        status: JobStatus::Queued,
        results: Vec::new(),
        total_requests: 0,
        failed_requests: 0,
        started_at: Utc::now(),
        finished_at: None,
    }
}

/// Calculate retry delay for a given attempt number
pub fn retry_delay_ms(policy: &RetryPolicy, attempt: u32) -> u64 {
    let multiplier = policy.backoff_multiplier.powi(attempt as i32);
    (policy.backoff_ms as f64 * multiplier) as u64
}

/// Extract text content matching a regex pattern from raw HTML
pub fn extract_by_regex(html: &str, pattern: &str) -> Vec<String> {
    match regex::Regex::new(pattern) {
        Ok(re) => re.captures_iter(html)
            .filter_map(|cap| cap.get(1).or(cap.get(0)))
            .map(|m| m.as_str().to_string())
            .collect(),
        Err(_) => Vec::new(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_create_config() {
        let cfg = create_config("Test Scraper");
        assert_eq!(cfg.name, "Test Scraper");
        assert!(!cfg.headers.is_empty());
    }

    #[test]
    fn test_add_target() {
        let mut cfg = create_config("test");
        add_target(&mut cfg, "https://example.com", vec![
            css_selector("title", "h1"),
            css_selector("links", "a"),
        ]);
        assert_eq!(cfg.targets.len(), 1);
        assert_eq!(cfg.targets[0].selectors.len(), 2);
    }

    #[test]
    fn test_retry_delay() {
        let policy = RetryPolicy::default();
        assert_eq!(retry_delay_ms(&policy, 0), 1000);
        assert_eq!(retry_delay_ms(&policy, 1), 2000);
        assert_eq!(retry_delay_ms(&policy, 2), 4000);
    }

    #[test]
    fn test_extract_by_regex() {
        let html = r#"<title>Hello World</title><title>Test</title>"#;
        let results = extract_by_regex(html, r"<title>(.*?)</title>");
        assert_eq!(results.len(), 2);
        assert_eq!(results[0], "Hello World");
    }

    #[test]
    fn test_create_job() {
        let cfg = create_config("test");
        let job = create_job(&cfg);
        assert_eq!(job.status, JobStatus::Queued);
        assert_eq!(job.config_id, cfg.id);
    }
}
