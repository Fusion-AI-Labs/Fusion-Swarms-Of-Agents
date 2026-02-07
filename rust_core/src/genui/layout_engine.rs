//! GenUI Layout Engine -- 10 strategies, 7 semantic zones, zone assignment,
//! variety enforcement, and CSS grid generation.
//!
//! The layout engine takes a `ContentAnalysis` and a set of `Surface` instances,
//! selects the appropriate layout strategy, assigns surfaces to semantic zones,
//! enforces visual variety, and produces a `DashboardSpec` with CSS grid output.

use super::protocol::{
    ComponentCategory, ContentAnalysis, DashboardMetadata, DashboardSpec, LayoutStrategy,
    SemanticZone, Surface, ThemeConfig, ZoneSpec,
};
use chrono::Utc;
use std::collections::HashSet;
use uuid::Uuid;

// ── Layout Engine ─────────────────────────────────────────────────

pub struct LayoutEngine;

impl LayoutEngine {
    /// Main entry point. Generates a complete `DashboardSpec` from content analysis
    /// and a set of surfaces, applying strategy-based zone layout, zone assignment,
    /// and variety enforcement.
    pub fn generate(
        analysis: &ContentAnalysis,
        mut surfaces: Vec<Surface>,
        title: Option<String>,
        theme: Option<ThemeConfig>,
    ) -> DashboardSpec {
        let strategy = &analysis.suggested_layout;
        let zones = Self::generate_zones(strategy);

        Self::assign_zones(&mut surfaces, strategy);
        let warnings = Self::enforce_variety(&mut surfaces);

        // Attach warnings as metadata in the data_model if any exist
        let mut data_model = serde_json::json!({});
        if !warnings.is_empty() {
            data_model["_layout_warnings"] = serde_json::json!(warnings);
        }

        DashboardSpec {
            id: Uuid::new_v4().to_string(),
            title: title.unwrap_or_else(|| "Generated Dashboard".to_string()),
            layout_strategy: strategy.clone(),
            zones,
            surfaces,
            data_model,
            theme: theme.unwrap_or_default(),
            metadata: DashboardMetadata {
                source_type: "layout_engine".to_string(),
                generated_at: Utc::now().to_rfc3339(),
                agent_id: String::new(),
                version: 1,
            },
        }
    }

    // ── Zone Generation per Strategy ────────────────────────────

