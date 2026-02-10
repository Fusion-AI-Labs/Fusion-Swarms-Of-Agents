//! Audio Pipeline
//!
//! Handles audio I/O operations including:
//! - Sample rate conversion
//! - Audio encoding/decoding (Opus)
//! - Volume normalization
//! - Audio capture and playback
//!
//! NOTE: This is a stub implementation. Full implementation requires:
//! - opus = "0.3"
//! - rubato = "0.14"
//! - hound = "3.5"

use super::models::AudioFrame;
use std::sync::Arc;
use tokio::sync::Mutex;
use tracing::{debug, info};

/// Configuration for audio pipeline
#[derive(Debug, Clone, Copy)]
pub struct AudioConfig {
    /// Input sample rate (Hz)
    pub input_sample_rate: u32,
    /// Output sample rate (Hz)
    pub output_sample_rate: u32,
    /// Target sample rate for processing (24kHz for Moshi)
    pub target_sample_rate: u32,
    /// Number of channels
    pub channels: u16,
    /// Buffer size in samples
    pub buffer_size: usize,
}

impl Default for AudioConfig {
    fn default() -> Self {
        Self {
            input_sample_rate: 48000, // Most microphones
            output_sample_rate: 48000, // Most speakers
            target_sample_rate: 24000, // Moshi requirement
            channels: 1,               // Mono
            buffer_size: 1920,         // 80ms at 24kHz
        }
    }
}

/// Audio pipeline for processing audio streams
pub struct AudioPipeline {
    config: AudioConfig,
    input_resampler: Arc<Mutex<Option<Resampler>>>,
    output_resampler: Arc<Mutex<Option<Resampler>>>,
    opus_encoder: Arc<Mutex<Option<OpusEncoder>>>,
    opus_decoder: Arc<Mutex<Option<OpusDecoder>>>,
}

impl AudioPipeline {
    /// Create a new audio pipeline
    pub fn new(config: AudioConfig) -> anyhow::Result<Self> {
        info!(
            "Creating audio pipeline: {}Hz → {}Hz → {}Hz",
            config.input_sample_rate, config.target_sample_rate, config.output_sample_rate
        );

        Ok(Self {
            config,
            input_resampler: Arc::new(Mutex::new(None)),
            output_resampler: Arc::new(Mutex::new(None)),
            opus_encoder: Arc::new(Mutex::new(None)),
            opus_decoder: Arc::new(Mutex::new(None)),
        })
    }

    /// Initialize the pipeline (create resamplers, codecs)
    pub async fn initialize(&self) -> anyhow::Result<()> {
        debug!("Initializing audio pipeline");

        // Create input resampler if needed
        if self.config.input_sample_rate != self.config.target_sample_rate {
            let resampler = Resampler::new(
                self.config.input_sample_rate,
                self.config.target_sample_rate,
                self.config.channels,
            )?;
            *self.input_resampler.lock().await = Some(resampler);
        }

        // Create output resampler if needed
        if self.config.output_sample_rate != self.config.target_sample_rate {
            let resampler = Resampler::new(
                self.config.target_sample_rate,
                self.config.output_sample_rate,
                self.config.channels,
            )?;
            *self.output_resampler.lock().await = Some(resampler);
        }

        // Create Opus encoder (stub)
        let encoder = OpusEncoder::new(self.config.target_sample_rate, self.config.channels)?;
        *self.opus_encoder.lock().await = Some(encoder);

        // Create Opus decoder (stub)
        let decoder = OpusDecoder::new(self.config.target_sample_rate, self.config.channels)?;
        *self.opus_decoder.lock().await = Some(decoder);

        info!("Audio pipeline initialized");
        Ok(())
    }

