//! Creative Expansion Module
//!
//! Provides AI-driven creative generation: video concepts, music composition,
//! narrative generation, and multimedia pipeline orchestration.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

// ─── Data Types ───────────────────────────────────────────

/// Supported creative output formats
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum CreativeFormat {
    Video,
    Music,
    Narrative,
    Image,
    Storyboard,
}

/// Style preset for creative generation
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StylePreset {
    pub name: String,
    pub description: String,
    pub tags: Vec<String>,
    pub parameters: serde_json::Value,
}

/// A single creative asset produced by the pipeline
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreativeAsset {
    pub id: String,
    pub format: CreativeFormat,
    pub title: String,
    pub description: String,
    pub style: Option<StylePreset>,
    pub content_ref: String,       // URI or base64 payload reference
    pub metadata: AssetMetadata,
    pub created_at: DateTime<Utc>,
}

/// Metadata attached to every asset
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssetMetadata {
    pub duration_secs: Option<f64>,
    pub resolution: Option<(u32, u32)>,
    pub sample_rate: Option<u32>,
    pub word_count: Option<usize>,
    pub tags: Vec<String>,
}

impl Default for AssetMetadata {
    fn default() -> Self {
        Self {
            duration_secs: None,
            resolution: None,
            sample_rate: None,
            word_count: None,
            tags: Vec::new(),
        }
    }
}

/// Request to generate a creative asset
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GenerateRequest {
    pub format: CreativeFormat,
    pub prompt: String,
    pub style: Option<String>,
    pub max_duration_secs: Option<f64>,
    pub resolution: Option<(u32, u32)>,
    pub seed: Option<u64>,
}

/// Result of a video generation request
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VideoResult {
    pub asset: CreativeAsset,
    pub frames: u64,
    pub fps: f32,
    pub codec: String,
}

/// Result of a music composition request
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MusicResult {
    pub asset: CreativeAsset,
    pub bpm: u16,
    pub key_signature: String,
    pub instruments: Vec<String>,
}

/// Result of a narrative generation request
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NarrativeResult {
    pub asset: CreativeAsset,
    pub chapters: Vec<NarrativeChapter>,
    pub total_words: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NarrativeChapter {
    pub title: String,
    pub content: String,
    pub word_count: usize,
}

// ─── Pipeline ─────────────────────────────────────────────

/// Multi-step creative pipeline that chains generation steps
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreativePipeline {
    pub id: String,
    pub name: String,
    pub steps: Vec<PipelineStep>,
    pub status: PipelineStatus,
    pub assets: Vec<CreativeAsset>,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum PipelineStatus {
    Pending,
    Running,
    Completed,
    Failed,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PipelineStep {
    pub order: u32,
    pub format: CreativeFormat,
    pub prompt: String,
    pub depends_on: Vec<u32>,
}

// ─── Functions ────────────────────────────────────────────

/// Generate a video concept from a text prompt
pub fn generate_video(req: &GenerateRequest) -> anyhow::Result<VideoResult> {
    let asset = CreativeAsset {
        id: Uuid::new_v4().to_string(),
        format: CreativeFormat::Video,
        title: format!("Video: {}", truncate(&req.prompt, 48)),
        description: req.prompt.clone(),
        style: None,
        content_ref: String::new(),
        metadata: AssetMetadata {
            duration_secs: req.max_duration_secs.or(Some(30.0)),
            resolution: req.resolution.or(Some((1920, 1080))),
            ..Default::default()
        },
        created_at: Utc::now(),
    };

    Ok(VideoResult {
        asset,
        frames: 900,
        fps: 30.0,
        codec: "h264".into(),
    })
}

/// Compose music from a text prompt
pub fn compose_music(req: &GenerateRequest) -> anyhow::Result<MusicResult> {
    let asset = CreativeAsset {
        id: Uuid::new_v4().to_string(),
        format: CreativeFormat::Music,
        title: format!("Track: {}", truncate(&req.prompt, 48)),
        description: req.prompt.clone(),
        style: None,
        content_ref: String::new(),
        metadata: AssetMetadata {
            duration_secs: req.max_duration_secs.or(Some(180.0)),
            sample_rate: Some(44100),
            ..Default::default()
        },
        created_at: Utc::now(),
    };

    Ok(MusicResult {
        asset,
        bpm: 120,
        key_signature: "C major".into(),
        instruments: vec!["piano".into(), "strings".into(), "drums".into()],
    })
}

/// Generate a narrative / story from a text prompt
pub fn generate_narrative(req: &GenerateRequest) -> anyhow::Result<NarrativeResult> {
    let chapter = NarrativeChapter {
        title: "Chapter 1".into(),
        content: req.prompt.clone(),
        word_count: req.prompt.split_whitespace().count(),
    };

    let total_words = chapter.word_count;

    let asset = CreativeAsset {
        id: Uuid::new_v4().to_string(),
        format: CreativeFormat::Narrative,
        title: format!("Story: {}", truncate(&req.prompt, 48)),
        description: req.prompt.clone(),
        style: None,
        content_ref: String::new(),
        metadata: AssetMetadata {
            word_count: Some(total_words),
            ..Default::default()
        },
        created_at: Utc::now(),
    };

    Ok(NarrativeResult {
        asset,
        chapters: vec![chapter],
        total_words,
    })
}

/// Create a new empty pipeline
pub fn create_pipeline(name: &str, steps: Vec<PipelineStep>) -> CreativePipeline {
    CreativePipeline {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        steps,
        status: PipelineStatus::Pending,
        assets: Vec::new(),
        created_at: Utc::now(),
    }
}

fn truncate(s: &str, max: usize) -> &str {
    if s.len() <= max { s } else { &s[..max] }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_generate_video() {
        let req = GenerateRequest {
            format: CreativeFormat::Video,
            prompt: "A sunset over the ocean".into(),
            style: None,
            max_duration_secs: Some(10.0),
            resolution: None,
            seed: None,
        };
        let result = generate_video(&req).unwrap();
        assert_eq!(result.asset.format, CreativeFormat::Video);
        assert_eq!(result.fps, 30.0);
    }

    #[test]
    fn test_compose_music() {
        let req = GenerateRequest {
            format: CreativeFormat::Music,
            prompt: "Upbeat electronic dance track".into(),
            style: None,
            max_duration_secs: None,
            resolution: None,
            seed: None,
        };
        let result = compose_music(&req).unwrap();
        assert_eq!(result.bpm, 120);
        assert!(!result.instruments.is_empty());
    }

    #[test]
    fn test_pipeline_creation() {
        let steps = vec![
            PipelineStep { order: 1, format: CreativeFormat::Narrative, prompt: "Write a story".into(), depends_on: vec![] },
            PipelineStep { order: 2, format: CreativeFormat::Video, prompt: "Visualize the story".into(), depends_on: vec![1] },
        ];
        let pipeline = create_pipeline("Test Pipeline", steps);
        assert_eq!(pipeline.status, PipelineStatus::Pending);
        assert_eq!(pipeline.steps.len(), 2);
    }
}