    /// Returns zone specifications with CSS grid areas for the given layout strategy.
    /// Each strategy defines which semantic zones are present and their grid placement.
    fn generate_zones(strategy: &LayoutStrategy) -> Vec<ZoneSpec> {
        match strategy {
            // HeroFlow: hero(big), content, metrics, resources, tags
            LayoutStrategy::HeroFlow => vec![
                zone(SemanticZone::Hero, "hero", "300px", 1),
                zone(SemanticZone::Content, "content", "200px", 2),
                zone(SemanticZone::Metrics, "metrics", "120px", 4),
                zone(SemanticZone::Resources, "resources", "auto", 2),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // MetricsFirst: metrics(big), insights, content, resources, tags
            LayoutStrategy::MetricsFirst => vec![
                zone(SemanticZone::Metrics, "metrics", "200px", 4),
                zone(SemanticZone::Insights, "insights", "150px", 2),
                zone(SemanticZone::Content, "content", "200px", 2),
                zone(SemanticZone::Resources, "resources", "auto", 2),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // MediaRich: hero, media(big), content, tags
            LayoutStrategy::MediaRich => vec![
                zone(SemanticZone::Hero, "hero", "200px", 1),
                zone(SemanticZone::Media, "media", "400px", 3),
                zone(SemanticZone::Content, "content", "200px", 2),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // DataDense: metrics, content(big), resources, tags
            LayoutStrategy::DataDense => vec![
                zone(SemanticZone::Metrics, "metrics", "120px", 4),
                zone(SemanticZone::Content, "content", "400px", 3),
                zone(SemanticZone::Resources, "resources", "auto", 2),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // NarrativeFlow: hero, insights, content(big), resources, tags
            LayoutStrategy::NarrativeFlow => vec![
                zone(SemanticZone::Hero, "hero", "200px", 1),
                zone(SemanticZone::Insights, "insights", "150px", 2),
                zone(SemanticZone::Content, "content", "400px", 1),
                zone(SemanticZone::Resources, "resources", "auto", 2),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // ComparisonGrid: content(full-width grid), metrics, tags
            LayoutStrategy::ComparisonGrid => vec![
                zone(SemanticZone::Content, "content", "400px", 4),
                zone(SemanticZone::Metrics, "metrics", "120px", 4),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // TimelineView: hero, content(timeline), tags
            LayoutStrategy::TimelineView => vec![
                zone(SemanticZone::Hero, "hero", "200px", 1),
                zone(SemanticZone::Content, "content", "500px", 1),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // CardMosaic: metrics, insights, content, media, resources, tags (all equal)
            LayoutStrategy::CardMosaic => vec![
                zone(SemanticZone::Metrics, "metrics", "150px", 3),
                zone(SemanticZone::Insights, "insights", "150px", 3),
                zone(SemanticZone::Content, "content", "150px", 3),
                zone(SemanticZone::Media, "media", "150px", 3),
                zone(SemanticZone::Resources, "resources", "150px", 3),
                zone(SemanticZone::Tags, "tags", "150px", 3),
            ],

            // SplitPanel: content(left), media(right), metrics, tags
            LayoutStrategy::SplitPanel => vec![
                zone(SemanticZone::Content, "content", "400px", 1),
                zone(SemanticZone::Media, "media", "400px", 1),
                zone(SemanticZone::Metrics, "metrics", "120px", 4),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],

            // FullBleed: hero(full), content(full), tags
            LayoutStrategy::FullBleed => vec![
                zone(SemanticZone::Hero, "hero", "500px", 1),
                zone(SemanticZone::Content, "content", "400px", 1),
                zone(SemanticZone::Tags, "tags", "auto", 1),
            ],
        }
    }

    // ── Zone Assignment ─────────────────────────────────────────

    /// For each surface, if its current zone is not present in the strategy's
    /// available zones, reassign it to the closest matching zone based on the
    /// surface's category.
    fn assign_zones(surfaces: &mut Vec<Surface>, strategy: &LayoutStrategy) {
        let available_zones: HashSet<SemanticZone> = Self::generate_zones(strategy)
            .iter()
            .map(|z| z.zone)
            .collect();

        for surface in surfaces.iter_mut() {
            if !available_zones.contains(&surface.zone) {
                surface.zone = Self::best_zone_for_category(&surface.category, &available_zones);
            }
        }
    }

    /// Determines the best semantic zone for a component category given the
    /// set of zones available in the current strategy.
    fn best_zone_for_category(
        category: &ComponentCategory,
        available: &HashSet<SemanticZone>,
    ) -> SemanticZone {
        // Primary and fallback preferences for each category
        let preferences: Vec<SemanticZone> = match category {
            ComponentCategory::News => vec![
                SemanticZone::Hero,
                SemanticZone::Content,
                SemanticZone::Insights,
            ],
            ComponentCategory::Media => vec![
                SemanticZone::Media,
                SemanticZone::Content,
                SemanticZone::Hero,
            ],
            ComponentCategory::Data => vec![
                SemanticZone::Metrics,
                SemanticZone::Content,
                SemanticZone::Insights,
            ],
            ComponentCategory::Lists => vec![
                SemanticZone::Content,
                SemanticZone::Insights,
                SemanticZone::Resources,
            ],
            ComponentCategory::Resources => vec![
                SemanticZone::Resources,
                SemanticZone::Content,
                SemanticZone::Insights,
            ],
            ComponentCategory::People => vec![
                SemanticZone::Content,
                SemanticZone::Insights,
                SemanticZone::Hero,
            ],
            ComponentCategory::Summary => vec![
                SemanticZone::Hero,
                SemanticZone::Insights,
                SemanticZone::Content,
            ],
            ComponentCategory::Comparison => vec![
                SemanticZone::Content,
                SemanticZone::Metrics,
                SemanticZone::Insights,
            ],
            ComponentCategory::Instructional => vec![
                SemanticZone::Content,
                SemanticZone::Insights,
                SemanticZone::Resources,
            ],
            ComponentCategory::Layout => vec![
                SemanticZone::Content,
                SemanticZone::Hero,
                SemanticZone::Insights,
            ],
            ComponentCategory::Tags => vec![
                SemanticZone::Tags,
                SemanticZone::Content,
                SemanticZone::Metrics,
            ],
        };

        // Return the first preferred zone that is available in the strategy
        for z in &preferences {
            if available.contains(z) {
                return *z;
            }
        }

        // Ultimate fallback: return the first available zone
        available
            .iter()
            .copied()
            .next()
            .unwrap_or(SemanticZone::Content)
    }

    // ── Variety Enforcement ─────────────────────────────────────

    /// Enforces variety among surfaces to avoid monotonous dashboards.
    ///
    /// Rules:
    /// 1. Must have at least 4 unique `component_type` values (warn if fewer).
    /// 2. No 3+ consecutive surfaces with the same `component_type` (reorder if found).
    ///
    /// Returns a list of warning strings for any violations detected.
    fn enforce_variety(surfaces: &mut Vec<Surface>) -> Vec<String> {
        let mut warnings = Vec::new();

        if surfaces.is_empty() {
            return warnings;
        }

        // Rule 1: Check unique component_type count
        let unique_types: HashSet<&str> = surfaces
            .iter()
            .map(|s| s.component_type.as_str())
            .collect();

        if unique_types.len() < 4 && surfaces.len() >= 4 {
            warnings.push(format!(
                "Low variety: only {} unique component types found (minimum recommended: 4)",
                unique_types.len()
            ));
        }

        // Rule 2: Break up 3+ consecutive surfaces with the same component_type
        let mut reordered = false;
        let mut i = 0;
        while i + 2 < surfaces.len() {
            if surfaces[i].component_type == surfaces[i + 1].component_type
                && surfaces[i + 1].component_type == surfaces[i + 2].component_type
            {
                // Find the next surface with a different component_type to swap with
                let current_type = surfaces[i].component_type.clone();
                let mut swap_idx = None;
                for j in (i + 3)..surfaces.len() {
                    if surfaces[j].component_type != current_type {
                        swap_idx = Some(j);
                        break;
                    }
                }

                if let Some(j) = swap_idx {
                    surfaces.swap(i + 2, j);
                    reordered = true;
                } else {
                    // Cannot break up the run -- all remaining are same type
                    break;
                }
            }
            i += 1;
        }

        if reordered {
            warnings.push(
                "Reordered surfaces to break up 3+ consecutive identical component types"
                    .to_string(),
            );
        }

        warnings
    }

    // ── CSS Grid Generation ─────────────────────────────────────

    /// Generates CSS grid layout rules for the dashboard zones.
    /// Produces `grid-template-areas`, `grid-template-rows`, and
    /// `grid-template-columns` declarations.
    pub fn generate_grid_css(spec: &DashboardSpec) -> String {
        if spec.zones.is_empty() {
            return String::new();
        }

        match &spec.layout_strategy {
            LayoutStrategy::HeroFlow => Self::css_hero_flow(),
            LayoutStrategy::MetricsFirst => Self::css_metrics_first(),
            LayoutStrategy::MediaRich => Self::css_media_rich(),
            LayoutStrategy::DataDense => Self::css_data_dense(),
            LayoutStrategy::NarrativeFlow => Self::css_narrative_flow(),
            LayoutStrategy::ComparisonGrid => Self::css_comparison_grid(),
            LayoutStrategy::TimelineView => Self::css_timeline_view(),
            LayoutStrategy::CardMosaic => Self::css_card_mosaic(),
            LayoutStrategy::SplitPanel => Self::css_split_panel(),
            LayoutStrategy::FullBleed => Self::css_full_bleed(),
        }
    }

    // -- Per-strategy CSS generators --

    fn css_hero_flow() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "hero hero"
    "content metrics"
    "resources tags";
  grid-template-columns: 2fr 1fr;
  grid-template-rows: 300px auto auto;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_metrics_first() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "metrics metrics metrics metrics"
    "insights insights content content"
    "resources resources tags tags";
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: 200px auto auto;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_media_rich() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "hero hero hero"
    "media media media"
    "content content tags";
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: 200px 400px auto;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_data_dense() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "metrics metrics metrics"
    "content content content"
    "resources resources tags";
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: 120px 1fr auto;
  gap: 12px;
}"#
        .to_string()
    }

    fn css_narrative_flow() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "hero"
    "insights"
    "content"
    "resources"
    "tags";
  grid-template-columns: 1fr;
  grid-template-rows: 200px auto 1fr auto auto;
  gap: 16px;
  max-width: 800px;
  margin: 0 auto;
}"#
        .to_string()
    }

    fn css_comparison_grid() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "content content content content"
    "metrics metrics tags tags";
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: 1fr auto;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_timeline_view() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "hero"
    "content"
    "tags";
  grid-template-columns: 1fr;
  grid-template-rows: 200px 1fr auto;
  gap: 16px;
  max-width: 900px;
  margin: 0 auto;
}"#
        .to_string()
    }

    fn css_card_mosaic() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "metrics insights content"
    "media resources tags";
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: 1fr 1fr;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_split_panel() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "content media"
    "metrics metrics"
    "tags tags";
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr auto auto;
  gap: 16px;
}"#
        .to_string()
    }

    fn css_full_bleed() -> String {
        r#".dashboard-grid {
  display: grid;
  grid-template-areas:
    "hero"
    "content"
    "tags";
  grid-template-columns: 1fr;
  grid-template-rows: 500px 1fr auto;
  gap: 0;
}"#
        .to_string()
    }
}

