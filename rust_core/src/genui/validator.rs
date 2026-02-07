//! GenUI Validator — Validates DashboardSpec for correctness.
//!
//! Runs structural, semantic, and performance checks against a DashboardSpec,
//! collecting errors (hard failures) and warnings (advisory notices).
//! A spec is valid only when zero errors are present.

use super::components::ComponentType;
use super::protocol::{DashboardSpec, SemanticZone, ValidationResult};
use std::collections::HashSet;

/// Validates `DashboardSpec` instances for structural integrity,
/// semantic correctness, and performance considerations.
pub struct DashboardValidator;

impl DashboardValidator {
    /// Run all validation checks against the given spec.
    ///
    /// Returns a `ValidationResult` with `valid == true` only when
    /// zero errors are found. Warnings do not affect validity.
    pub fn validate(spec: &DashboardSpec) -> ValidationResult {
        let mut errors: Vec<String> = Vec::new();
        let mut warnings: Vec<String> = Vec::new();

        Self::check_id(spec, &mut errors);
        Self::check_title(spec, &mut errors);
        Self::check_surfaces(spec, &mut errors);
        Self::check_surface_ids(spec, &mut errors);
        Self::check_component_types(spec, &mut errors);
        Self::check_zones(spec, &mut errors);
        Self::check_variety(spec, &mut warnings);
        Self::check_consecutive(spec, &mut warnings);
        Self::check_surface_count(spec, &mut warnings);

        ValidationResult {
            valid: errors.is_empty(),
            errors,
            warnings,
        }
    }

    // ── Error checks ─────────────────────────────────────────────

    /// The dashboard id must be non-empty.
    fn check_id(spec: &DashboardSpec, errors: &mut Vec<String>) {
        if spec.id.trim().is_empty() {
            errors.push("Dashboard id must not be empty".into());
        }
    }

    /// The dashboard title must be non-empty.
    fn check_title(spec: &DashboardSpec, errors: &mut Vec<String>) {
        if spec.title.trim().is_empty() {
            errors.push("Dashboard title must not be empty".into());
        }
    }

    /// The spec must contain at least one surface.
    fn check_surfaces(spec: &DashboardSpec, errors: &mut Vec<String>) {
        if spec.surfaces.is_empty() {
            errors.push("Dashboard must have at least 1 surface".into());
        }
    }

    /// All surface IDs must be unique within the spec.
    fn check_surface_ids(spec: &DashboardSpec, errors: &mut Vec<String>) {
        let mut seen = HashSet::new();
        for surface in &spec.surfaces {
            if !seen.insert(&surface.id) {
                errors.push(format!("Duplicate surface id: {}", surface.id));
            }
        }
    }

    /// Every surface `component_type` string must correspond to a valid
    /// `ComponentType` variant (snake_case format via `ComponentType::from_str`).
    fn check_component_types(spec: &DashboardSpec, errors: &mut Vec<String>) {
        for surface in &spec.surfaces {
            if ComponentType::from_str(&surface.component_type).is_none() {
                errors.push(format!(
                    "Unknown component_type '{}' on surface '{}'",
                    surface.component_type, surface.id
                ));
            }
        }
    }

    /// Every zone referenced by a surface must appear in the spec's
    /// `zones` list.
    fn check_zones(spec: &DashboardSpec, errors: &mut Vec<String>) {
        let declared_zones: HashSet<SemanticZone> =
            spec.zones.iter().map(|zs| zs.zone).collect();

        for surface in &spec.surfaces {
            if !declared_zones.contains(&surface.zone) {
                errors.push(format!(
                    "Surface '{}' references zone {:?} which is not declared in spec.zones",
                    surface.id, surface.zone
                ));
            }
        }
    }

    // ── Warning checks ───────────────────────────────────────────

    /// Warn if fewer than 4 unique component types are used — the
    /// dashboard may lack visual variety.
    fn check_variety(spec: &DashboardSpec, warnings: &mut Vec<String>) {
        let unique_types: HashSet<&str> = spec
            .surfaces
            .iter()
            .map(|s| s.component_type.as_str())
            .collect();

        if !spec.surfaces.is_empty() && unique_types.len() < 4 {
            warnings.push(format!(
                "Low component variety: only {} unique component type(s). \
                 Consider using at least 4 for a richer dashboard.",
                unique_types.len()
            ));
        }
    }

