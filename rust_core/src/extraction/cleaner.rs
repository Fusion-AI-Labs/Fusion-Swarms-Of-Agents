//! HTML cleaning and preprocessing utilities
//!
//! Removes scripts, styles, and other noise from HTML before extraction

use super::types::{CleaningStats, ExtractionError, ExtractionResult};
use regex::Regex;

/// HTML cleaner matching Schematron training data preprocessing
pub struct HtmlCleaner {
    /// Whether to remove scripts
    remove_scripts: bool,
    /// Whether to remove styles
    remove_styles: bool,
    /// Whether to remove comments
    remove_comments: bool,
    /// Whether to remove data attributes
    remove_data_attrs: bool,
    /// Whether to remove event handlers
    remove_event_handlers: bool,
    /// Maximum length to process (0 = no limit)
    max_length: usize,
}

impl Default for HtmlCleaner {
    fn default() -> Self {
        Self {
            remove_scripts: true,
            remove_styles: true,
            remove_comments: true,
            remove_data_attrs: true,
            remove_event_handlers: true,
            max_length: 0,
        }
    }
}

impl HtmlCleaner {
    /// Create new cleaner with default settings
    pub fn new() -> Self {
        Self::default()
    }

    /// Builder method: set script removal
    pub fn remove_scripts(mut self, remove: bool) -> Self {
        self.remove_scripts = remove;
        self
    }

    /// Builder method: set style removal
    pub fn remove_styles(mut self, remove: bool) -> Self {
        self.remove_styles = remove;
        self
    }

    /// Builder method: set comment removal
    pub fn remove_comments(mut self, remove: bool) -> Self {
        self.remove_comments = remove;
        self
    }

    /// Builder method: set data attribute removal
    pub fn remove_data_attrs(mut self, remove: bool) -> Self {
        self.remove_data_attrs = remove;
        self
    }

    /// Builder method: set event handler removal
    pub fn remove_event_handlers(mut self, remove: bool) -> Self {
        self.remove_event_handlers = remove;
        self
    }

    /// Builder method: set max length
    pub fn max_length(mut self, length: usize) -> Self {
        self.max_length = length;
        self
    }

    /// Clean HTML content
    pub fn clean(&self, html: &str) -> ExtractionResult<(String, CleaningStats)> {
        if html.is_empty() {
            return Ok((String::new(), CleaningStats::default()));
        }

        let original_size = html.len();
        let mut cleaned = html.to_string();
        let mut stats = CleaningStats {
            original_size,
            ..Default::default()
        };

        // Remove scripts
        if self.remove_scripts {
            cleaned = self.remove_script_tags(&cleaned);
            stats.scripts_removed = self.count_occurrences(html, "<script");
        }

        // Remove styles
        if self.remove_styles {
            cleaned = self.remove_style_tags(&cleaned);
            cleaned = self.remove_inline_styles(&cleaned);
            stats.styles_removed = self.count_occurrences(html, "<style");
        }

        // Remove comments
        if self.remove_comments {
            cleaned = self.remove_html_comments(&cleaned);
            stats.comments_removed = self.count_occurrences(html, "<!--");
        }

        // Remove data attributes
        if self.remove_data_attrs {
            cleaned = self.remove_data_attributes(&cleaned);
        }

        // Remove event handlers
        if self.remove_event_handlers {
            cleaned = self.remove_event_handlers(&cleaned);
        }

        // Remove javascript: URLs
        cleaned = self.remove_javascript_urls(&cleaned);

        // Clean up whitespace
        cleaned = self.normalize_whitespace(&cleaned);

        // Truncate if needed
        if self.max_length > 0 && cleaned.len() > self.max_length {
            cleaned.truncate(self.max_length);
            cleaned.push_str("\n<!-- truncated -->");
        }

        stats.cleaned_size = cleaned.len();
        stats.compression_ratio = if original_size > 0 {
            (original_size - cleaned.len()) as f64 / original_size as f64
        } else {
            0.0
        };

        Ok((cleaned, stats))
    }

    /// Quick clean without stats
    pub fn clean_simple(&self, html: &str) -> String {
        self.clean(html).map(|(s, _)| s).unwrap_or_else(|_| html.to_string())
    }

