//! GenUI Components — 59 component types across 11 categories.
//!
//! Each component has a default zone mapping, category, and description.

use serde::{Deserialize, Serialize};

use super::protocol::{ComponentCategory, SemanticZone};

// ── Component Type Enum (59 variants) ───────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum ComponentType {
    // News (6)
    NewsCard,
    NewsGrid,
    NewsHero,
    BreakingBanner,
    NewsTimeline,
    SourceCard,
    // Media (6)
    ImageGallery,
    VideoEmbed,
    AudioPlayer,
    MediaCarousel,
    ImageCard,
    MediaGrid,
    // Data (7)
    MetricsCard,
    DataTable,
    BarChart,
    LineChart,
    PieChart,
    StatCard,
    ProgressTracker,
    // Lists (5)
    BulletList,
    NumberedList,
    CheckList,
    AccordionList,
    TimelineList,
    // Resources (5)
    LinkCard,
    DownloadCard,
    BookmarkGrid,
    ResourceList,
    ApiEndpoint,
    // People (5)
    PersonCard,
    TeamGrid,
    QuoteBlock,
    TestimonialCard,
    AuthorBio,
    // Summary (5)
    ExecutiveSummary,
    KeyTakeaways,
    AbstractBlock,
    TldrCard,
    InsightPanel,
    // Comparison (5)
    ComparisonTable,
    ProsConsCard,
    FeatureMatrix,
    RatingCard,
    VsBlock,
    // Instructional (5)
    StepByStep,
    CodeSnippet,
    TipCard,
    WarningBlock,
    HowToGuide,
    // Layout (5)
    SectionHeader,
    Divider,
    Spacer,
    TwoColumn,
    TabGroup,
    // Tags (5)
    TagCloud,
    CategoryChips,
    StatusBadge,
    LabelStrip,
    FilterBar,
}

// ── Component Definition ────────────────────────────────────────

#[derive(Debug, Clone, Serialize)]
pub struct ComponentDef {
    pub name: String,
    pub component_type: ComponentType,
    pub category: ComponentCategory,
    pub default_zone: SemanticZone,
    pub description: String,
}

// ── ComponentType methods ───────────────────────────────────────

impl ComponentType {
    /// Returns the category for this component variant.
    pub fn category(&self) -> ComponentCategory {
        match self {
            Self::NewsCard | Self::NewsGrid | Self::NewsHero
            | Self::BreakingBanner | Self::NewsTimeline | Self::SourceCard => {
                ComponentCategory::News
            }

            Self::ImageGallery | Self::VideoEmbed | Self::AudioPlayer
            | Self::MediaCarousel | Self::ImageCard | Self::MediaGrid => {
                ComponentCategory::Media
            }

            Self::MetricsCard | Self::DataTable | Self::BarChart | Self::LineChart
            | Self::PieChart | Self::StatCard | Self::ProgressTracker => {
                ComponentCategory::Data
            }

            Self::BulletList | Self::NumberedList | Self::CheckList
            | Self::AccordionList | Self::TimelineList => {
                ComponentCategory::Lists
            }

            Self::LinkCard | Self::DownloadCard | Self::BookmarkGrid
            | Self::ResourceList | Self::ApiEndpoint => {
                ComponentCategory::Resources
            }

            Self::PersonCard | Self::TeamGrid | Self::QuoteBlock
            | Self::TestimonialCard | Self::AuthorBio => {
                ComponentCategory::People
            }

            Self::ExecutiveSummary | Self::KeyTakeaways | Self::AbstractBlock
            | Self::TldrCard | Self::InsightPanel => {
                ComponentCategory::Summary
            }

            Self::ComparisonTable | Self::ProsConsCard | Self::FeatureMatrix
            | Self::RatingCard | Self::VsBlock => {
                ComponentCategory::Comparison
            }

            Self::StepByStep | Self::CodeSnippet | Self::TipCard
            | Self::WarningBlock | Self::HowToGuide => {
                ComponentCategory::Instructional
            }

            Self::SectionHeader | Self::Divider | Self::Spacer
            | Self::TwoColumn | Self::TabGroup => {
                ComponentCategory::Layout
            }

            Self::TagCloud | Self::CategoryChips | Self::StatusBadge
            | Self::LabelStrip | Self::FilterBar => {
                ComponentCategory::Tags
            }
        }
    }

