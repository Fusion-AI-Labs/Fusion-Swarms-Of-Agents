//! WebSocket Server Implementation
//!
//! Handles WebSocket connections and message routing.

use crate::{Action, Config, Message, OperationResult, file_ops, process};
use futures_util::{SinkExt, StreamExt};
use serde_json::json;
use std::sync::Arc;
use tokio::sync::Mutex;
use tracing::{error, info, warn};
use warp::ws::{WebSocket, Ws};
use warp::Filter;

/// Run the WebSocket server
pub async fn run(config: Config) -> Result<(), Box<dyn std::error::Error>> {
    let addr = format!("{}:{}", config.host, config.websocket_port);

    // WebSocket route
    let ws_route = warp::path::end()
        .and(warp::ws())
        .map(|ws: Ws| {
            ws.on_upgrade(handle_connection)
        });

    // Health check route
    let health_route = warp::path("health")
        .and(warp::get())
        .map(|| {
            warp::reply::json(&json!({
                "status": "ok",
                "service": "fusion_core",
                "version": "0.1.0"
            }))
        });

    let routes = ws_route.or(health_route);

    info!("Starting WebSocket server on {}", addr);

    warp::serve(routes)
        .run(addr.parse::<std::net::SocketAddr>()?)
        .await;

    Ok(())
}

/// Handle a WebSocket connection
async fn handle_connection(ws: WebSocket) {
    let client_id = uuid::Uuid::new_v4().to_string();
    info!("Client connected: {}", &client_id[..8]);

    let (tx, mut rx) = ws.split();
    let tx = Arc::new(Mutex::new(tx));

    // Send welcome message
    let welcome = Message::new_event(
        Action::Health,
        json!({
            "status": "connected",
            "client_id": client_id,
            "version": "0.1.0"
        }),
    );

    if let Ok(msg_str) = serde_json::to_string(&welcome) {
        let tx_clone = tx.clone();
        let mut tx_lock = tx_clone.lock().await;
        if let Err(e) = tx_lock.send(warp::ws::Message::text(msg_str)).await {
            error!("Failed to send welcome: {}", e);
            return;
        }
    }

    // Handle incoming messages
    while let Some(result) = rx.next().await {
        match result {
            Ok(msg) => {
                if msg.is_text() {
                    if let Ok(text) = msg.to_str() {
                        let response = handle_message(text).await;
                        let tx_clone = tx.clone();
                        let mut tx_lock = tx_clone.lock().await;
                        if let Err(e) = tx_lock.send(warp::ws::Message::text(response)).await {
                            error!("Failed to send response: {}", e);
                            break;
                        }
                    }
                } else if msg.is_close() {
                    info!("Client disconnected: {}", &client_id[..8]);
                    break;
                }
            }
            Err(e) => {
                error!("WebSocket error: {}", e);
                break;
            }
        }
    }

    info!("Connection closed: {}", &client_id[..8]);
}

/// Handle an incoming message and return a response
async fn handle_message(text: &str) -> String {
    // Parse the incoming message
    let message: Result<Message, _> = serde_json::from_str(text);

    match message {
        Ok(msg) => {
            let result = match msg.action {
                // File operations
                Action::FileRead => file_ops::read::execute(&msg.payload).await,
                Action::FileWrite => file_ops::write::execute(&msg.payload).await,
                Action::FileEdit => file_ops::edit::execute(&msg.payload).await,
                Action::ListDir => file_ops::read::list_dir(&msg.payload).await,
                Action::Glob => file_ops::read::glob_files(&msg.payload).await,
                Action::GrepFile => file_ops::read::grep_files(&msg.payload).await,
                Action::GrepContent => file_ops::read::grep_content(&msg.payload).await,

                // Process operations
                Action::Bash => process::manager::bash(&msg.payload).await,
                Action::SpawnProcess => process::manager::spawn(&msg.payload).await,
                Action::KillProcess => process::manager::kill(&msg.payload).await,
                Action::ProcessStatus => process::manager::status(&msg.payload).await,

                // System
                Action::Ping => OperationResult::success(json!({"pong": true})),
                Action::Health => OperationResult::success(json!({
                    "status": "ok",
                    "version": "0.1.0"
                })),
            };

            // Create response message
            let response = Message::new_response(
                &msg.id,
                msg.action,
                serde_json::to_value(&result).unwrap_or(json!({"error": "serialization failed"})),
            );

            serde_json::to_string(&response).unwrap_or_else(|_| {
                r#"{"error": "failed to serialize response"}"#.to_string()
            })
        }
        Err(e) => {
            warn!("Failed to parse message: {}", e);
            let error_response = OperationResult::error(format!("Invalid message: {}", e));
            serde_json::to_string(&error_response).unwrap_or_else(|_| {
                r#"{"success": false, "error": "parse error"}"#.to_string()
            })
        }
    }
}
