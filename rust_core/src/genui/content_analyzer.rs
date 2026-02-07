//! GenUI Content Analyzer — Extracts structure, entities, and metrics from
//! markdown/text content to produce a `ContentAnalysis` for dashboard generation.

use regex::Regex;
use std::collections::HashMap;

use super::protocol::{
    CodeBlock, ContentAnalysis, Entity, ExtractedLink, HeadingInfo, KeyMetric, LayoutStrategy,
    TableData,
};

lazy_static::lazy_static! {
    // Headings: lines starting with 1-6 '#' characters followed by a space
    static ref RE_HEADING: Regex =
        Regex::new(r"(?m)^(#{1,6})\s+(.+)$").unwrap();

    // Markdown links: [text](url)
    static ref RE_LINK: Regex =
        Regex::new(r"\[([^\]]*)\]\(([^)]+)\)").unwrap();

    // Fenced code blocks: ```lang\n...\n```
    static ref RE_CODE_BLOCK: Regex =
        Regex::new(r"(?ms)^```(\w*)\r?\n(.*?)^```").unwrap();

    // Image markdown: ![
    static ref RE_IMAGE_MARK: Regex =
        Regex::new(r"!\[").unwrap();

    // Common image URL extensions (at end of string or followed by non-alphanumeric)
    static ref RE_IMAGE_URL: Regex =
        Regex::new(r"(?i)\.(png|jpe?g|gif|svg|webp|bmp|ico)(\b|\?|#|$)").unwrap();

    // @mentions
    static ref RE_MENTION: Regex =
        Regex::new(r"(?:^|\s)(@\w+)").unwrap();

    // #hashtags (must start with a letter after #, at least 2 chars in tag body)
    static ref RE_HASHTAG: Regex =
        Regex::new(r"(?:^|\s)(#[A-Za-z]\w{1,})").unwrap();

    // Capitalized multi-word phrases: two or more consecutive capitalized words
    static ref RE_CAPITALIZED_PHRASE: Regex =
        Regex::new(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b").unwrap();

    // Metric patterns: "Label: $1.2M", "Growth: 15%", "Count: 42"
    static ref RE_METRIC: Regex =
        Regex::new(r"(?m)([A-Za-z][\w\s]{0,30}?):\s*(\$?[\d,.]+\s*[%KMBTkmbt]?\w*)").unwrap();
}

/// Convenience free function: analyze content and return a `ContentAnalysis`.
/// Delegates to `ContentAnalyzer::analyze`.
pub fn analyze(content: &str) -> ContentAnalysis {
    ContentAnalyzer::analyze(content)
}

/// Analyzes markdown/text content and produces a `ContentAnalysis`.
pub struct ContentAnalyzer;

impl ContentAnalyzer {
    /// Main entry point: analyze content and return a filled `ContentAnalysis`.
    pub fn analyze(content: &str) -> ContentAnalysis {
        let headings = extract_headings(content);
        let links = extract_links(content);
        let code_blocks = extract_code_blocks(content);
        let tables = extract_tables(content);
        let entities = extract_entities(content);
        let key_metrics = extract_metrics(content);
        let word_count = count_words(content);
        let images = has_images(content);

        let document_type = classify_document(
            &headings,
            &links,
            &code_blocks,
            &tables,
            &key_metrics,
            word_count,
        );

        let suggested_layout = suggest_layout(
            &document_type,
            &headings,
            &code_blocks,
            &tables,
            &key_metrics,
        );

        ContentAnalysis {
            document_type,
            entities,
            links,
            code_blocks,
            tables,
            headings,
            key_metrics,
            suggested_layout,
            word_count,
            has_images: images,
        }
    }
}

// ── Internal helpers ─────────────────────────────────────────────

/// Extract markdown headings (# through ######) with their text and level.
fn extract_headings(content: &str) -> Vec<HeadingInfo> {
    RE_HEADING
        .captures_iter(content)
        .map(|cap| HeadingInfo {
            level: cap[1].len() as u32,
            text: cap[2].trim().to_string(),
        })
        .collect()
}

/// Extract `[text](url)` markdown links and classify as "external", "internal",
/// or "image" based on URL pattern and surrounding context.
fn extract_links(content: &str) -> Vec<ExtractedLink> {
    RE_LINK
        .captures_iter(content)
        .map(|cap| {
            let text = cap[1].to_string();
            let url = cap[2].to_string();
            let link_type = classify_link(&url, content, cap.get(0).unwrap().start());
            ExtractedLink {
                url,
                text,
                link_type,
            }
        })
        .collect()
}

/// Classify a link as "image", "internal", or "external".
fn classify_link(url: &str, content: &str, match_start: usize) -> String {
    // Check if this link is preceded by `!` making it an image reference
    if match_start > 0 {
        let before = &content[..match_start];
        if before.ends_with('!') {
            return "image".to_string();
        }
    }

    // Check for image URL extensions
    if RE_IMAGE_URL.is_match(url) {
        return "image".to_string();
    }

    // Internal links: relative paths, anchors, or same-domain references
    if url.starts_with('#')
        || url.starts_with('/')
        || url.starts_with("./")
        || url.starts_with("../")
        || (!url.contains("://") && !url.starts_with("mailto:"))
    {
        return "internal".to_string();
    }

    "external".to_string()
}

/// Extract fenced code blocks (```lang ... ```), including language and line count.
fn extract_code_blocks(content: &str) -> Vec<CodeBlock> {
    RE_CODE_BLOCK
        .captures_iter(content)
        .map(|cap| {
            let language = cap[1].to_string();
            let code = cap[2].to_string();
            let line_count = code.lines().count() as u32;
            CodeBlock {
                language,
                code,
                line_count,
            }
        })
        .collect()
}

/// Extract markdown tables (lines containing |) and parse headers and rows.
fn extract_tables(content: &str) -> Vec<TableData> {
    let mut tables = Vec::new();
    let lines: Vec<&str> = content.lines().collect();
    let mut i = 0;

    while i < lines.len() {
        let trimmed = lines[i].trim();

        // Look for a separator row (|---|---|)
        if is_table_separator(trimmed) && i > 0 {
            let header_line = lines[i - 1].trim();
            if header_line.contains('|') {
                let headers = parse_table_row(header_line);
                let mut rows: Vec<Vec<String>> = Vec::new();

                // Collect data rows after the separator
                let mut j = i + 1;
                while j < lines.len() {
                    let row_line = lines[j].trim();
                    if row_line.contains('|') && !row_line.is_empty() {
                        let row = parse_table_row(row_line);
                        if !row.is_empty() {
                            rows.push(row);
                        }
                        j += 1;
                    } else {
                        break;
                    }
                }

                tables.push(TableData {
                    headers,
                    rows,
                    caption: String::new(),
                });

                i = j;
                continue;
            }
        }
        i += 1;
    }

    tables
}

/// Check if a line is a markdown table separator (e.g., "|---|---|").
fn is_table_separator(line: &str) -> bool {
    if !line.contains('|') || !line.contains('-') {
        return false;
    }
    line.split('|')
        .filter(|cell| !cell.is_empty())
        .all(|cell| {
            let c = cell.trim();
            c.chars().all(|ch| ch == '-' || ch == ':' || ch == ' ') && c.contains('-')
        })
}

/// Parse a single pipe-delimited table row into cells.
fn parse_table_row(line: &str) -> Vec<String> {
    let trimmed = line.trim();
    let stripped = trimmed.strip_prefix('|').unwrap_or(trimmed);
    let stripped = stripped.strip_suffix('|').unwrap_or(stripped);
    stripped
        .split('|')
        .map(|cell| cell.trim().to_string())
        .filter(|cell| !cell.is_empty())
        .collect()
}

/// Simple entity extraction: find capitalized multi-word phrases, @mentions,
/// and #hashtags. Deduplicate and count occurrences.
fn extract_entities(content: &str) -> Vec<Entity> {
    let mut counts: HashMap<(String, String), u32> = HashMap::new();

    // Capitalized multi-word phrases
    for cap in RE_CAPITALIZED_PHRASE.captures_iter(content) {
        let name = cap[1].to_string();
        if name.split_whitespace().count() < 2 {
            continue;
        }
        *counts.entry((name, "phrase".to_string())).or_insert(0) += 1;
    }

    // @mentions
    for cap in RE_MENTION.captures_iter(content) {
        let name = cap[1].to_string();
        *counts.entry((name, "mention".to_string())).or_insert(0) += 1;
    }

    // #hashtags
    for cap in RE_HASHTAG.captures_iter(content) {
        let name = cap[1].to_string();
        *counts.entry((name, "hashtag".to_string())).or_insert(0) += 1;
    }

    let mut entities: Vec<Entity> = counts
        .into_iter()
        .map(|((name, entity_type), count)| Entity {
            name,
            entity_type,
            count,
        })
        .collect();

    // Sort by count descending, then name ascending for determinism
    entities.sort_by(|a, b| b.count.cmp(&a.count).then_with(|| a.name.cmp(&b.name)));

    entities
}

/// Extract key metrics from patterns like "Revenue: $1.2M", "Growth: 15%".
/// Finds label-colon-value patterns and extracts label, value, and unit.
fn extract_metrics(content: &str) -> Vec<KeyMetric> {
    let mut metrics = Vec::new();

    for cap in RE_METRIC.captures_iter(content) {
        let label = cap[1].trim().to_string();
        let raw_value = cap[2].trim().to_string();

        // Skip things that look like timestamps (HH:MM), URLs, or headings
        if label.is_empty()
            || label.starts_with("http")
            || label.starts_with('#')
            || label.len() <= 1
        {
            continue;
        }

        let (value, unit) = parse_value_unit(&raw_value);

        metrics.push(KeyMetric {
            label,
            value,
            unit,
            trend: String::new(),
        });
    }

    metrics
}

/// Separate a raw value like "$1.2M" or "15%" into (value, unit).
fn parse_value_unit(raw: &str) -> (String, String) {
    let raw = raw.trim();

    // Handle currency prefix
    if let Some(rest) = raw.strip_prefix('$') {
        let (num, suffix) = split_numeric_suffix(rest);
        let unit = if suffix.is_empty() {
            "USD".to_string()
        } else {
            format!("USD {}", suffix)
        };
        return (format!("${}", num), unit);
    }

    // Handle percentage suffix
    if raw.ends_with('%') {
        let num = raw.trim_end_matches('%').trim();
        return (num.to_string(), "%".to_string());
    }

    // Handle suffixes like K, M, B, T or other unit words
    let (num, suffix) = split_numeric_suffix(raw);
    (num.to_string(), suffix.to_string())
}

/// Split "1.2M" into ("1.2", "M"), "42" into ("42", "").
fn split_numeric_suffix(s: &str) -> (&str, &str) {
    let s = s.trim();
    if let Some(pos) = s.find(|c: char| !c.is_ascii_digit() && c != '.' && c != ',') {
        (&s[..pos], s[pos..].trim())
    } else {
        (s, "")
    }
}

/// Classify the document type based on extracted content signals.
/// Returns one of: "report", "tutorial", "api_docs", "news", "comparison",
/// "narrative", "data_heavy", "mixed".
fn classify_document(
    headings: &[HeadingInfo],
    links: &[ExtractedLink],
    code_blocks: &[CodeBlock],
    tables: &[TableData],
    metrics: &[KeyMetric],
    word_count: u32,
) -> String {
    let heading_count = headings.len();
    let code_count = code_blocks.len();
    let table_count = tables.len();
    let metric_count = metrics.len();

    // Check heading text for classification signals
    let has_api_keywords = headings.iter().any(|h| {
        let lower = h.text.to_lowercase();
        lower.contains("api")
            || lower.contains("endpoint")
            || lower.contains("request")
            || lower.contains("response")
            || lower.contains("parameters")
    });

    let has_tutorial_keywords = headings.iter().any(|h| {
        let lower = h.text.to_lowercase();
        lower.contains("step")
            || lower.contains("tutorial")
            || lower.contains("how to")
            || lower.contains("getting started")
            || lower.contains("installation")
            || lower.contains("setup")
            || lower.contains("prerequisites")
    });

    let has_comparison_keywords = headings.iter().any(|h| {
        let lower = h.text.to_lowercase();
        lower.contains("comparison")
            || lower.contains("vs")
            || lower.contains("versus")
            || lower.contains("pros")
            || lower.contains("cons")
            || lower.contains("alternatives")
    });

    // API documentation: code blocks + API-related headings
    if has_api_keywords && code_count >= 2 {
        return "api_docs".to_string();
    }

    // Tutorial: step-related headings + code blocks
    if has_tutorial_keywords && code_count >= 1 {
        return "tutorial".to_string();
    }

    // Comparison: comparison keywords or multiple tables with headings
    if has_comparison_keywords || (table_count >= 2 && heading_count >= 3) {
        return "comparison".to_string();
    }

    // Data-heavy: many tables or metrics dominate
    if table_count >= 3 || metric_count >= 5 {
        return "data_heavy".to_string();
    }

    // Report: metrics + structured headings
    if metric_count >= 2 && heading_count >= 3 {
        return "report".to_string();
    }

    // News: short content, few headings, external links
    let external_link_count = links.iter().filter(|l| l.link_type == "external").count();
    if word_count < 500 && external_link_count >= 2 && heading_count <= 3 {
        return "news".to_string();
    }

    // Narrative: long content, few tables/code, sequential headings
    if word_count > 800 && code_count == 0 && table_count == 0 {
        return "narrative".to_string();
    }

    // Mixed fallback
    "mixed".to_string()
}

/// Suggest a `LayoutStrategy` based on document type. Maps document types to
/// layout strategies:
///   - "report"      -> MetricsFirst
///   - "tutorial"    -> NarrativeFlow
///   - "api_docs"    -> DataDense
///   - "news"        -> HeroFlow
///   - "comparison"  -> ComparisonGrid
///   - "narrative"   -> NarrativeFlow
///   - "data_heavy"  -> DataDense
///   - _             -> CardMosaic
fn suggest_layout(
    doc_type: &str,
    _headings: &[HeadingInfo],
    _code_blocks: &[CodeBlock],
    _tables: &[TableData],
    _metrics: &[KeyMetric],
) -> LayoutStrategy {
    match doc_type {
        "report" => LayoutStrategy::MetricsFirst,
        "tutorial" => LayoutStrategy::NarrativeFlow,
        "api_docs" => LayoutStrategy::DataDense,
        "news" => LayoutStrategy::HeroFlow,
        "comparison" => LayoutStrategy::ComparisonGrid,
        "narrative" => LayoutStrategy::NarrativeFlow,
        "data_heavy" => LayoutStrategy::DataDense,
        _ => LayoutStrategy::CardMosaic,
    }
}

/// Simple whitespace-split word count.
fn count_words(content: &str) -> u32 {
    content.split_whitespace().count() as u32
}

/// Check for image markdown `![` or common image URL extensions.
fn has_images(content: &str) -> bool {
    RE_IMAGE_MARK.is_match(content) || RE_IMAGE_URL.is_match(content)
}

// ── Tests ────────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_extract_headings() {
        let content = "# Title\n\nSome text.\n\n## Subtitle\n\nMore text.";
        let headings = extract_headings(content);

        assert_eq!(headings.len(), 2);
        assert_eq!(headings[0].text, "Title");
        assert_eq!(headings[0].level, 1);
        assert_eq!(headings[1].text, "Subtitle");
        assert_eq!(headings[1].level, 2);
    }

    #[test]
    fn test_extract_headings_all_levels() {
        let content = "# H1\n## H2\n### H3\n#### H4\n##### H5\n###### H6";
        let headings = extract_headings(content);

        assert_eq!(headings.len(), 6);
        for (i, h) in headings.iter().enumerate() {
            assert_eq!(h.level, (i + 1) as u32);
        }
    }

    #[test]
    fn test_extract_links() {
        let content = "Visit [Google](https://google.com) or check [docs](./api.md).";
        let links = extract_links(content);

        assert_eq!(links.len(), 2);
        assert_eq!(links[0].text, "Google");
        assert_eq!(links[0].url, "https://google.com");
        assert_eq!(links[0].link_type, "external");
        assert_eq!(links[1].text, "docs");
        assert_eq!(links[1].url, "./api.md");
        assert_eq!(links[1].link_type, "internal");
    }

    #[test]
    fn test_extract_links_image() {
        let content = "Here is an image: ![Alt text](https://example.com/photo.png)";
        let links = extract_links(content);

        assert_eq!(links.len(), 1);
        assert_eq!(links[0].link_type, "image");
    }

    #[test]
    fn test_extract_links_anchor() {
        let content = "Jump to [section](#overview)";
        let links = extract_links(content);

        assert_eq!(links.len(), 1);
        assert_eq!(links[0].link_type, "internal");
    }

    #[test]
    fn test_extract_code_blocks() {
        let content = "Some text\n\n```rust\nfn main() {\n    println!(\"hello\");\n}\n```\n\nMore text.";
        let blocks = extract_code_blocks(content);

        assert_eq!(blocks.len(), 1);
        assert_eq!(blocks[0].language, "rust");
        assert!(blocks[0].code.contains("fn main()"));
        assert!(blocks[0].line_count >= 3);
    }

    #[test]
    fn test_extract_code_blocks_no_language() {
        let content = "```\nplain code\n```";
        let blocks = extract_code_blocks(content);

        assert_eq!(blocks.len(), 1);
        assert_eq!(blocks[0].language, "");
        assert!(blocks[0].code.contains("plain code"));
    }

    #[test]
    fn test_extract_tables() {
        let content = "\
| Name   | Age | City   |
|--------|-----|--------|
| Alice  | 30  | NYC    |
| Bob    | 25  | London |
";
        let tables = extract_tables(content);

        assert_eq!(tables.len(), 1);
        assert_eq!(tables[0].headers, vec!["Name", "Age", "City"]);
        assert_eq!(tables[0].rows.len(), 2);
        assert_eq!(tables[0].rows[0], vec!["Alice", "30", "NYC"]);
        assert_eq!(tables[0].rows[1], vec!["Bob", "25", "London"]);
    }

    #[test]
    fn test_extract_tables_multiple() {
        let content = "\
| A | B |
|---|---|
| 1 | 2 |

Some text between tables.

| X | Y | Z |
|---|---|---|
| a | b | c |
";
        let tables = extract_tables(content);

        assert_eq!(tables.len(), 2);
        assert_eq!(tables[0].headers, vec!["A", "B"]);
        assert_eq!(tables[1].headers, vec!["X", "Y", "Z"]);
    }

    #[test]
    fn test_extract_entities_mentions_and_hashtags() {
        let content = "Hello @alice and @bob! Check #Rust and #Rust again.";
        let entities = extract_entities(content);

        let rust_entity = entities.iter().find(|e| e.name == "#Rust");
        assert!(rust_entity.is_some(), "Should find #Rust hashtag");
        assert_eq!(rust_entity.unwrap().count, 2);
        assert_eq!(rust_entity.unwrap().entity_type, "hashtag");

        let alice = entities.iter().find(|e| e.name == "@alice");
        assert!(alice.is_some(), "Should find @alice mention");
        assert_eq!(alice.unwrap().entity_type, "mention");
    }

    #[test]
    fn test_extract_entities_capitalized_phrases() {
        let content = "United States announced today. United States is a country.";
        let entities = extract_entities(content);

        let us = entities.iter().find(|e| e.name == "United States");
        assert!(us.is_some(), "Should find 'United States' as entity");
        assert_eq!(us.unwrap().count, 2);
        assert_eq!(us.unwrap().entity_type, "phrase");
    }

    #[test]
    fn test_extract_metrics() {
        let content = "Revenue: $1.2M\nGrowth: 15%\nUsers: 42K";
        let metrics = extract_metrics(content);

        assert!(metrics.len() >= 3, "Expected at least 3 metrics, got {}", metrics.len());

        let revenue = metrics.iter().find(|m| m.label == "Revenue");
        assert!(revenue.is_some(), "Should find Revenue metric");
        assert!(revenue.unwrap().value.contains("1.2"));

        let growth = metrics.iter().find(|m| m.label == "Growth");
        assert!(growth.is_some(), "Should find Growth metric");
        assert_eq!(growth.unwrap().value, "15");
        assert_eq!(growth.unwrap().unit, "%");
    }

    #[test]
    fn test_classify_document_tutorial() {
        let headings = vec![
            HeadingInfo { text: "Getting Started".into(), level: 1 },
            HeadingInfo { text: "Step 1: Install".into(), level: 2 },
            HeadingInfo { text: "Step 2: Configure".into(), level: 2 },
        ];
        let links = vec![];
        let code_blocks = vec![
            CodeBlock { language: "bash".into(), code: "cargo install".into(), line_count: 1 },
        ];
        let tables = vec![];
        let metrics = vec![];

        let doc_type = classify_document(&headings, &links, &code_blocks, &tables, &metrics, 300);
        assert_eq!(doc_type, "tutorial");
    }

    #[test]
    fn test_classify_document_report() {
        let headings = vec![
            HeadingInfo { text: "Q4 Report".into(), level: 1 },
            HeadingInfo { text: "Revenue".into(), level: 2 },
            HeadingInfo { text: "Growth".into(), level: 2 },
            HeadingInfo { text: "Outlook".into(), level: 2 },
        ];
        let links = vec![];
        let code_blocks = vec![];
        let tables = vec![];
        let metrics = vec![
            KeyMetric { label: "Revenue".into(), value: "$10M".into(), unit: "USD".into(), trend: String::new() },
            KeyMetric { label: "Growth".into(), value: "15".into(), unit: "%".into(), trend: String::new() },
        ];

        let doc_type = classify_document(&headings, &links, &code_blocks, &tables, &metrics, 600);
        assert_eq!(doc_type, "report");
    }

    #[test]
    fn test_classify_document_api_docs() {
        let headings = vec![
            HeadingInfo { text: "API Reference".into(), level: 1 },
            HeadingInfo { text: "Endpoints".into(), level: 2 },
            HeadingInfo { text: "Request Parameters".into(), level: 2 },
        ];
        let links = vec![];
        let code_blocks = vec![
            CodeBlock { language: "json".into(), code: "{}".into(), line_count: 1 },
            CodeBlock { language: "bash".into(), code: "curl ...".into(), line_count: 1 },
        ];
        let tables = vec![];
        let metrics = vec![];

        let doc_type = classify_document(&headings, &links, &code_blocks, &tables, &metrics, 400);
        assert_eq!(doc_type, "api_docs");
    }

    #[test]
    fn test_classify_document_comparison() {
        let headings = vec![
            HeadingInfo { text: "Framework Comparison".into(), level: 1 },
            HeadingInfo { text: "React vs Vue".into(), level: 2 },
            HeadingInfo { text: "Pros and Cons".into(), level: 2 },
        ];
        let links = vec![];
        let code_blocks = vec![];
        let tables = vec![];
        let metrics = vec![];

        let doc_type = classify_document(&headings, &links, &code_blocks, &tables, &metrics, 400);
        assert_eq!(doc_type, "comparison");
    }

    #[test]
    fn test_classify_document_narrative() {
        let headings = vec![];
        let links = vec![];
        let code_blocks = vec![];
        let tables = vec![];
        let metrics = vec![];

        let doc_type = classify_document(&headings, &links, &code_blocks, &tables, &metrics, 1000);
        assert_eq!(doc_type, "narrative");
    }

    #[test]
    fn test_suggest_layout_mappings() {
        let h: Vec<HeadingInfo> = vec![];
        let c: Vec<CodeBlock> = vec![];
        let t: Vec<TableData> = vec![];
        let m: Vec<KeyMetric> = vec![];

        assert_eq!(suggest_layout("report", &h, &c, &t, &m), LayoutStrategy::MetricsFirst);
        assert_eq!(suggest_layout("tutorial", &h, &c, &t, &m), LayoutStrategy::NarrativeFlow);
        assert_eq!(suggest_layout("api_docs", &h, &c, &t, &m), LayoutStrategy::DataDense);
        assert_eq!(suggest_layout("news", &h, &c, &t, &m), LayoutStrategy::HeroFlow);
        assert_eq!(suggest_layout("comparison", &h, &c, &t, &m), LayoutStrategy::ComparisonGrid);
        assert_eq!(suggest_layout("narrative", &h, &c, &t, &m), LayoutStrategy::NarrativeFlow);
        assert_eq!(suggest_layout("data_heavy", &h, &c, &t, &m), LayoutStrategy::DataDense);
        assert_eq!(suggest_layout("unknown_type", &h, &c, &t, &m), LayoutStrategy::CardMosaic);
    }

    #[test]
    fn test_count_words() {
        assert_eq!(count_words("hello world"), 2);
        assert_eq!(count_words("  one  two  three  "), 3);
        assert_eq!(count_words(""), 0);
        assert_eq!(count_words("single"), 1);
    }

    #[test]
    fn test_has_images() {
        assert!(has_images("![Alt](image.png)"));
        assert!(has_images("Check photo.jpg in the folder"));
        assert!(!has_images("No images here, just text."));
    }

    #[test]
    fn test_analyze_full() {
        let content = "\
# Quarterly Report

Revenue: $1.2M
Growth: 15%

## Overview

The company showed strong performance this quarter.
We expanded into new markets and increased our customer base.

## Key Metrics

| Metric    | Q3     | Q4     |
|-----------|--------|--------|
| Revenue   | $1.0M  | $1.2M  |
| Users     | 10K    | 15K    |

## Links

Visit [our website](https://example.com) for more details.
See [internal docs](./docs/readme.md) for technical info.

```python
import pandas as pd
df = pd.read_csv('data.csv')
print(df.describe())
```

![Chart](https://example.com/chart.png)

Follow @fusion_team and check #QuarterlyUpdate.
";

        let analysis = ContentAnalyzer::analyze(content);

        // Should find headings
        assert!(
            analysis.headings.len() >= 3,
            "Expected at least 3 headings, got {}",
            analysis.headings.len()
        );
        assert_eq!(analysis.headings[0].text, "Quarterly Report");
        assert_eq!(analysis.headings[0].level, 1);

        // Should find links
        assert!(
            analysis.links.len() >= 2,
            "Expected at least 2 links, got {}",
            analysis.links.len()
        );

        // Should find the table
        assert!(!analysis.tables.is_empty(), "Expected at least 1 table");
        assert_eq!(analysis.tables[0].headers[0], "Metric");

        // Should find the code block
        assert!(!analysis.code_blocks.is_empty(), "Expected at least 1 code block");
        assert_eq!(analysis.code_blocks[0].language, "python");

        // Should find metrics
        assert!(
            analysis.key_metrics.len() >= 2,
            "Expected at least 2 metrics, got {}",
            analysis.key_metrics.len()
        );

        // Should detect images
        assert!(analysis.has_images);

        // Word count should be reasonable
        assert!(
            analysis.word_count > 30,
            "Expected word_count > 30, got {}",
            analysis.word_count
        );

        // Should find entities (mentions, hashtags)
        let has_mention = analysis.entities.iter().any(|e| e.entity_type == "mention");
        let has_hashtag = analysis.entities.iter().any(|e| e.entity_type == "hashtag");
        assert!(has_mention, "Expected to find @mention entities");
        assert!(has_hashtag, "Expected to find #hashtag entities");

        // Document type should be a recognized classification
        let valid_types = [
            "report", "tutorial", "api_docs", "news", "comparison",
            "narrative", "data_heavy", "mixed",
        ];
        assert!(
            valid_types.contains(&analysis.document_type.as_str()),
            "Expected a valid document type, got '{}'",
            analysis.document_type
        );
    }
}