    /// Returns the default semantic zone for this component.
    pub fn default_zone(&self) -> SemanticZone {
        match self {
            // Hero zone: news hero, breaking banner
            Self::NewsHero | Self::BreakingBanner => SemanticZone::Hero,

            // Content zone: most news variants
            Self::NewsCard | Self::NewsGrid | Self::NewsTimeline | Self::SourceCard => {
                SemanticZone::Content
            }

            // Media zone: all media components
            Self::ImageGallery | Self::VideoEmbed | Self::AudioPlayer
            | Self::MediaCarousel | Self::ImageCard | Self::MediaGrid => {
                SemanticZone::Media
            }

            // Metrics zone: data/metrics/stats
            Self::MetricsCard | Self::DataTable | Self::BarChart | Self::LineChart
            | Self::PieChart | Self::StatCard | Self::ProgressTracker => {
                SemanticZone::Metrics
            }

            // Content zone: all list types
            Self::BulletList | Self::NumberedList | Self::CheckList
            | Self::AccordionList | Self::TimelineList => {
                SemanticZone::Content
            }

            // Resources zone: all resource components
            Self::LinkCard | Self::DownloadCard | Self::BookmarkGrid
            | Self::ResourceList | Self::ApiEndpoint => {
                SemanticZone::Resources
            }

            // Content zone: people components
            Self::PersonCard | Self::TeamGrid | Self::QuoteBlock
            | Self::TestimonialCard | Self::AuthorBio => {
                SemanticZone::Content
            }

            // Insights zone: summary components
            Self::ExecutiveSummary | Self::KeyTakeaways | Self::AbstractBlock
            | Self::TldrCard | Self::InsightPanel => {
                SemanticZone::Insights
            }

            // Content zone: comparison components
            Self::ComparisonTable | Self::ProsConsCard | Self::FeatureMatrix
            | Self::RatingCard | Self::VsBlock => {
                SemanticZone::Content
            }

            // Content zone: instructional components
            Self::StepByStep | Self::CodeSnippet | Self::TipCard
            | Self::WarningBlock | Self::HowToGuide => {
                SemanticZone::Content
            }

            // Content zone: layout components
            Self::SectionHeader | Self::Divider | Self::Spacer
            | Self::TwoColumn | Self::TabGroup => {
                SemanticZone::Content
            }

            // Tags zone: tag components
            Self::TagCloud | Self::CategoryChips | Self::StatusBadge
            | Self::LabelStrip | Self::FilterBar => {
                SemanticZone::Tags
            }
        }
    }

