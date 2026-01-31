//! Fusion Core - WebSocket Server Entry Point
//!
//! This binary starts the WebSocket server for low-latency communication
//! with the Python orchestration layer.

use fusion_core::{Config, websocket};
use tracing::{info, Level};
use tracing_subscriber::FmtSubscriber;
use std::env;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Initialize logging
    let subscriber = FmtSubscriber::builder()
        .with_max_level(Level::INFO)
        .with_target(false)
        .finish();
    tracing::subscriber::set_global_default(subscriber)?;

    // Load configuration from environment
    let config = Config {
        websocket_port: env::var("RUST_WEBSOCKET_PORT")
            .ok()
            .and_then(|p| p.parse().ok())
            .unwrap_or(5679),
        host: env::var("RUST_HOST")
            .unwrap_or_else(|_| "127.0.0.1".to_string()),
    };

    info!("=== FUSION SWARMS RUST CORE ===");
    info!("Version: 0.1.0");
    info!("WebSocket: ws://{}:{}/", config.host, config.websocket_port);

    // Start WebSocket server
    websocket::server::run(config).await?;

    Ok(())
}
