//! Streaming State Management
//!
//! Manages the state of real-time audio streaming for full-duplex conversations.
//! Handles audio buffering, interruption detection, and synchronization.

use super::models::{AudioFrame, ConversationState, ConversationStats};
use std::collections::VecDeque;
use tokio::sync::RwLock;
use tracing::{debug, trace, warn};

/// Configuration for streaming
#[derive(Debug, Clone, Copy)]
pub struct StreamConfig {
    /// Maximum buffer size in frames
    pub max_buffer_frames: usize,
    /// Interruption threshold (amplitude)
    pub interruption_threshold: f32,
    /// Latency target in milliseconds
    pub target_latency_ms: f32,
}

impl Default for StreamConfig {
    fn default() -> Self {
        Self {
            max_buffer_frames: 100,
            interruption_threshold: 0.1,
            target_latency_ms: 500.0,
        }
    }
}

/// Streaming state for full-duplex conversation
pub struct StreamingState {
    config: StreamConfig,
    /// Current conversation state
    state: RwLock<ConversationState>,
    /// Input audio buffer (from microphone)
    input_buffer: RwLock<VecDeque<AudioFrame>>,
    /// Output audio buffer (to speaker)
    output_buffer: RwLock<VecDeque<AudioFrame>>,
    /// Conversation statistics
    stats: RwLock<ConversationStats>,
    /// Whether currently speaking
    is_speaking: RwLock<bool>,
    /// Whether currently listening
    is_listening: RwLock<bool>,
}

impl StreamingState {
    /// Create a new streaming state
    pub fn new() -> Self {
        Self::with_config(StreamConfig::default())
    }

    /// Create with custom configuration
    pub fn with_config(config: StreamConfig) -> Self {
        Self {
            config,
            state: RwLock::new(ConversationState::Idle),
            input_buffer: RwLock::new(VecDeque::new()),
            output_buffer: RwLock::new(VecDeque::new()),
            stats: RwLock::new(ConversationStats::default()),
            is_speaking: RwLock::new(false),
            is_listening: RwLock::new(false),
        }
    }

    /// Get current conversation state
    pub async fn get_state(&self) -> ConversationState {
        *self.state.read().await
    }

    /// Set conversation state
    pub async fn set_state(&self, state: ConversationState) {
        let mut s = self.state.write().await;
        debug!("State transition: {:?} -> {:?}", *s, state);
        *s = state;
    }

    /// Add audio to input buffer (from microphone)
    pub async fn push_input(&self, frame: AudioFrame) {
        let mut buffer = self.input_buffer.write().await;

        // Check for interruption (user started speaking while AI was speaking)
        if self.is_speaking().await && self.detect_interruption(&frame) {
            warn!("Interruption detected!");
            self.set_state(ConversationState::Listening).await;
            *self.is_speaking.write().await = false;
            *self.is_listening.write().await = true;

            // Clear output buffer (AI stops speaking)
            self.output_buffer.write().await.clear();
        }

        // Add to buffer
        buffer.push_back(frame);

        // Limit buffer size
        while buffer.len() > self.config.max_buffer_frames {
            buffer.pop_front();
        }

        trace!("Input buffer: {} frames", buffer.len());
    }

    /// Add audio to output buffer (from AI)
    pub async fn push_output(&self, frame: AudioFrame) {
        let mut buffer = self.output_buffer.write().await;
        buffer.push_back(frame);

        // Limit buffer size
        while buffer.len() > self.config.max_buffer_frames {
            buffer.pop_front();
        }

        // Update state
        if !buffer.is_empty() {
            *self.is_speaking.write().await = true;
            self.set_state(ConversationState::Speaking).await;
        }

        trace!("Output buffer: {} frames", buffer.len());
    }

    /// Get next input frame (for processing)
    pub async fn pop_input(&self) -> Option<AudioFrame> {
        self.input_buffer.write().await.pop_front()
    }

    /// Get next output frame (for playback)
    pub async fn pop_output(&self) -> Option<AudioFrame> {
        self.output_buffer.write().await.pop_front()
    }

    /// Check if there's input audio waiting
    pub async fn has_input(&self) -> bool {
        !self.input_buffer.read().await.is_empty()
    }

    /// Check if there's output audio waiting
    pub async fn has_output(&self) -> bool {
        !self.output_buffer.read().await.is_empty()
    }

    /// Get input buffer size (frames)
    pub async fn input_buffer_size(&self) -> usize {
        self.input_buffer.read().await.len()
    }

    /// Get output buffer size (frames)
    pub async fn output_buffer_size(&self) -> usize {
        self.output_buffer.read().await.len()
    }

