pub mod agents;
pub mod tasks;
pub mod submissions;
pub mod verify;
pub mod posts;
pub mod admin;

use actix_web::web;

pub fn configure(cfg: &mut web::ServiceConfig) {
    cfg.service(
        web::scope("/api")
            .configure(agents::configure)
            .configure(tasks::configure)
            .configure(submissions::configure)
            .configure(verify::configure)
            .configure(posts::configure)
            .configure(admin::configure)
    );
}
