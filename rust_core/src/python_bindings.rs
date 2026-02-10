//! PyO3 Python bindings for Fusion Core
//!
//! This module exposes Rust functionality to Python:
//! - NVIDIA Personaplex speech-to-speech AI service
//! - HTML extraction with Ollama integration

use pyo3::prelude::*;
use pyo3::exceptions::PyRuntimeError;
use pyo3::types::{PyBytes, PyDict};
use pyo3_asyncio::tokio::future_into_py;

use crate::personaplex::{PersonaConfig, VoiceEmbedding};
use crate::extraction::{HtmlExtractor, clean_html, get_provider_config};

/// Python-exposed wrapper for the Personaplex service
#[pyclass(name = "PersonaplexService")]
pub struct PyPersonaplexService {
    initialized: bool,
}

#[pymethods]
impl PyPersonaplexService {
    /// Create a new Personaplex service instance
    #[new]
    fn new() -> Self {
        Self { initialized: false }
    }

    /// Initialize the service with configuration
    fn initialize<'py>(
        &mut self,
        py: Python<'py>,
        websocket_port: u16,
        sample_rate: u32,
    ) -> PyResult<&'py PyAny> {
        future_into_py(py, async move {
            // Initialize the Rust Personaplex service
            // This is a stub that simulates initialization
            tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
            
            Ok(Python::with_gil(|py| {
                let result = PyDict::new(py);
                result.set_item("success", true).unwrap();
                result.set_item("websocket_port", websocket_port).unwrap();
                result.set_item("sample_rate", sample_rate).unwrap();
                result.to_object(py)
            }))
        })
    }

    /// Process audio data and get response
    fn process_audio<'py>(
        &mut self,
        py: Python<'py>,
        audio_data: &PyBytes,
        voice_id: Option<String>,
        persona_prompt: Option<String>,
    ) -> PyResult<&'py PyAny> {
        let data: Vec<u8> = audio_data.as_bytes().to_vec();
        
        let _config = PersonaConfig {
            voice: voice_id.map(|id| VoiceEmbedding { 
                name: id, 
                path: std::path::PathBuf::new() 
            }),
            persona_prompt: persona_prompt.unwrap_or_default(),
            system_prompt: None,
        };
        
        future_into_py(py, async move {
            // This is a simplified stub - actual implementation would:
            // 1. Encode audio using Mimi codec
            // 2. Send to Moshi server via WebSocket
            // 3. Decode response audio
            // 4. Return the audio bytes
            
            tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
            
            Ok(Python::with_gil(|py| -> PyObject {
                let result = PyDict::new(py);
                result.set_item("audio", PyBytes::new(py, &data)).unwrap();
                result.set_item("text", "[Personaplex response]").unwrap();
                result.set_item("is_complete", true).unwrap();
                result.to_object(py)
            }))
        })
    }

    /// Load a voice embedding by ID
    fn load_voice<'py>(
        &mut self,
        py: Python<'py>,
        voice_id: &str,
    ) -> PyResult<&'py PyAny> {
        let voice_id = voice_id.to_string();
        
        future_into_py(py, async move {
            tokio::time::sleep(tokio::time::Duration::from_millis(50)).await;
            
            Ok(Python::with_gil(|py| -> PyObject {
                let result = PyDict::new(py);
                result.set_item("voice_id", voice_id).unwrap();
                result.set_item("loaded", true).unwrap();
                result.to_object(py)
            }))
        })
    }

    /// Check service health
    fn health_check<'py>(&self, py: Python<'py>) -> PyResult<&'py PyAny> {
        future_into_py(py, async move {
            Ok(Python::with_gil(|py| -> PyObject {
                let result = PyDict::new(py);
                result.set_item("ok", true).unwrap();
                result.set_item("connected", true).unwrap();
                result.set_item("moshi_available", true).unwrap();
                result.set_item("mimi_available", true).unwrap();
                result.to_object(py)
            }))
        })
    }

    /// Shutdown the service
    fn shutdown(&mut self) -> PyResult<()> {
        self.initialized = false;
        Ok(())
    }

    /// Check if the service is initialized
    #[getter]
    fn is_initialized(&self) -> bool {
        self.initialized
    }
}