    /// Process input audio (microphone → Moshi)
    pub async fn process_input(&self, input: &[f32]) -> anyhow::Result<Vec<u8>> {
        // Step 1: Resample
        let resampled = if let Some(resampler) = self.input_resampler.lock().await.as_mut() {
            resampler.process(input)?
        } else {
            input.to_vec()
        };

        // Step 2: Normalize
        let normalized = normalize_audio(&resampled);

        // Step 3: Encode to Opus (stub)
        if let Some(encoder) = self.opus_encoder.lock().await.as_mut() {
            encoder.encode(&normalized)
        } else {
            anyhow::bail!("Opus encoder not initialized");
        }
    }

    /// Process output audio (Moshi → speaker)
    pub async fn process_output(&self, opus_data: &[u8]) -> anyhow::Result<Vec<f32>> {
        // Step 1: Decode from Opus (stub)
        let decoded = if let Some(decoder) = self.opus_decoder.lock().await.as_mut() {
            decoder.decode(opus_data)?
        } else {
            anyhow::bail!("Opus decoder not initialized");
        };

        // Step 2: Resample if needed
        let resampled = if let Some(resampler) = self.output_resampler.lock().await.as_mut() {
            resampler.process(&decoded)?
        } else {
            decoded
        };

        Ok(resampled)
    }

    /// Create an AudioFrame from raw samples
    pub fn create_frame(&self, samples: Vec<f32>, sample_rate: u32) -> AudioFrame {
        AudioFrame::new(samples, sample_rate)
    }

    /// Get configuration
    pub fn config(&self) -> &AudioConfig {
        &self.config
    }
}

/// Audio resampler (stub)
pub struct Resampler {
    from_rate: u32,
    to_rate: u32,
    channels: u16,
}

impl Resampler {
    /// Create a new resampler
    pub fn new(from_rate: u32, to_rate: u32, channels: u16) -> anyhow::Result<Self> {
        if from_rate == to_rate {
            anyhow::bail!("Source and target rates must be different");
        }

        info!("Creating resampler: {}Hz → {}Hz ({}ch)", from_rate, to_rate, channels);

        Ok(Self {
            from_rate,
            to_rate,
            channels,
        })
    }

    /// Resample audio using linear interpolation (placeholder)
    pub fn process(&mut self, input: &[f32]) -> anyhow::Result<Vec<f32>> {
        let ratio = self.to_rate as f64 / self.from_rate as f64;
        let output_len = (input.len() as f64 * ratio) as usize;
        let mut output = vec![0.0f32; output_len];

        for i in 0..output_len {
            let src_idx = i as f64 / ratio;
            let idx_floor = src_idx.floor() as usize;
            let idx_ceil = (idx_floor + 1).min(input.len() - 1);
            let frac = (src_idx - idx_floor as f64) as f32;

            output[i] = input[idx_floor] * (1.0 - frac) + input[idx_ceil] * frac;
        }

        Ok(output)
    }
}

/// Opus audio encoder (stub)
pub struct OpusEncoder {
    sample_rate: u32,
    channels: u16,
}

impl OpusEncoder {
    /// Create a new Opus encoder (stub)
    pub fn new(sample_rate: u32, channels: u16) -> anyhow::Result<Self> {
        debug!("Creating Opus encoder: {}Hz, {}ch", sample_rate, channels);
        Ok(Self {
            sample_rate,
            channels,
        })
    }

    /// Encode audio to Opus (stub)
    pub fn encode(&mut self, pcm: &[f32]) -> anyhow::Result<Vec<u8>> {
        // Placeholder: return size header + dummy data
        let mut output = vec![0u8; 4 + pcm.len() / 4];
        output[0..4].copy_from_slice(&(pcm.len() as u32).to_le_bytes());
        Ok(output)
    }
}

/// Opus audio decoder (stub)
pub struct OpusDecoder {
    sample_rate: u32,
    channels: u16,
}

impl OpusDecoder {
    /// Create a new Opus decoder (stub)
    pub fn new(sample_rate: u32, channels: u16) -> anyhow::Result<Self> {
        debug!("Creating Opus decoder: {}Hz, {}ch", sample_rate, channels);
        Ok(Self {
            sample_rate,
            channels,
        })
    }