    /// Returns all 59 component types as `ComponentDef` structs with descriptions.
    pub fn all() -> Vec<ComponentDef> {
        vec![
            // ── News (6) ────────────────────────────────────────
            Self::def(Self::NewsCard, "Card displaying a single news item"),
            Self::def(Self::NewsGrid, "Grid layout of news cards"),
            Self::def(Self::NewsHero, "Large hero banner for featured news"),
            Self::def(Self::BreakingBanner, "Breaking news alert banner strip"),
            Self::def(Self::NewsTimeline, "Chronological news event timeline"),
            Self::def(Self::SourceCard, "Source attribution card with reliability"),
            // ── Media (6) ───────────────────────────────────────
            Self::def(Self::ImageGallery, "Scrollable image gallery"),
            Self::def(Self::VideoEmbed, "Embedded video player"),
            Self::def(Self::AudioPlayer, "Audio playback widget"),
            Self::def(Self::MediaCarousel, "Carousel of mixed media items"),
            Self::def(Self::ImageCard, "Single image with caption"),
            Self::def(Self::MediaGrid, "Grid layout for media items"),
            // ── Data (7) ────────────────────────────────────────
            Self::def(Self::MetricsCard, "Key metric display with trend indicator"),
            Self::def(Self::DataTable, "Tabular data display"),
            Self::def(Self::BarChart, "Bar chart visualization"),
            Self::def(Self::LineChart, "Line chart visualization"),
            Self::def(Self::PieChart, "Pie or donut chart"),
            Self::def(Self::StatCard, "Single statistic display"),
            Self::def(Self::ProgressTracker, "Progress bar with label"),
            // ── Lists (5) ───────────────────────────────────────
            Self::def(Self::BulletList, "Bulleted list of items"),
            Self::def(Self::NumberedList, "Numbered ordered list"),
            Self::def(Self::CheckList, "Checklist with toggle states"),
            Self::def(Self::AccordionList, "Collapsible accordion sections"),
            Self::def(Self::TimelineList, "Vertical timeline list"),
            // ── Resources (5) ───────────────────────────────────
            Self::def(Self::LinkCard, "External link card"),
            Self::def(Self::DownloadCard, "Downloadable file card"),
            Self::def(Self::BookmarkGrid, "Grid of bookmarked links"),
            Self::def(Self::ResourceList, "List of categorized resources"),
            Self::def(Self::ApiEndpoint, "API endpoint documentation card"),
            // ── People (5) ──────────────────────────────────────
            Self::def(Self::PersonCard, "Person profile card"),
            Self::def(Self::TeamGrid, "Grid of team member cards"),
            Self::def(Self::QuoteBlock, "Styled quotation block"),
            Self::def(Self::TestimonialCard, "Testimonial with rating"),
            Self::def(Self::AuthorBio, "Author biography block"),
            // ── Summary (5) ─────────────────────────────────────
            Self::def(Self::ExecutiveSummary, "Executive summary overview"),
            Self::def(Self::KeyTakeaways, "Key takeaways highlight list"),
            Self::def(Self::AbstractBlock, "Abstract or synopsis block"),
            Self::def(Self::TldrCard, "TL;DR summary card"),
            Self::def(Self::InsightPanel, "AI-generated insight panel"),
            // ── Comparison (5) ──────────────────────────────────
            Self::def(Self::ComparisonTable, "Feature comparison table"),
            Self::def(Self::ProsConsCard, "Pros and cons card"),
            Self::def(Self::FeatureMatrix, "Feature availability matrix"),
            Self::def(Self::RatingCard, "Star or score rating card"),
            Self::def(Self::VsBlock, "Side-by-side versus comparison"),
            // ── Instructional (5) ───────────────────────────────
            Self::def(Self::StepByStep, "Step-by-step guide"),
            Self::def(Self::CodeSnippet, "Syntax-highlighted code block"),
            Self::def(Self::TipCard, "Helpful tip card"),
            Self::def(Self::WarningBlock, "Warning or caution block"),
            Self::def(Self::HowToGuide, "How-to instructional guide"),
            // ── Layout (5) ──────────────────────────────────────
            Self::def(Self::SectionHeader, "Section heading divider"),
            Self::def(Self::Divider, "Horizontal rule divider"),
            Self::def(Self::Spacer, "Vertical spacing element"),
            Self::def(Self::TwoColumn, "Two-column layout container"),
            Self::def(Self::TabGroup, "Tabbed content container"),
            // ── Tags (5) ────────────────────────────────────────
            Self::def(Self::TagCloud, "Weighted tag cloud"),
            Self::def(Self::CategoryChips, "Chip-style category labels"),
            Self::def(Self::StatusBadge, "Colored status badge"),
            Self::def(Self::LabelStrip, "Horizontal label strip"),
            Self::def(Self::FilterBar, "Interactive filter bar"),
        ]
    }

    /// Parses a snake_case string into a `ComponentType` variant.
    pub fn from_str(s: &str) -> Option<ComponentType> {
        match s {
            "news_card" => Some(Self::NewsCard),
            "news_grid" => Some(Self::NewsGrid),
            "news_hero" => Some(Self::NewsHero),
            "breaking_banner" => Some(Self::BreakingBanner),
            "news_timeline" => Some(Self::NewsTimeline),
            "source_card" => Some(Self::SourceCard),
            "image_gallery" => Some(Self::ImageGallery),
            "video_embed" => Some(Self::VideoEmbed),
            "audio_player" => Some(Self::AudioPlayer),
            "media_carousel" => Some(Self::MediaCarousel),
            "image_card" => Some(Self::ImageCard),
            "media_grid" => Some(Self::MediaGrid),
            "metrics_card" => Some(Self::MetricsCard),
            "data_table" => Some(Self::DataTable),
            "bar_chart" => Some(Self::BarChart),
            "line_chart" => Some(Self::LineChart),
            "pie_chart" => Some(Self::PieChart),
            "stat_card" => Some(Self::StatCard),
            "progress_tracker" => Some(Self::ProgressTracker),
            "bullet_list" => Some(Self::BulletList),
            "numbered_list" => Some(Self::NumberedList),
            "check_list" => Some(Self::CheckList),
            "accordion_list" => Some(Self::AccordionList),
            "timeline_list" => Some(Self::TimelineList),
            "link_card" => Some(Self::LinkCard),
            "download_card" => Some(Self::DownloadCard),
            "bookmark_grid" => Some(Self::BookmarkGrid),
            "resource_list" => Some(Self::ResourceList),
            "api_endpoint" => Some(Self::ApiEndpoint),
            "person_card" => Some(Self::PersonCard),
            "team_grid" => Some(Self::TeamGrid),
            "quote_block" => Some(Self::QuoteBlock),
            "testimonial_card" => Some(Self::TestimonialCard),
            "author_bio" => Some(Self::AuthorBio),
            "executive_summary" => Some(Self::ExecutiveSummary),
            "key_takeaways" => Some(Self::KeyTakeaways),
            "abstract_block" => Some(Self::AbstractBlock),
            "tldr_card" => Some(Self::TldrCard),
            "insight_panel" => Some(Self::InsightPanel),
            "comparison_table" => Some(Self::ComparisonTable),
            "pros_cons_card" => Some(Self::ProsConsCard),
            "feature_matrix" => Some(Self::FeatureMatrix),
            "rating_card" => Some(Self::RatingCard),
            "vs_block" => Some(Self::VsBlock),
            "step_by_step" => Some(Self::StepByStep),
            "code_snippet" => Some(Self::CodeSnippet),
            "tip_card" => Some(Self::TipCard),
            "warning_block" => Some(Self::WarningBlock),
            "how_to_guide" => Some(Self::HowToGuide),
            "section_header" => Some(Self::SectionHeader),
            "divider" => Some(Self::Divider),
            "spacer" => Some(Self::Spacer),
            "two_column" => Some(Self::TwoColumn),
            "tab_group" => Some(Self::TabGroup),
            "tag_cloud" => Some(Self::TagCloud),
            "category_chips" => Some(Self::CategoryChips),
            "status_badge" => Some(Self::StatusBadge),
            "label_strip" => Some(Self::LabelStrip),
            "filter_bar" => Some(Self::FilterBar),
            _ => None,
        }
    }

