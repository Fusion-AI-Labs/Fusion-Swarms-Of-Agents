//! Data models for NVIDIA Personaplex integration

use serde::{Deserialize, Serialize};
use std::path::PathBuf;

/// Voice embedding for speaker conditioning
#[derive(Debug, Clone)]
pub struct VoiceEmbedding {
    pub name: String,
    pub path: PathBuf,
}

/// Persona / system prompt for role control
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Persona {
    pub name: String,
    pub prompt: String,
    pub voice: Option<String>,
}

/// Configuration for persona/voice settings
#[derive(Debug, Clone)]
pub struct PersonaConfig {
    /// Voice embedding to use
    pub voice: Option<VoiceEmbedding>,
    /// Persona description/prompt
    pub persona_prompt: String,
    /// Optional system prompt override
    pub system_prompt: Option<String>,
}

impl Default for PersonaConfig {
    fn default() -> Self {
        Self {
            voice: None,
            persona_prompt: "You are a helpful AI assistant.".to_string(),
            system_prompt: None,
        }
    }
}

impl Persona {
    /// Create a new persona
    pub fn new(name: impl Into<String>, prompt: impl Into<String>) -> Self {
        Self {
            name: name.into(),
            prompt: prompt.into(),
            voice: None,
        }
    }

    /// Set the voice for this persona
    pub fn with_voice(mut self, voice: impl Into<String>) -> Self {
        self.voice = Some(voice.into());
        self
    }
}

/// Available voice types
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum VoiceType {
    NaturalFemale,
    NaturalMale,
    VarietyFemale,
    VarietyMale,
}

impl VoiceType {
    /// Get all available voices of this type
    pub fn voices(&self) -> Vec<&'static str> {
        match self {
            VoiceType::NaturalFemale => vec!["NATF0", "NATF1", "NATF2", "NATF3"],
            VoiceType::NaturalMale => vec!["NATM0", "NATM1", "NATM2", "NATM3"],
            VoiceType::VarietyFemale => vec!["VARF0", "VARF1", "VARF2", "VARF3", "VARF4"],
            VoiceType::VarietyMale => vec!["VARM0", "VARM1", "VARM2", "VARM3", "VARM4"],
        }
    }
}

/// Audio frame containing raw PCM data
#[derive(Debug, Clone)]
pub struct AudioFrame {
    /// PCM samples (f32, -1.0 to 1.0)
    pub samples: Vec<f32>,
    /// Sample rate in Hz
    pub sample_rate: u32,
    /// Timestamp (milliseconds since epoch)
    pub timestamp: u64,
}

impl AudioFrame {
    /// Create a new audio frame
    pub fn new(samples: Vec<f32>, sample_rate: u32) -> Self {
        Self {
            samples,
            sample_rate,
            timestamp: std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_millis() as u64,
        }
    }

    /// Get duration in seconds
    pub fn duration_secs(&self) -> f32 {
        self.samples.len() as f32 / self.sample_rate as f32
    }
}

/// Mimi encoded audio tokens
#[derive(Debug, Clone)]
pub struct MimiTokens {
    /// Quantized audio tokens (8 codebooks)
    pub codes: Vec<Vec<i32>>,
    /// Frame rate (12.5Hz for Moshi)
    pub frame_rate: f32,
}

/// WebSocket message types for Moshi protocol
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type")]
pub enum MoshiMessage {
    #[serde(rename = "handshake")]
    Handshake {
        version: String,
    },
    #[serde(rename = "audio")]
    Audio {
        /// Base64-encoded Opus audio data
        data: String,
    },
    #[serde(rename = "text")]
    Text {
        content: String,
    },
    #[serde(rename = "error")]
    Error {
        message: String,
    },
}

/// Conversation state
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum ConversationState {
    Idle,
    Connecting,
    Connected,
    Speaking,
    Listening,
    Error,
}

/// Statistics for a conversation session
#[derive(Debug, Clone, Default)]
pub struct ConversationStats {
    /// Total audio sent (bytes)
    pub audio_sent: usize,
    /// Total audio received (bytes)
    pub audio_received: usize,
    /// Number of tokens generated
    pub tokens_generated: usize,
    /// Average latency (ms)
    pub avg_latency_ms: f32,
    /// Session duration (seconds)
    pub duration_secs: f32,
}

/// Configuration for TTS synthesis
#[derive(Debug, Clone)]
pub struct SynthesisConfig {
    pub voice: String,
    pub speed: f32,
    pub language: String,
}

impl Default for SynthesisConfig {
    fn default() -> Self {
        Self {
            voice: "NATF2".to_string(),
            speed: 1.0,
            language: "en".to_string(),
        }
    }
}

/// Configuration for STT transcription
#[derive(Debug, Clone)]
pub struct TranscriptionConfig {
    pub language: String,
    pub sample_rate: u32,
}

impl Default for TranscriptionConfig {
    fn default() -> Self {
        Self {
            language: "en".to_string(),
            sample_rate: 24000,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_persona_creation() {
        let persona = Persona::new("Assistant", "You are a helpful AI.");
        assert_eq!(persona.name, "Assistant");
        assert_eq!(persona.prompt, "You are a helpful AI.");
        assert!(persona.voice.is_none());
    }

    #[test]
    fn test_persona_with_voice() {
        let persona = Persona::new("Assistant", "You are a helpful AI.")
            .with_voice("NATF2");
        assert_eq!(persona.voice, Some("NATF2".to_string()));
    }

    #[test]
    fn test_voice_type_voices() {
        let natural_female = VoiceType::NaturalFemale.voices();
        assert_eq!(natural_female.len(), 4);
        assert!(natural_female.contains(&"NATF0"));

        let variety_male = VoiceType::VarietyMale.voices();
        assert_eq!(variety_male.len(), 5);
    }

    #[test]
    fn test_audio_frame() {
        let samples = vec![0.0; 24000]; // 1 second at 24kHz
        let frame = AudioFrame::new(samples, 24000);
        assert_eq!(frame.sample_rate, 24000);
        assert!((frame.duration_secs() - 1.0).abs() < 0.001);
    }

    #[test]
    fn test_conversation_state() {
        assert_ne!(ConversationState::Idle, ConversationState::Connected);
    }
}