    /// Remove script tags and their content
    fn remove_script_tags(&self, html: &str) -> String {
        let re = Regex::new(r"<script[^>]*>[\s\S]*?</script>")
            .unwrap_or_else(|_| Regex::new(r"<script").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove style tags and their content
    fn remove_style_tags(&self, html: &str) -> String {
        let re = Regex::new(r"<style[^>]*>[\s\S]*?</style>")
            .unwrap_or_else(|_| Regex::new(r"<style").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove inline style attributes
    fn remove_inline_styles(&self, html: &str) -> String {
        let re = Regex::new(r"\s*style=\"[^\"]*\"")
            .unwrap_or_else(|_| Regex::new(r"style=").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove HTML comments
    fn remove_html_comments(&self, html: &str) -> String {
        let re = Regex::new(r"<!--[\s\S]*?-->")
            .unwrap_or_else(|_| Regex::new(r"<!--").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove data-* attributes
    fn remove_data_attributes(&self, html: &str) -> String {
        let re = Regex::new(r"\s+data-[a-zA-Z0-9-]+=\"[^\"]*\"")
            .unwrap_or_else(|_| Regex::new(r"data-").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove event handler attributes (onclick, onload, etc.)
    fn remove_event_handlers(&self, html: &str) -> String {
        let re = Regex::new(r"\s+on\w+=\"[^\"]*\"")
            .unwrap_or_else(|_| Regex::new(r"on\w+=").unwrap());
        re.replace_all(html, "").to_string()
    }

    /// Remove javascript: URLs
    fn remove_javascript_urls(&self, html: &str) -> String {
        let re = Regex::new(r"href=\"javascript:[^\"]*\"")
            .unwrap_or_else(|_| Regex::new(r"javascript:").unwrap());
        re.replace_all(html, r#"href="#"#).to_string()
    }

    /// Normalize whitespace
    fn normalize_whitespace(&self, html: &str) -> String {
        // Replace multiple spaces/newlines with single space
        let re = Regex::new(r"\s+").unwrap();
        let result = re.replace_all(html, " ");
        
        // Preserve some structure
        let result = result.replace("> <", ">\n<");
        
        result.to_string()
    }

    /// Count occurrences of a pattern
    fn count_occurrences(&self, text: &str, pattern: &str) -> usize {
        text.matches(pattern).count()
    }
}

/// Quick clean function for convenience
pub fn clean_html(html: &str) -> String {
    HtmlCleaner::default().clean_simple(html)
}

/// Clean with full statistics
pub fn clean_html_with_stats(html: &str) -> ExtractionResult<(String, CleaningStats)> {
    HtmlCleaner::default().clean(html)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_remove_scripts() {
        let cleaner = HtmlCleaner::new();
        let html = r#"
            <html>
            <head><script>alert('xss')</script></head>
            <body>
                <script src="evil.js"></script>
                <h1>Title</h1>
            </body>
            </html>
        "#;

        let (cleaned, stats) = cleaner.clean(html).unwrap();
        
        assert!(!cleaned.contains("<script"));
        assert!(!cleaned.contains("alert"));
        assert!(cleaned.contains("<h1>Title</h1>"));
        assert_eq!(stats.scripts_removed, 2);
    }

    #[test]
    fn test_remove_styles() {
        let cleaner = HtmlCleaner::new();
        let html = r#"
            <html>
            <head><style>body{color:red}</style></head>
            <body style="background:black">
                <h1 style="font-size: 24px">Title</h1>
            </body>
            </html>
        "#;

        let (cleaned, stats) = cleaner.clean(html).unwrap();
        
        assert!(!cleaned.contains("<style"));
        assert!(!cleaned.contains("style=\""));
        assert!(cleaned.contains("<h1>"));
        assert_eq!(stats.styles_removed, 1);
    }

    #[test]
    fn test_remove_comments() {
        let cleaner = HtmlCleaner::new();
        let html = r#"
            <!-- This is a comment -->
            <h1>Title</h1>
            <!-- Another comment -->
        "#;

        let (cleaned, stats) = cleaner.clean(html).unwrap();
        
        assert!(!cleaned.contains("<!--"));
        assert!(cleaned.contains("<h1>Title</h1>"));
        assert_eq!(stats.comments_removed, 2);
    }

    #[test]
    fn test_remove_event_handlers() {
        let cleaner = HtmlCleaner::new();
        let html = r#"
            <button onclick="alert('hi')" onmouseover="hover()">Click</button>
        "#;

        let (cleaned, _) = cleaner.clean(html).unwrap();
        
        assert!(!cleaned.contains("onclick"));
        assert!(!cleaned.contains("onmouseover"));
        assert!(cleaned.contains("<button>Click</button>"));
    }

    #[test]
    fn test_remove_javascript_urls() {
        let cleaner = HtmlCleaner::new();
        let html = r#"<a href="javascript:void(0)">Click</a>"#;

        let (cleaned, _) = cleaner.clean(html).unwrap();
        
        assert!(!cleaned.contains("javascript:"));
        assert!(cleaned.contains("href=\"#\""));
    }

    #[test]
    fn test_empty_html() {
        let cleaner = HtmlCleaner::new();
        let (cleaned, _) = cleaner.clean("").unwrap();
        assert!(cleaned.is_empty());
    }

    #[test]
    fn test_max_length() {
        let cleaner = HtmlCleaner::new().max_length(50);
        let html = "<html><body><h1>Title</h1><p>Content</p></body></html>";

        let (cleaned, _) = cleaner.clean(html).unwrap();
        
        assert!(cleaned.len() <= 70); // 50 + truncation comment
        assert!(cleaned.contains("truncated"));
    }

    #[test]
    fn test_compression_ratio() {
        let cleaner = HtmlCleaner::new();
        let html = r#"
            <script>/* lots of code */</script>
            <style>/* lots of styles */</style>
            <h1>Title</h1>
        "#;

        let (_, stats) = cleaner.clean(html).unwrap();
        
        assert!(stats.original_size > stats.cleaned_size);
        assert!(stats.compression_ratio > 0.0);
    }
}
