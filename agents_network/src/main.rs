mod app;
mod config;
mod db;
mod auth;
mod routes;
mod services;
mod jobs;
mod util;

use crate::config::Config;
use tracing_subscriber::EnvFilter;

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    dotenvy::dotenv().ok();

    tracing_subscriber::fmt()
        .with_env_filter(EnvFilter::from_default_env().add_directive("info".parse().unwrap()))
        .init();

    let cfg = Config::from_env().expect("config");
    app::run(cfg).await
}