// ── Helper ───────────────────────────────────────────────────────

/// Helper to build a single `ZoneSpec`.
fn zone(zone: SemanticZone, grid_area: &str, min_height: &str, max_columns: u32) -> ZoneSpec {
    ZoneSpec {
        zone,
        grid_area: grid_area.to_string(),
        min_height: min_height.to_string(),
        max_columns,
    }
}

// ── Tests ────────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;
    use crate::genui::protocol::{ComponentCategory, ContentAnalysis, LayoutStrategy, Surface};

    /// Helper to build a minimal ContentAnalysis with a given layout strategy.
    fn mock_analysis(strategy: LayoutStrategy) -> ContentAnalysis {
        ContentAnalysis {
            document_type: "test".to_string(),
            entities: vec![],
            links: vec![],
            code_blocks: vec![],
            tables: vec![],
            headings: vec![],
            key_metrics: vec![],
            suggested_layout: strategy,
            word_count: 500,
            has_images: false,
        }
    }

    /// Helper to build a test surface with a given component type, category, and zone.
    fn mock_surface(
        id: &str,
        component_type: &str,
        category: ComponentCategory,
        zone: SemanticZone,
    ) -> Surface {
        Surface {
            id: id.to_string(),
            component_type: component_type.to_string(),
            category,
            zone,
            props: serde_json::json!({}),
            data_bindings: vec![],
            order: 0,
        }
    }

    #[test]
    fn test_generate_hero_flow() {
        let analysis = mock_analysis(LayoutStrategy::HeroFlow);
        let surfaces = vec![
            mock_surface("s1", "NewsHero", ComponentCategory::News, SemanticZone::Hero),
            mock_surface(
                "s2",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s3",
                "BulletList",
                ComponentCategory::Lists,
                SemanticZone::Content,
            ),
            mock_surface(
                "s4",
                "TagCloud",
                ComponentCategory::Tags,
                SemanticZone::Tags,
            ),
        ];

        let spec = LayoutEngine::generate(&analysis, surfaces, None, None);

        assert_eq!(spec.layout_strategy, LayoutStrategy::HeroFlow);
        assert_eq!(spec.title, "Generated Dashboard");
        assert!(!spec.id.is_empty());

        // HeroFlow should have 5 zones: Hero, Content, Metrics, Resources, Tags
        let zone_types: Vec<SemanticZone> = spec.zones.iter().map(|z| z.zone).collect();
        assert!(zone_types.contains(&SemanticZone::Hero));
        assert!(zone_types.contains(&SemanticZone::Content));
        assert!(zone_types.contains(&SemanticZone::Metrics));
        assert!(zone_types.contains(&SemanticZone::Resources));
        assert!(zone_types.contains(&SemanticZone::Tags));
        assert_eq!(spec.zones.len(), 5);
    }

    #[test]
    fn test_variety_enforcement() {
        let analysis = mock_analysis(LayoutStrategy::CardMosaic);

        // 5 surfaces all with the same component_type -> should trigger warning
        let surfaces = vec![
            mock_surface(
                "s1",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s2",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s3",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s4",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s5",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
        ];

        let spec = LayoutEngine::generate(&analysis, surfaces, None, None);

        // Should have a low-variety warning in the data_model
        let warnings = spec.data_model.get("_layout_warnings");
        assert!(
            warnings.is_some(),
            "Expected layout warnings for low variety"
        );
        let warnings_array = warnings.unwrap().as_array().unwrap();
        assert!(
            warnings_array
                .iter()
                .any(|w| w.as_str().unwrap().contains("Low variety")),
            "Expected a 'Low variety' warning"
        );
    }

    #[test]
    fn test_zone_assignment() {
        let analysis = mock_analysis(LayoutStrategy::ComparisonGrid);

        // ComparisonGrid only has Content, Metrics, Tags zones.
        // A surface assigned to Hero should be reassigned.
        let surfaces = vec![
            mock_surface(
                "s1",
                "NewsHero",
                ComponentCategory::News,
                SemanticZone::Hero,
            ),
            mock_surface(
                "s2",
                "MetricsCard",
                ComponentCategory::Data,
                SemanticZone::Metrics,
            ),
            mock_surface(
                "s3",
                "TagCloud",
                ComponentCategory::Tags,
                SemanticZone::Tags,
            ),
            mock_surface(
                "s4",
                "DataTable",
                ComponentCategory::Data,
                SemanticZone::Content,
            ),
        ];

        let spec = LayoutEngine::generate(&analysis, surfaces, Some("Zone Test".into()), None);

        // The News/Hero surface should have been reassigned since Hero is not
        // available in ComparisonGrid. News category prefers Hero -> Content -> Insights.
        // Content is available, so it should land there.
        let hero_surface = spec.surfaces.iter().find(|s| s.id == "s1").unwrap();
        assert_eq!(
            hero_surface.zone,
            SemanticZone::Content,
            "Hero zone should be reassigned to Content in ComparisonGrid"
        );

        // Metrics and Tags surfaces should remain unchanged
        let metrics_surface = spec.surfaces.iter().find(|s| s.id == "s2").unwrap();
        assert_eq!(metrics_surface.zone, SemanticZone::Metrics);

        let tags_surface = spec.surfaces.iter().find(|s| s.id == "s3").unwrap();
        assert_eq!(tags_surface.zone, SemanticZone::Tags);
    }

    #[test]
    fn test_grid_css_generation() {
        let analysis = mock_analysis(LayoutStrategy::HeroFlow);
        let surfaces = vec![mock_surface(
            "s1",
            "NewsHero",
            ComponentCategory::News,
            SemanticZone::Hero,
        )];

        let spec = LayoutEngine::generate(&analysis, surfaces, None, None);
        let css = LayoutEngine::generate_grid_css(&spec);

        assert!(!css.is_empty(), "CSS output should not be empty");
        assert!(
            css.contains("grid-template-areas"),
            "CSS should contain grid-template-areas"
        );
        assert!(
            css.contains("hero"),
            "HeroFlow CSS should reference the hero area"
        );
        assert!(
            css.contains("display: grid"),
            "CSS should declare display: grid"
        );
    }
}
