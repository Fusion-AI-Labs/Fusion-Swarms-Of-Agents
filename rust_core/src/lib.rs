//! Fusion Core - Low-latency Rust core for Fusion Swarms Of Agents
//!
//! This library provides:
//! - WebSocket server for real-time communication
//! - File operations (read, write, edit)
//! - Process management
//! - Message protocol handling

pub mod websocket;
pub mod file_ops;
pub mod process;
pub mod memory;
pub mod genui;
pub mod personaplex;
// pub mod extraction;  // Temporarily disabled - has syntax errors

#[cfg(feature = "python")]
pub mod python_bindings;

// Domain modules
pub mod creative;
pub mod healthcare;
pub mod education;
pub mod law;
pub mod psychological;
pub mod predictive;
pub mod scraping;

use serde::{Deserialize, Serialize};
use uuid::Uuid;
use chrono::{DateTime, Utc};

/// Message types for the WebSocket protocol
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum MessageType {
    Request,
    Response,
    Event,
}

/// Action types for requests
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Action {
    // File operations
    FileRead,
    FileWrite,
    FileEdit,
    ListDir,
    Glob,
    GrepFile,
    GrepContent,

    // Process operations
    Bash,
    SpawnProcess,
    KillProcess,
    ProcessStatus,

    // System
    Ping,
    Health,
}

/// Standard message format for WebSocket communication
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Message {
    #[serde(rename = "type")]
    pub msg_type: MessageType,
    pub id: String,
    pub action: Action,
    pub payload: serde_json::Value,
    pub timestamp: DateTime<Utc>,
}

impl Message {
    /// Create a new request message
    pub fn new_request(action: Action, payload: serde_json::Value) -> Self {
        Self {
            msg_type: MessageType::Request,
            id: Uuid::new_v4().to_string(),
            action,
            payload,
            timestamp: Utc::now(),
        }
    }

    /// Create a response message
    pub fn new_response(request_id: &str, action: Action, payload: serde_json::Value) -> Self {
        Self {
            msg_type: MessageType::Response,
            id: request_id.to_string(),
            action,
            payload,
            timestamp: Utc::now(),
        }
    }

    /// Create an event message
    pub fn new_event(action: Action, payload: serde_json::Value) -> Self {
        Self {
            msg_type: MessageType::Event,
            id: Uuid::new_v4().to_string(),
            action,
            payload,
            timestamp: Utc::now(),
        }
    }
}

/// Result type for operations
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OperationResult {
    pub success: bool,
    pub data: Option<serde_json::Value>,
    pub error: Option<String>,
}

impl OperationResult {
    pub fn success(data: serde_json::Value) -> Self {
        Self {
            success: true,
            data: Some(data),
            error: None,
        }
    }

    pub fn error(msg: impl Into<String>) -> Self {
        Self {
            success: false,
            data: None,
            error: Some(msg.into()),
        }
    }
}

/// Configuration for the Fusion Core
#[derive(Debug, Clone)]
pub struct Config {
    pub websocket_port: u16,
    pub host: String,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            websocket_port: 5679,
            host: "127.0.0.1".to_string(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_message_creation() {
        let msg = Message::new_request(
            Action::Ping,
            serde_json::json!({"test": true}),
        );
        assert!(matches!(msg.msg_type, MessageType::Request));
        assert!(matches!(msg.action, Action::Ping));
    }

    #[test]
    fn test_operation_result() {
        let success = OperationResult::success(serde_json::json!({"status": "ok"}));
        assert!(success.success);

        let error = OperationResult::error("test error");
        assert!(!error.success);
        assert_eq!(error.error, Some("test error".to_string()));
    }
}
