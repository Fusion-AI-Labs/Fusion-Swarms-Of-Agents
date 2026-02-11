use sqlx::PgPool;

pub type DbPool = PgPool;

pub mod models;
pub mod queries;
