//! Fusion Core - WebSocket Server Entry Point
//!
//! This binary starts the WebSocket server for low-latency communication
//! with the Python orchestration layer.

use fusion_core::{Config, websocket, memory, genui};
use tracing::{info, Level};
use tracing_subscriber::FmtSubscriber;
use std::env;
use std::sync::Arc;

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
    info!("Version: 0.2.0 — with Unlimited Memory + GenUI");
    info!("WebSocket: ws://{}:{}/", config.host, config.websocket_port);

    // Initialize the Unlimited Memory system
    let mem_config = memory::MemoryConfig {
        api_port: env::var("MEMORY_API_PORT")
            .ok()
            .and_then(|p| p.parse().ok())
            .unwrap_or(37778),
        ..Default::default()
    };
    let mem_system = Arc::new(memory::MemorySystem::new(mem_config));

    info!(
        db = %mem_system.config.db_path.display(),
        port = mem_system.config.api_port,
        "Unlimited Memory system initialized"
    );

    // Start Memory API in background
    let mem_sys_clone = Arc::clone(&mem_system);
    tokio::spawn(async move {
        if let Err(e) = memory::api::start_api(mem_sys_clone).await {
            tracing::error!("Memory API failed: {}", e);
        }
    });

    // Start GenUI API on a separate port
    let genui_port: u16 = env::var("GENUI_API_PORT")
        .ok()
        .and_then(|p| p.parse().ok())
        .unwrap_or(37779);
    info!(port = genui_port, "GenUI API starting");
    tokio::spawn(async move {
        genui::api::start_genui_api(genui_port).await;
    });

    // Start WebSocket server (main blocking task)
    websocket::server::run(config).await?;

    Ok(())
}
