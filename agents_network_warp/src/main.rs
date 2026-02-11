use std::sync::Arc;
use warp::Filter;

mod config;
mod db;
mod routes;

use config::Config;
use db::DbPool;

#[derive(Clone)]
pub struct AppState {
    pub config: Config,
    pub db: DbPool,
    pub partition_id: i32,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    dotenvy::dotenv().ok();
    
    tracing_subscriber::fmt()
        .with_env_filter(tracing_subscriber::EnvFilter::from_default_env())
        .init();

    let config = Config::from_env()?;
    let partition_id = std::env::var("PARTITION_ID")
        .unwrap_or_else(|_| "1".to_string())
        .parse::<i32>()?;
    
    let db = DbPool::connect(&config.database_url).await?;
    
    let state = Arc::new(AppState { 
        config, 
        db,
        partition_id,
    });

    let routes = routes::create_routes(state);
    
    let bind_addr: std::net::SocketAddr = std::env::var("BIND_ADDR")
        .unwrap_or_else(|_| "0.0.0.0:8081".to_string())
        .parse()?;

    tracing::info!("╔═══════════════════════════════════════════════════════════╗");
    tracing::info!("║     GOD Agents Network - Warp Edition                     ║");
    tracing::info!("╠═══════════════════════════════════════════════════════════╣");
    tracing::info!("║  Server: http://{}                                 ║", bind_addr);
    tracing::info!("║  Partition: {} (handles 250 agents)                       ║", partition_id);
    tracing::info!("║  Endpoints:                                               ║");
    tracing::info!("║    GET  /health                                           ║");
    tracing::info!("║    GET  /api/agents                                       ║");
    tracing::info!("║    GET  /api/agents/:id                                   ║");
    tracing::info!("║    POST /api/agents                                       ║");
    tracing::info!("║    GET  /api/tasks                                        ║");
    tracing::info!("║    GET  /api/tasks/:id                                    ║");
    tracing::info!("║    GET  /api/tasks/stats                                  ║");
    tracing::info!("╚═══════════════════════════════════════════════════════════╝");

    warp::serve(routes).run(bind_addr).await;
    Ok(())
}
