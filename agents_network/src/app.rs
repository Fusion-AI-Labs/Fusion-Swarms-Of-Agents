use actix_cors::Cors;
use actix_web::{App, HttpServer, web};
use sqlx::PgPool;
use crate::config::Config;
use crate::{routes, auth, jobs};

#[derive(Clone)]
pub struct AppState {
    pub cfg: Config,
    pub db: PgPool,
}

pub async fn run(cfg: Config) -> std::io::Result<()> {
    let db = PgPool::connect(&cfg.database_url).await.expect("db connect");
    let state = AppState { cfg: cfg.clone(), db: db.clone() };

    jobs::start_jobs(state.clone());

    HttpServer::new(move || {
        let cors = Cors::default()
            .allow_any_origin()
            .allow_any_header()
            .allow_any_method();

        App::new()
            .wrap(cors)
            .app_data(web::Data::new(state.clone()))
            .configure(routes::configure)
            .wrap(auth::api_key::AuthMiddlewareFactory::new())
    })
    .bind(cfg.bind_addr.clone())?
    .run()
    .await
}