    /// Warn if 3 or more consecutive surfaces share the same
    /// `component_type` — this can feel repetitive in the rendered layout.
    fn check_consecutive(spec: &DashboardSpec, warnings: &mut Vec<String>) {
        if spec.surfaces.len() < 3 {
            return;
        }

        let mut run_start = 0;
        for i in 1..spec.surfaces.len() {
            if spec.surfaces[i].component_type != spec.surfaces[run_start].component_type {
                run_start = i;
            } else if i - run_start + 1 >= 3 {
                warnings.push(format!(
                    "3+ consecutive surfaces with component_type '{}' starting at surface '{}'",
                    spec.surfaces[run_start].component_type, spec.surfaces[run_start].id
                ));
                // Only warn once per run — advance run_start so we don't
                // keep emitting for every subsequent surface in the same run.
                run_start = i;
            }
        }
    }

    /// Warn if more than 30 surfaces — potential rendering performance
    /// concerns on lower-end clients.
    fn check_surface_count(spec: &DashboardSpec, warnings: &mut Vec<String>) {
        if spec.surfaces.len() > 30 {
            warnings.push(format!(
                "Dashboard has {} surfaces, which may impact rendering performance. \
                 Consider keeping it under 30.",
                spec.surfaces.len()
            ));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::genui::protocol::{
        ComponentCategory, DashboardMetadata, LayoutStrategy, Surface, ThemeConfig, ZoneSpec,
    };

    /// Helper: build a minimal valid DashboardSpec.
    fn valid_spec() -> DashboardSpec {
        DashboardSpec {
            id: "dash-001".into(),
            title: "Test Dashboard".into(),
            layout_strategy: LayoutStrategy::CardMosaic,
            zones: vec![
                ZoneSpec {
                    zone: SemanticZone::Hero,
                    grid_area: "hero".into(),
                    min_height: "200px".into(),
                    max_columns: 1,
                },
                ZoneSpec {
                    zone: SemanticZone::Metrics,
                    grid_area: "metrics".into(),
                    min_height: "auto".into(),
                    max_columns: 4,
                },
                ZoneSpec {
                    zone: SemanticZone::Content,
                    grid_area: "content".into(),
                    min_height: "auto".into(),
                    max_columns: 2,
                },
                ZoneSpec {
                    zone: SemanticZone::Tags,
                    grid_area: "tags".into(),
                    min_height: "auto".into(),
                    max_columns: 1,
                },
            ],
            surfaces: vec![
                Surface {
                    id: "s1".into(),
                    component_type: "news_hero".into(),
                    category: ComponentCategory::News,
                    zone: SemanticZone::Hero,
                    props: serde_json::json!({}),
                    data_bindings: vec![],
                    order: 0,
                },
                Surface {
                    id: "s2".into(),
                    component_type: "metrics_card".into(),
                    category: ComponentCategory::Data,
                    zone: SemanticZone::Metrics,
                    props: serde_json::json!({}),
                    data_bindings: vec![],
                    order: 1,
                },
                Surface {
                    id: "s3".into(),
                    component_type: "data_table".into(),
                    category: ComponentCategory::Data,
                    zone: SemanticZone::Content,
                    props: serde_json::json!({}),
                    data_bindings: vec![],
                    order: 2,
                },
                Surface {
                    id: "s4".into(),
                    component_type: "tag_cloud".into(),
                    category: ComponentCategory::Tags,
                    zone: SemanticZone::Tags,
                    props: serde_json::json!({}),
                    data_bindings: vec![],
                    order: 3,
                },
            ],
            data_model: serde_json::json!({}),
            theme: ThemeConfig::default(),
            metadata: DashboardMetadata::default(),
        }
    }

    /// Helper: build a surface with given id, component_type, and zone.
    fn make_surface(id: &str, component_type: &str, zone: SemanticZone) -> Surface {
        Surface {
            id: id.into(),
            component_type: component_type.into(),
            category: ComponentCategory::Data,
            zone,
            props: serde_json::json!({}),
            data_bindings: vec![],
            order: 0,
        }
    }

    #[test]
    fn test_valid_spec() {
        let spec = valid_spec();
        let result = DashboardValidator::validate(&spec);
        assert!(result.valid, "Expected valid spec, got errors: {:?}", result.errors);
        assert!(result.errors.is_empty());
    }

    #[test]
    fn test_empty_id() {
        let mut spec = valid_spec();
        spec.id = "".into();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("id must not be empty")),
            "Expected id error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_duplicate_surface_ids() {
        let mut spec = valid_spec();
        // Force two surfaces to share the same id
        spec.surfaces[1].id = spec.surfaces[0].id.clone();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("Duplicate surface id")),
            "Expected duplicate id error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_variety_warning() {
        let mut spec = valid_spec();
        // Replace all surfaces with the same component_type so unique count < 4
        spec.surfaces = vec![
            make_surface("a", "metrics_card", SemanticZone::Metrics),
            make_surface("b", "metrics_card", SemanticZone::Metrics),
            make_surface("c", "metrics_card", SemanticZone::Metrics),
        ];
        let result = DashboardValidator::validate(&spec);
        // Should still be valid (warnings only) but have a variety warning
        assert!(
            result.warnings.iter().any(|w| w.contains("variety")),
            "Expected variety warning, got warnings: {:?}",
            result.warnings
        );
    }