    /// Helper to build a `ComponentDef` from a variant and description.
    fn def(ct: ComponentType, description: &str) -> ComponentDef {
        ComponentDef {
            name: ct.snake_case_name().to_string(),
            component_type: ct.clone(),
            category: ct.category(),
            default_zone: ct.default_zone(),
            description: description.to_string(),
        }
    }

    /// Returns the snake_case string name matching the serde output.
    fn snake_case_name(&self) -> &'static str {
        match self {
            Self::NewsCard => "news_card",
            Self::NewsGrid => "news_grid",
            Self::NewsHero => "news_hero",
            Self::BreakingBanner => "breaking_banner",
            Self::NewsTimeline => "news_timeline",
            Self::SourceCard => "source_card",
            Self::ImageGallery => "image_gallery",
            Self::VideoEmbed => "video_embed",
            Self::AudioPlayer => "audio_player",
            Self::MediaCarousel => "media_carousel",
            Self::ImageCard => "image_card",
            Self::MediaGrid => "media_grid",
            Self::MetricsCard => "metrics_card",
            Self::DataTable => "data_table",
            Self::BarChart => "bar_chart",
            Self::LineChart => "line_chart",
            Self::PieChart => "pie_chart",
            Self::StatCard => "stat_card",
            Self::ProgressTracker => "progress_tracker",
            Self::BulletList => "bullet_list",
            Self::NumberedList => "numbered_list",
            Self::CheckList => "check_list",
            Self::AccordionList => "accordion_list",
            Self::TimelineList => "timeline_list",
            Self::LinkCard => "link_card",
            Self::DownloadCard => "download_card",
            Self::BookmarkGrid => "bookmark_grid",
            Self::ResourceList => "resource_list",
            Self::ApiEndpoint => "api_endpoint",
            Self::PersonCard => "person_card",
            Self::TeamGrid => "team_grid",
            Self::QuoteBlock => "quote_block",
            Self::TestimonialCard => "testimonial_card",
            Self::AuthorBio => "author_bio",
            Self::ExecutiveSummary => "executive_summary",
            Self::KeyTakeaways => "key_takeaways",
            Self::AbstractBlock => "abstract_block",
            Self::TldrCard => "tldr_card",
            Self::InsightPanel => "insight_panel",
            Self::ComparisonTable => "comparison_table",
            Self::ProsConsCard => "pros_cons_card",
            Self::FeatureMatrix => "feature_matrix",
            Self::RatingCard => "rating_card",
            Self::VsBlock => "vs_block",
            Self::StepByStep => "step_by_step",
            Self::CodeSnippet => "code_snippet",
            Self::TipCard => "tip_card",
            Self::WarningBlock => "warning_block",
            Self::HowToGuide => "how_to_guide",
            Self::SectionHeader => "section_header",
            Self::Divider => "divider",
            Self::Spacer => "spacer",
            Self::TwoColumn => "two_column",
            Self::TabGroup => "tab_group",
            Self::TagCloud => "tag_cloud",
            Self::CategoryChips => "category_chips",
            Self::StatusBadge => "status_badge",
            Self::LabelStrip => "label_strip",
            Self::FilterBar => "filter_bar",
        }
    }
}

