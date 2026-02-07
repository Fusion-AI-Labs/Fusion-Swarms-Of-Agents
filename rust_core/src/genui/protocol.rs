//! GenUI Protocol — Core types for the Fusion GenUI dashboard system.
//!
//! Defines DashboardSpec, Surface, SemanticZone, LayoutStrategy,
//! ContentAnalysis, ThemeConfig, DataBinding and related types.

use serde::{Deserialize, Serialize};

// ── Layout Strategies (10) ──────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum LayoutStrategy {
    HeroFlow,
    MetricsFirst,
    MediaRich,
    DataDense,
    NarrativeFlow,
    ComparisonGrid,
    TimelineView,
    CardMosaic,
    SplitPanel,
    FullBleed,
}

impl Default for LayoutStrategy {
    fn default() -> Self {
        Self::CardMosaic
    }
}

// ── Semantic Zones (7) ──────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Hash, Copy)]
#[serde(rename_all = "snake_case")]
pub enum SemanticZone {
    Hero,
    Metrics,
    Insights,
    Content,
    Media,
    Resources,
    Tags,
}

impl SemanticZone {
    pub fn all() -> &'static [SemanticZone] {
        &[
            Self::Hero,
            Self::Metrics,
            Self::Insights,
            Self::Content,
            Self::Media,
            Self::Resources,
            Self::Tags,
        ]
    }
}

// ── Component Categories (11) ───────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum ComponentCategory {
    News,
    Media,
    Data,
    Lists,
    Resources,
    People,
    Summary,
    Comparison,
    Instructional,
    Layout,
    Tags,
}

// ── Data Binding ────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DataBinding {
    pub source: String,
    pub target: String,
    #[serde(default)]
    pub transform: Option<String>,
}

// ── Theme Configuration ─────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ThemeConfig {
    #[serde(default = "default_primary")]
    pub primary_color: String,
    #[serde(default = "default_accent")]
    pub accent_color: String,
    #[serde(default = "default_bg")]
    pub background: String,
    #[serde(default = "default_surface_bg")]
    pub surface_background: String,
    #[serde(default = "default_text")]
    pub text_color: String,
    #[serde(default = "default_font")]
    pub font_family: String,
    #[serde(default)]
    pub glass_morphism: bool,
    #[serde(default = "default_border_radius")]
    pub border_radius: String,
}

fn default_primary() -> String { "#3b82f6".into() }
fn default_accent() -> String { "#8b5cf6".into() }
fn default_bg() -> String { "var(--color-chat-background, #0f172a)".into() }
fn default_surface_bg() -> String { "rgba(30,41,59,0.7)".into() }
fn default_text() -> String { "#e2e8f0".into() }
fn default_font() -> String { "inherit".into() }
fn default_border_radius() -> String { "12px".into() }

impl Default for ThemeConfig {
    fn default() -> Self {
        Self {
            primary_color: default_primary(),
            accent_color: default_accent(),
            background: default_bg(),
            surface_background: default_surface_bg(),
            text_color: default_text(),
            font_family: default_font(),
            glass_morphism: true,
            border_radius: default_border_radius(),
        }
    }
}

// ── Dashboard Metadata ──────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct DashboardMetadata {
    #[serde(default)]
    pub source_type: String,
    #[serde(default)]
    pub generated_at: String,
    #[serde(default)]
    pub agent_id: String,
    #[serde(default)]
    pub version: u32,
}

// ── Zone Specification ──────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ZoneSpec {
    pub zone: SemanticZone,
    pub grid_area: String,
    #[serde(default = "default_min_height")]
    pub min_height: String,
    #[serde(default)]
    pub max_columns: u32,
}

fn default_min_height() -> String { "auto".into() }

// ── Surface (component instance) ────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Surface {
    pub id: String,
    pub component_type: String,
    pub category: ComponentCategory,
    pub zone: SemanticZone,
    #[serde(default)]
    pub props: serde_json::Value,
    #[serde(default)]
    pub data_bindings: Vec<DataBinding>,
    #[serde(default)]
    pub order: u32,
}