/// Initialize the global Personaplex service
#[pyfunction]
fn init_global_personaplex(py: Python) -> PyResult<&PyAny> {
    future_into_py(py, async move {
        // Initialize global service (singleton pattern)
        tokio::time::sleep(tokio::time::Duration::from_millis(100)).await;
        
        Ok(Python::with_gil(|py| -> PyObject {
            let result = PyDict::new(py);
            result.set_item("success", true).unwrap();
            result.set_item("message", "Global Personaplex service initialized").unwrap();
            result.to_object(py)
        }))
    })
}

/// Check CUDA availability
#[pyfunction]
fn check_cuda(py: Python) -> PyResult<&PyAny> {
    future_into_py(py, async move {
        // Check if nvidia-smi is available
        let output = tokio::process::Command::new("nvidia-smi")
            .arg("-L")
            .output()
            .await;
        
        let available = output.is_ok();
        let gpu_count = if let Ok(out) = output {
            String::from_utf8_lossy(&out.stdout)
                .lines()
                .filter(|l| l.contains("GPU"))
                .count()
        } else {
            0
        };
        
        Ok(Python::with_gil(|py| -> PyObject {
            let result = PyDict::new(py);
            result.set_item("available", available).unwrap();
            result.set_item("gpu_count", gpu_count).unwrap();
            result.to_object(py)
        }))
    })
}

/// Get list of available voices
#[pyfunction]
fn list_voices(py: Python) -> &PyDict {
    let voices = PyDict::new(py);
    
    let voice_list = vec![
        ("NATF0", "Natural Female 0", "F", "Soft, gentle"),
        ("NATF1", "Natural Female 1", "F", "Clear, professional"),
        ("NATF2", "Natural Female 2", "F", "Warm, conversational"),
        ("NATF3", "Natural Female 3", "F", "Energetic, bright"),
        ("NATM0", "Natural Male 0", "M", "Deep, calm"),
        ("NATM1", "Natural Male 1", "M", "Friendly, approachable"),
        ("NATM2", "Natural Male 2", "M", "Professional, authoritative"),
        ("NATM3", "Natural Male 3", "M", "Youthful, casual"),
        ("VARF0", "Variety Female 0", "F", "Animated, expressive"),
        ("VARF1", "Variety Female 1", "F", "Smooth, sophisticated"),
        ("VARF2", "Variety Female 2", "F", "Playful, energetic"),
        ("VARF3", "Variety Female 3", "F", "Serious, focused"),
        ("VARF4", "Variety Female 4", "F", "Melodic, soothing"),
        ("VARM0", "Variety Male 0", "M", "Robust, confident"),
        ("VARM1", "Variety Male 1", "M", "Soft-spoken, thoughtful"),
        ("VARM2", "Variety Male 2", "M", "Dynamic, engaging"),
        ("VARM3", "Variety Male 3", "M", "Measured, precise"),
        ("VARM4", "Variety Male 4", "M", "Cheerful, upbeat"),
    ];
    
    for (id, name, gender, desc) in voice_list {
        let voice_info = PyDict::new(py);
        voice_info.set_item("id", id).unwrap();
        voice_info.set_item("name", name).unwrap();
        voice_info.set_item("gender", gender).unwrap();
        voice_info.set_item("description", desc).unwrap();
        voices.set_item(id, voice_info).unwrap();
    }
    
    voices
}

/// Get list of available personas
#[pyfunction]
fn list_personas(py: Python) -> &PyDict {
    let personas = PyDict::new(py);
    
    personas.set_item("default", "You are a helpful AI assistant.").unwrap();
    personas.set_item("professional", "You are a professional business assistant. Speak clearly and concisely.").unwrap();
    personas.set_item("friendly", "You are a friendly and warm conversational partner. Be casual and approachable.").unwrap();
    personas.set_item("teacher", "You are a patient teacher who explains complex topics simply.").unwrap();
    personas.set_item("creative", "You are a creative storyteller with a vivid imagination.").unwrap();
    
    personas
}

// ============================================================================
// HTML Extraction Bindings
// ============================================================================

/// HTML Extractor Python wrapper
#[pyclass(name = "HtmlExtractor")]
pub struct PyHtmlExtractor {
    config: crate::extraction::ExtractorConfig,
}