    /// Decode Opus to audio (stub)
    pub fn decode(&mut self, opus_data: &[u8]) -> anyhow::Result<Vec<f32>> {
        if opus_data.len() < 4 {
            anyhow::bail!("Invalid Opus data");
        }

        let samples = u32::from_le_bytes([opus_data[0], opus_data[1], opus_data[2], opus_data[3]]) as usize;
        Ok(vec![0.0f32; samples])
    }
}

/// Normalize audio to [-1.0, 1.0] range
pub fn normalize_audio(samples: &[f32]) -> Vec<f32> {
    if samples.is_empty() {
        return Vec::new();
    }

    let peak = samples.iter().map(|s| s.abs()).fold(0.0f32, f32::max);

    if peak <= 0.0 || peak >= 1.0 {
        return samples.to_vec();
    }

    let gain = 1.0 / peak;
    samples.iter().map(|s| s * gain).collect()
}

/// Apply gain to audio
pub fn apply_gain(samples: &[f32], gain: f32) -> Vec<f32> {
    samples.iter().map(|s| (s * gain).clamp(-1.0, 1.0)).collect()
}

/// Convert i16 PCM to f32
pub fn i16_to_f32(samples: &[i16]) -> Vec<f32> {
    samples.iter().map(|s| *s as f32 / i16::MAX as f32).collect()
}

/// Convert f32 to i16 PCM
pub fn f32_to_i16(samples: &[f32]) -> Vec<i16> {
    samples.iter().map(|s| (s * i16::MAX as f32) as i16).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_audio_config_default() {
        let config = AudioConfig::default();
        assert_eq!(config.target_sample_rate, 24000);
        assert_eq!(config.channels, 1);
    }

    #[test]
    fn test_resampler_creation() {
        let resampler = Resampler::new(48000, 24000, 1);
        assert!(resampler.is_ok());

        let same = Resampler::new(24000, 24000, 1);
        assert!(same.is_err());
    }

    #[test]
    fn test_resampler_process() {
        let mut resampler = Resampler::new(48000, 24000, 1).unwrap();
        let input = vec![1.0; 480];
        let output = resampler.process(&input).unwrap();
        assert_eq!(output.len(), 240);
    }

    #[test]
    fn test_normalize_audio() {
        let normal = vec![0.5, -0.5, 0.25];
        let result = normalize_audio(&normal);
        assert!((result[0] - 1.0).abs() < 0.001);
        assert!((result[1] + 1.0).abs() < 0.001);

        let silence = vec![0.0; 10];
        let result = normalize_audio(&silence);
        assert_eq!(result.len(), 10);
    }

    #[test]
    fn test_apply_gain() {
        let samples = vec![0.5, -0.5, 0.25];
        let result = apply_gain(&samples, 2.0);
        assert!((result[0] - 1.0).abs() < 0.001);
        assert!((result[1] + 1.0).abs() < 0.001);

        let result = apply_gain(&samples, 10.0);
        assert!(result.iter().all(|s| s.abs() <= 1.0));
    }

    #[test]
    fn test_pcm_conversions() {
        let f32_samples = vec![0.0, 0.5, -0.5, 1.0, -1.0];
        let i16_samples = f32_to_i16(&f32_samples);
        let back_to_f32 = i16_to_f32(&i16_samples);

        for (orig, back) in f32_samples.iter().zip(back_to_f32.iter()) {
            assert!((orig - back).abs() < 0.001);
        }
    }

    #[tokio::test]
    async fn test_audio_pipeline() {
        let config = AudioConfig::default();
        let pipeline = AudioPipeline::new(config).unwrap();
        
        assert!(pipeline.initialize().await.is_ok());
        
        let input = vec![0.5; 100];
        let result = pipeline.process_input(&input).await;
        assert!(result.is_ok());
        
        let opus_data = vec![100, 0, 0, 0];
        let result = pipeline.process_output(&opus_data).await;
        assert!(result.is_ok());
        assert_eq!(result.unwrap().len(), 100);
    }
}
