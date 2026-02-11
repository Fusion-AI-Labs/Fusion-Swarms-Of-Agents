//! NVIDIA Personaplex - Real-time Speech-to-Speech AI Integration
//!
//! This module provides integration with NVIDIA's Personaplex model,
//! a Moshi-based full-duplex conversational AI system.
//!
//! Features:
//! - Real-time audio streaming (24kHz, 12.5Hz frame rate)
//! - Mimi neural audio codec (encode/decode)
//! - WebSocket client for Moshi server communication
//! - Voice conditioning with pre-trained embeddings
//! - Full-duplex conversation support (interruptions)
//!
//! Architecture:
//! - Audio I/O → Mimi Codec → WebSocket → Moshi Server
//! - Supports both TTS (text-to-speech) and STT (speech-to-text) modes
//! - GPU-accelerated with CUDA

pub mod audio;
pub mod client;
pub mod mimi;
pub mod models;
pub mod stream;

use std::sync::Arc;
use tokio::sync::RwLock;
use tracing::{info, warn};

pub use audio::{AudioConfig, AudioPipeline};
pub use client::{MoshiClient, MoshiConfig};
pub use mimi::{MimiCodec, MimiConfig};
pub use models::{Persona, PersonaConfig, VoiceEmbedding};
pub use stream::{StreamingState, StreamConfig};

/// Global Personaplex service instance
static INSTANCE: once_cell::sync::Lazy<Arc<RwLock<PersonaplexService>>> =
    once_cell::sync::Lazy::new(|| {
        Arc::new(RwLock::new(PersonaplexService::new()))
    });

/// Configuration for the Personaplex service
#[derive(Debug, Clone)]
pub struct PersonaplexConfig {
    /// Path to Moshi model weights
    pub model_path: std::path::PathBuf,
    /// Path to voice embeddings directory
    pub voice_path: std::path::PathBuf,
    /// WebSocket server port
    pub websocket_port: u16,
    /// CUDA device ID (0 for first GPU)
    pub cuda_device: i32,
    /// Maximum GPU memory in MB (0 = unlimited)
    pub max_gpu_memory: usize,
    /// Audio sample rate (24kHz for Moshi)
    pub sample_rate: u32,
    /// Audio frame rate (12.5Hz for Moshi)
    pub frame_rate: f32,
}

impl Default for PersonaplexConfig {
    fn default() -> Self {
        let base_dir = std::env::current_dir()
            .unwrap_or_else(|_| std::path::PathBuf::from("."))
            .join("data")
            .join("personaplex");

        Self {
            model_path: base_dir.join("models"),
            voice_path: base_dir.join("voices"),
            websocket_port: 8998,
            cuda_device: 0,
            max_gpu_memory: 0,
            sample_rate: 24000,
            frame_rate: 12.5,
        }
    }
}

/// Main Personaplex service
pub struct PersonaplexService {
    config: PersonaplexConfig,
    mimi: Option<MimiCodec>,
    client: Option<MoshiClient>,
    state: StreamingState,
    running: bool,
}

impl PersonaplexService {
    /// Create a new Personaplex service with default configuration
    pub fn new() -> Self {
        Self {
            config: PersonaplexConfig::default(),
            mimi: None,
            client: None,
            state: StreamingState::new(),
            running: false,
        }
    }

    /// Create a new service with custom configuration
    pub fn with_config(config: PersonaplexConfig) -> Self {
        Self {
            config,
            mimi: None,
            client: None,
            state: StreamingState::new(),
            running: false,
        }
    }