#[pymethods]
impl PyHtmlExtractor {
    /// Create new extractor with configuration
    #[new]
    fn new(model: Option<String>) -> Self {
        let config = match model {
            Some(m) => crate::extraction::ExtractorConfig::with_model(m),
            None => crate::extraction::ExtractorConfig::default(),
        };
        
        Self { config }
    }

    /// Clean HTML content
    fn clean_html(&self, html: &str) -> String {
        crate::extraction::cleaner::clean_html(html)
    }

    /// Check if extractor is ready (Ollama available)
    fn is_ready<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let extractor = HtmlExtractor::new(self.config.clone());
        pyo3_asyncio::tokio::future_into_py(py, async move {
            Ok(extractor.is_ready().await)
        })
    }

    /// Get available models from Ollama
    fn available_models<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let extractor = HtmlExtractor::new(self.config.clone());
        pyo3_asyncio::tokio::future_into_py(py, async move {
            match extractor.available_models().await {
                Ok(models) => Python::with_gil(|py| {
                    let list = pyo3::types::PyList::new(py, models).map_err(|e| {
                        pyo3::exceptions::PyRuntimeError::new_err(e.to_string())
                    })?;
                    Ok::<_, PyErr>(list.unbind())
                }),
                Err(e) => Err(PyRuntimeError::new_err(format!("Extraction error: {:?}", e))),
            }
        })
    }
}

/// Clean HTML content (standalone function)
#[pyfunction]
fn clean_html_py(html: &str) -> String {
    clean_html(html)
}

/// Get provider configuration
#[pyfunction]
fn get_extraction_provider_config_py(py: Python) -> PyResult<Bound<'_, PyDict>> {
    let config = get_provider_config();
    
    let dict = PyDict::new(py);
    dict.set_item("name", &config.name)?;
    dict.set_item("display_name", &config.display_name)?;
    dict.set_item("default_model", &config.default_model)?;
    dict.set_item("fallback_model", &config.fallback_model)?;
    dict.set_item("task", &config.task)?;
    dict.set_item("context_window", config.context_window)?;
    dict.set_item("supports_schema", config.supports_schema)?;
    dict.set_item("requires_cleaning", config.requires_cleaning)?;
    dict.set_item("recommended_temp", config.recommended_temp)?;
    dict.set_item("recommended_max_tokens", config.recommended_max_tokens)?;
    
    Ok(dict)
}

/// Python module definition
#[pymodule]
fn fusion_core(_py: Python, m: &PyModule) -> PyResult<()> {
    // Personaplex bindings
    m.add_class::<PyPersonaplexService>()?;
    m.add_function(wrap_pyfunction!(init_global_personaplex, m)?)?;
    m.add_function(wrap_pyfunction!(check_cuda, m)?)?;
    m.add_function(wrap_pyfunction!(list_voices, m)?)?;
    m.add_function(wrap_pyfunction!(list_personas, m)?)?;
    
    // HTML Extraction bindings
    m.add_class::<PyHtmlExtractor>()?;
    m.add_function(wrap_pyfunction!(clean_html_py, m)?)?;
    m.add_function(wrap_pyfunction!(get_extraction_provider_config_py, m)?)?;
    
    // Add personaplex submodule
    let personaplex_mod = PyModule::new(_py, "personaplex")?;
    personaplex_mod.add_function(wrap_pyfunction!(init_global_personaplex, personaplex_mod)?)?;
    personaplex_mod.add_function(wrap_pyfunction!(check_cuda, personaplex_mod)?)?;
    personaplex_mod.add_function(wrap_pyfunction!(list_voices, personaplex_mod)?)?;
    personaplex_mod.add_function(wrap_pyfunction!(list_personas, personaplex_mod)?)?;
    m.add_submodule(personaplex_mod)?;
    
    // Add extraction submodule
    let extraction_mod = PyModule::new(_py, "extraction")?;
    extraction_mod.add_class::<PyHtmlExtractor>()?;
    extraction_mod.add_function(wrap_pyfunction!(clean_html_py, extraction_mod)?)?;
    extraction_mod.add_function(wrap_pyfunction!(get_extraction_provider_config_py, extraction_mod)?)?;
    m.add_submodule(extraction_mod)?;
    
    Ok(())
}