// ── Tests ───────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_component_count() {
        let all = ComponentType::all();
        assert_eq!(all.len(), 59, "Expected 59 component definitions");
    }

    #[test]
    fn test_category_mapping() {
        // News
        assert_eq!(ComponentType::NewsCard.category(), ComponentCategory::News);
        assert_eq!(ComponentType::BreakingBanner.category(), ComponentCategory::News);
        // Media
        assert_eq!(ComponentType::ImageGallery.category(), ComponentCategory::Media);
        assert_eq!(ComponentType::VideoEmbed.category(), ComponentCategory::Media);
        // Data
        assert_eq!(ComponentType::MetricsCard.category(), ComponentCategory::Data);
        assert_eq!(ComponentType::BarChart.category(), ComponentCategory::Data);
        assert_eq!(ComponentType::ProgressTracker.category(), ComponentCategory::Data);
        // Lists
        assert_eq!(ComponentType::BulletList.category(), ComponentCategory::Lists);
        assert_eq!(ComponentType::AccordionList.category(), ComponentCategory::Lists);
        // Resources
        assert_eq!(ComponentType::LinkCard.category(), ComponentCategory::Resources);
        assert_eq!(ComponentType::ApiEndpoint.category(), ComponentCategory::Resources);
        // People
        assert_eq!(ComponentType::PersonCard.category(), ComponentCategory::People);
        assert_eq!(ComponentType::AuthorBio.category(), ComponentCategory::People);
        // Summary
        assert_eq!(ComponentType::ExecutiveSummary.category(), ComponentCategory::Summary);
        assert_eq!(ComponentType::TldrCard.category(), ComponentCategory::Summary);
        // Comparison
        assert_eq!(ComponentType::ComparisonTable.category(), ComponentCategory::Comparison);
        assert_eq!(ComponentType::VsBlock.category(), ComponentCategory::Comparison);
        // Instructional
        assert_eq!(ComponentType::StepByStep.category(), ComponentCategory::Instructional);
        assert_eq!(ComponentType::CodeSnippet.category(), ComponentCategory::Instructional);
        // Layout
        assert_eq!(ComponentType::SectionHeader.category(), ComponentCategory::Layout);
        assert_eq!(ComponentType::TabGroup.category(), ComponentCategory::Layout);
        // Tags
        assert_eq!(ComponentType::TagCloud.category(), ComponentCategory::Tags);
        assert_eq!(ComponentType::FilterBar.category(), ComponentCategory::Tags);
    }

    #[test]
    fn test_from_str() {
        // Valid snake_case lookups
        assert_eq!(ComponentType::from_str("news_card"), Some(ComponentType::NewsCard));
        assert_eq!(ComponentType::from_str("breaking_banner"), Some(ComponentType::BreakingBanner));
        assert_eq!(ComponentType::from_str("image_gallery"), Some(ComponentType::ImageGallery));
        assert_eq!(ComponentType::from_str("metrics_card"), Some(ComponentType::MetricsCard));
        assert_eq!(ComponentType::from_str("data_table"), Some(ComponentType::DataTable));
        assert_eq!(ComponentType::from_str("bullet_list"), Some(ComponentType::BulletList));
        assert_eq!(ComponentType::from_str("link_card"), Some(ComponentType::LinkCard));
        assert_eq!(ComponentType::from_str("person_card"), Some(ComponentType::PersonCard));
        assert_eq!(ComponentType::from_str("executive_summary"), Some(ComponentType::ExecutiveSummary));
        assert_eq!(ComponentType::from_str("comparison_table"), Some(ComponentType::ComparisonTable));
        assert_eq!(ComponentType::from_str("step_by_step"), Some(ComponentType::StepByStep));
        assert_eq!(ComponentType::from_str("section_header"), Some(ComponentType::SectionHeader));
        assert_eq!(ComponentType::from_str("tag_cloud"), Some(ComponentType::TagCloud));
        assert_eq!(ComponentType::from_str("filter_bar"), Some(ComponentType::FilterBar));
        assert_eq!(ComponentType::from_str("tldr_card"), Some(ComponentType::TldrCard));
        assert_eq!(ComponentType::from_str("vs_block"), Some(ComponentType::VsBlock));
        assert_eq!(ComponentType::from_str("how_to_guide"), Some(ComponentType::HowToGuide));
        assert_eq!(ComponentType::from_str("divider"), Some(ComponentType::Divider));
        assert_eq!(ComponentType::from_str("spacer"), Some(ComponentType::Spacer));

        // Invalid lookups return None
        assert_eq!(ComponentType::from_str("not_a_component"), None);
        assert_eq!(ComponentType::from_str("NewsCard"), None);
        assert_eq!(ComponentType::from_str(""), None);
    }
}