    #[test]
    fn test_empty_title() {
        let mut spec = valid_spec();
        spec.title = "   ".into();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("title must not be empty")),
            "Expected title error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_no_surfaces() {
        let mut spec = valid_spec();
        spec.surfaces.clear();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("at least 1 surface")),
            "Expected surfaces error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_unknown_component_type() {
        let mut spec = valid_spec();
        spec.surfaces[0].component_type = "bogus_widget".into();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("Unknown component_type")),
            "Expected unknown component_type error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_zone_not_declared() {
        let mut spec = valid_spec();
        // Remove all zones so every surface references an undeclared zone
        spec.zones.clear();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.iter().any(|e| e.contains("not declared in spec.zones")),
            "Expected zone error, got: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_consecutive_warning() {
        let mut spec = valid_spec();
        spec.surfaces = vec![
            make_surface("a", "metrics_card", SemanticZone::Metrics),
            make_surface("b", "metrics_card", SemanticZone::Metrics),
            make_surface("c", "metrics_card", SemanticZone::Metrics),
            make_surface("d", "stat_card", SemanticZone::Metrics),
        ];
        let result = DashboardValidator::validate(&spec);
        assert!(
            result.warnings.iter().any(|w| w.contains("3+ consecutive")),
            "Expected consecutive warning, got warnings: {:?}",
            result.warnings
        );
    }

    #[test]
    fn test_surface_count_warning() {
        let mut spec = valid_spec();
        spec.surfaces = (0..35)
            .map(|i| make_surface(&format!("s{}", i), "metrics_card", SemanticZone::Metrics))
            .collect();
        let result = DashboardValidator::validate(&spec);
        assert!(
            result.warnings.iter().any(|w| w.contains("performance")),
            "Expected surface count warning, got warnings: {:?}",
            result.warnings
        );
    }

    #[test]
    fn test_all_valid_component_types_accepted() {
        let spec = valid_spec();
        let result = DashboardValidator::validate(&spec);
        // None of the errors should mention component_type
        assert!(
            !result.errors.iter().any(|e| e.contains("component_type")),
            "Valid component types should not produce errors: {:?}",
            result.errors
        );
    }

    #[test]
    fn test_whitespace_only_id() {
        let mut spec = valid_spec();
        spec.id = "   \t  ".into();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(result.errors.iter().any(|e| e.contains("id must not be empty")));
    }

    #[test]
    fn test_multiple_errors_collected() {
        let mut spec = valid_spec();
        spec.id = "".into();
        spec.title = "".into();
        spec.surfaces.clear();
        let result = DashboardValidator::validate(&spec);
        assert!(!result.valid);
        assert!(
            result.errors.len() >= 3,
            "Expected at least 3 errors (id, title, surfaces), got {}: {:?}",
            result.errors.len(),
            result.errors
        );
    }
}
