//! HTML cleaning and preprocessing utilities

use super::types::{CleaningStats, ExtractionError, ExtractionResult};
use regex::Regex;

pub struct HtmlCleaner {
    remove_scripts: bool,
    remove_styles: bool,
    remove_comments: bool,
}

impl Default for HtmlCleaner {
    fn default() -> Self {
        Self {
            remove_scripts: true,
            remove_styles: true,
            remove_comments: true,
        }
    }
}

impl HtmlCleaner {
    pub fn new() -> Self {
        Self::default()
    }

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

        if self.remove_scripts {
            cleaned = self.remove_script_tags(&cleaned);
            stats.scripts_removed = 1;
        }

        if self.remove_styles {
            cleaned = self.remove_style_tags(&cleaned);
            stats.styles_removed = 1;
        }

        if self.remove_comments {
            cleaned = self.remove_html_comments(&cleaned);
            stats.comments_removed = 1;
        }

        stats.cleaned_size = cleaned.len();
        stats.compression_ratio = if original_size > 0 {
            (original_size - cleaned.len()) as f64 / original_size as f64
        } else {
            0.0
        };

        Ok((cleaned, stats))
    }

    fn remove_script_tags(&self, html: &str) -> String {
        let re = Regex::new(r"<script[^>]*>[\s\S]*?</script>")
            .unwrap_or_else(|_| Regex::new(r"<script").unwrap());
        re.replace_all(html, "").to_string()
    }

    fn remove_style_tags(&self, html: &str) -> String {
        let re = Regex::new(r"<style[^>]*>[\s\S]*?</style>")
            .unwrap_or_else(|_| Regex::new(r"<style").unwrap());
        re.replace_all(html, "").to_string()
    }

    fn remove_html_comments(&self, html: &str) -> String {
        let re = Regex::new(r"<!--[\s\S]*?-->")
            .unwrap_or_else(|_| Regex::new(r"<!--").unwrap());
        re.replace_all(html, "").to_string()
    }
}

pub fn clean_html(html: &str) -> String {
    HtmlCleaner::default().clean(html).map(|(s, _)| s).unwrap_or_else(|_| html.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_clean_html() {
        let cleaner = HtmlCleaner::new();
        let html = "<html><script>test</script><body>content</body></html>";
        let (cleaned, _) = cleaner.clean(html).unwrap();
        assert!(cleaned.contains("content"));
    }

    #[test]
    fn test_empty_html() {
        let cleaner = HtmlCleaner::new();
        let (cleaned, _) = cleaner.clean("").unwrap();
        assert!(cleaned.is_empty());
    }
}