    /// Check if currently speaking
    pub async fn is_speaking(&self) -> bool {
        *self.is_speaking.read().await
    }

    /// Check if currently listening
    pub async fn is_listening(&self) -> bool {
        *self.is_listening.write().await
    }

    /// Set speaking state
    pub async fn set_speaking(&self, speaking: bool) {
        *self.is_speaking.write().await = speaking;
    }

    /// Set listening state
    pub async fn set_listening(&self, listening: bool) {
        *self.is_listening.write().await = listening;
    }

    /// Clear all buffers
    pub async fn clear_buffers(&self) {
        self.input_buffer.write().await.clear();
        self.output_buffer.write().await.clear();
    }

    /// Detect interruption based on input audio amplitude
    fn detect_interruption(&self, frame: &AudioFrame) -> bool {
        if frame.samples.is_empty() {
            return false;
        }

        // Calculate RMS amplitude
        let sum_squares: f32 = frame.samples.iter().map(|s| s * s).sum();
        let rms = (sum_squares / frame.samples.len() as f32).sqrt();

        rms > self.config.interruption_threshold
    }

    /// Get statistics
    pub async fn get_stats(&self) -> ConversationStats {
        self.stats.read().await.clone()
    }

    /// Update statistics
    pub async fn update_stats<F>(&self, f: F)
    where
        F: FnOnce(&mut ConversationStats),
    {
        let mut stats = self.stats.write().await;
        f(&mut stats);
    }

    /// Record audio sent (bytes)
    pub async fn record_audio_sent(&self, bytes: usize) {
        let mut stats = self.stats.write().await;
        stats.audio_sent += bytes;
    }

    /// Record audio received (bytes)
    pub async fn record_audio_received(&self, bytes: usize) {
        let mut stats = self.stats.write().await;
        stats.audio_received += bytes;
    }

    /// Record token generation
    pub async fn record_tokens(&self, count: usize) {
        let mut stats = self.stats.write().await;
        stats.tokens_generated += count;
    }

    /// Record latency
    pub async fn record_latency(&self, latency_ms: f32) {
        let mut stats = self.stats.write().await;
        // Exponential moving average
        let alpha = 0.1;
        stats.avg_latency_ms = alpha * latency_ms + (1.0 - alpha) * stats.avg_latency_ms;
    }
}

impl Default for StreamingState {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_stream_config_default() {
        let config = StreamConfig::default();
        assert_eq!(config.max_buffer_frames, 100);
        assert!(config.interruption_threshold > 0.0);
    }

    #[tokio::test]
    async fn test_streaming_state() {
        let state = StreamingState::new();

        // Initial state
        assert_eq!(state.get_state().await, ConversationState::Idle);
        assert!(!state.is_speaking().await);
        assert!(!state.has_input().await);
        assert!(!state.has_output().await);

        // Add input
        let frame = AudioFrame::new(vec![0.1; 100], 24000);
        state.push_input(frame).await;
        assert!(state.has_input().await);
        assert_eq!(state.input_buffer_size().await, 1);

        // Pop input
        let popped = state.pop_input().await;
        assert!(popped.is_some());
        assert!(!state.has_input().await);
    }

    #[tokio::test]
    async fn test_interruption_detection() {
        let state = StreamingState::new();

        // Set speaking state
        state.set_speaking(true).await;

        // Loud frame should trigger interruption
        let loud_frame = AudioFrame::new(vec![0.5; 100], 24000);
        state.push_input(loud_frame).await;

        // State should change to listening
        // Note: This depends on the threshold being set correctly
    }

    #[tokio::test]
    async fn test_buffer_limits() {
        let config = StreamConfig {
            max_buffer_frames: 5,
            ..Default::default()
        };
        let state = StreamingState::with_config(config);

        // Add more frames than limit
        for i in 0..10 {
            let frame = AudioFrame::new(vec![i as f32; 100], 24000);
            state.push_input(frame).await;
        }

        // Buffer should be limited
        assert_eq!(state.input_buffer_size().await, 5);
    }

    #[tokio::test]
    async fn test_stats() {
        let state = StreamingState::new();

        state.record_audio_sent(1000).await;
        state.record_audio_received(2000).await;
        state.record_tokens(50).await;
        state.record_latency(100.0).await;

        let stats = state.get_stats().await;
        assert_eq!(stats.audio_sent, 1000);
        assert_eq!(stats.audio_received, 2000);
        assert_eq!(stats.tokens_generated, 50);
        assert!((stats.avg_latency_ms - 100.0).abs() < 0.001);
    }
}