// ── Dashboard Specification ─────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DashboardSpec {
    pub id: String,
    pub title: String,
    pub layout_strategy: LayoutStrategy,
    pub zones: Vec<ZoneSpec>,
    pub surfaces: Vec<Surface>,
    #[serde(default)]
    pub data_model: serde_json::Value,
    #[serde(default)]
    pub theme: ThemeConfig,
    #[serde(default)]
    pub metadata: DashboardMetadata,
}

// ── Content Analysis types ──────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Entity {
    pub name: String,
    pub entity_type: String,
    #[serde(default)]
    pub count: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct ExtractedLink {
    pub url: String,
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub link_type: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct CodeBlock {
    pub language: String,
    pub code: String,
    #[serde(default)]
    pub line_count: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct TableData {
    #[serde(default)]
    pub headers: Vec<String>,
    #[serde(default)]
    pub rows: Vec<Vec<String>>,
    #[serde(default)]
    pub caption: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct HeadingInfo {
    pub text: String,
    pub level: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct KeyMetric {
    pub label: String,
    pub value: String,
    #[serde(default)]
    pub unit: String,
    #[serde(default)]
    pub trend: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ContentAnalysis {
    pub document_type: String,
    #[serde(default)]
    pub entities: Vec<Entity>,
    #[serde(default)]
    pub links: Vec<ExtractedLink>,
    #[serde(default)]
    pub code_blocks: Vec<CodeBlock>,
    #[serde(default)]
    pub tables: Vec<TableData>,
    #[serde(default)]
    pub headings: Vec<HeadingInfo>,
    #[serde(default)]
    pub key_metrics: Vec<KeyMetric>,
    pub suggested_layout: LayoutStrategy,
    #[serde(default)]
    pub word_count: u32,
    #[serde(default)]
    pub has_images: bool,
}

// ── API Request/Response types ──────────────────────────────────

#[derive(Debug, Deserialize)]
pub struct AnalyzeRequest {
    pub content: String,
}

#[derive(Debug, Deserialize)]
pub struct LayoutRequest {
    pub analysis: ContentAnalysis,
    pub surfaces: Vec<Surface>,
    #[serde(default)]
    pub title: Option<String>,
    #[serde(default)]
    pub theme: Option<ThemeConfig>,
}

#[derive(Debug, Deserialize)]
pub struct ValidateRequest {
    pub spec: DashboardSpec,
}

#[derive(Debug, Serialize)]
pub struct ValidationResult {
    pub valid: bool,
    #[serde(default)]
    pub errors: Vec<String>,
    #[serde(default)]
    pub warnings: Vec<String>,
}

#[derive(Debug, Serialize)]
pub struct ApiResponse<T: Serialize> {
    pub ok: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub data: Option<T>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}

impl<T: Serialize> ApiResponse<T> {
    pub fn ok(data: T) -> Self {
        Self { ok: true, data: Some(data), error: None }
    }

    pub fn err(msg: impl Into<String>) -> Self {
        Self { ok: false, data: None, error: Some(msg.into()) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_layout_strategy_serde() {
        let s = LayoutStrategy::HeroFlow;
        let json = serde_json::to_string(&s).unwrap();
        assert_eq!(json, "\"hero_flow\"");
        let back: LayoutStrategy = serde_json::from_str(&json).unwrap();
        assert_eq!(back, LayoutStrategy::HeroFlow);
    }

    #[test]
    fn test_semantic_zone_all() {
        assert_eq!(SemanticZone::all().len(), 7);
    }

    #[test]
    fn test_theme_defaults() {
        let theme = ThemeConfig::default();
        assert!(theme.glass_morphism);
        assert_eq!(theme.primary_color, "#3b82f6");
    }

    #[test]
    fn test_api_response_ok() {
        let resp = ApiResponse::ok(42u32);
        assert!(resp.ok);
        assert_eq!(resp.data, Some(42));
    }

    #[test]
    fn test_api_response_err() {
        let resp = ApiResponse::<()>::err("bad");
        assert!(!resp.ok);
        assert_eq!(resp.error.unwrap(), "bad");
    }
}