    /// Initialize the service (load models, start WebSocket client)
    pub async fn initialize(&mut self) -> anyhow::Result<()> {
        info!("Initializing Personaplex service...");

        // Initialize Mimi codec
        let mimi_config = MimiConfig {
            sample_rate: self.config.sample_rate,
            frame_rate: self.config.frame_rate,
            num_codebooks: 8,
            samples_per_frame: (self.config.sample_rate as f32 / self.config.frame_rate) as usize,
            use_candle: false, // CPU mode for now
        };
        self.mimi = Some(MimiCodec::new(mimi_config)?);
        info!("Mimi codec initialized");

        // Initialize WebSocket client
        let moshi_config = MoshiConfig {
            host: "localhost".to_string(),
            port: self.config.websocket_port,
            timeout_secs: 30,
            max_reconnects: 5,
        };
        self.client = Some(MoshiClient::new(moshi_config).await?);
        info!("Moshi client initialized");

        self.running = true;
        info!("Personaplex service ready");
        Ok(())
    }

    /// Shutdown the service
    pub async fn shutdown(&mut self) -> anyhow::Result<()> {
        info!("Shutting down Personaplex service...");
        self.running = false;

        if let Some(mut client) = self.client.take() {
            client.disconnect().await?;
        }

        self.mimi = None;
        info!("Personaplex service stopped");
        Ok(())
    }

    /// Check if the service is running
    pub fn is_running(&self) -> bool {
        self.running
    }

    /// Get service health status
    pub fn health_check(&self) -> HealthStatus {
        HealthStatus {
            running: self.running,
            mimi_ready: self.mimi.is_some(),
            client_connected: self.client.as_ref().map(|c| c.is_connected()).unwrap_or(false),
        }
    }

    /// Load a voice embedding by name
    pub async fn load_voice(&mut self, voice_name: &str) -> anyhow::Result<VoiceEmbedding> {
        let voice_path = self.config.voice_path.join(format!("{}.pt", voice_name));
        
        if !voice_path.exists() {
            anyhow::bail!("Voice embedding not found: {}", voice_name);
        }

        info!("Loading voice embedding: {}", voice_name);
        // TODO: Implement actual voice loading from .pt file
        Ok(VoiceEmbedding {
            name: voice_name.to_string(),
            path: voice_path,
        })
    }

    /// Start a conversation with given persona
    pub async fn start_conversation(&mut self, persona: Persona) -> anyhow::Result<ConversationHandle> {
        if !self.running {
            anyhow::bail!("Personaplex service not initialized");
        }

        info!("Starting conversation with persona: {:?}", persona);
        
        // TODO: Implement conversation start
        Ok(ConversationHandle { id: uuid::Uuid::new_v4() })
    }
}

impl Default for PersonaplexService {
    fn default() -> Self {
        Self::new()
    }
}

/// Health status of the Personaplex service
#[derive(Debug, Clone)]
pub struct HealthStatus {
    pub running: bool,
    pub mimi_ready: bool,
    pub client_connected: bool,
}

impl HealthStatus {
    /// Check if the service is healthy
    pub fn is_healthy(&self) -> bool {
        self.running && self.mimi_ready && self.client_connected
    }
}

/// Handle to an active conversation
#[derive(Debug, Clone)]
pub struct ConversationHandle {
    pub id: uuid::Uuid,
}

/// Get the global Personaplex service instance
pub fn global() -> Arc<RwLock<PersonaplexService>> {
    Arc::clone(&INSTANCE)
}

/// Initialize the global Personaplex service
pub async fn init_global() -> anyhow::Result<()> {
    let mut service = INSTANCE.write().await;
    service.initialize().await
}

/// Shutdown the global Personaplex service
pub async fn shutdown_global() -> anyhow::Result<()> {
    let mut service = INSTANCE.write().await;
    service.shutdown().await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_config() {
        let config = PersonaplexConfig::default();
        assert_eq!(config.sample_rate, 24000);
        assert_eq!(config.frame_rate, 12.5);
        assert_eq!(config.websocket_port, 8998);
    }

    #[test]
    fn test_health_status() {
        let healthy = HealthStatus {
            running: true,
            mimi_ready: true,
            client_connected: true,
        };
        assert!(healthy.is_healthy());

        let unhealthy = HealthStatus {
            running: true,
            mimi_ready: false,
            client_connected: true,
        };
        assert!(!unhealthy.is_healthy());
    }
}
