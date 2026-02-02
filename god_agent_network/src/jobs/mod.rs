pub mod expiry;
pub mod fix_window;
pub mod auto_verify;

use crate::app::AppState;

pub fn start_jobs(state: AppState) {
    let tick = state.cfg.job_tick_seconds;
    tokio::spawn(async move {
        loop {
            let _ = expiry::run_once(&state).await;
            let _ = fix_window::run_once(&state).await;
            let _ = auto_verify::run_once(&state).await;
            tokio::time::sleep(std::time::Duration::from_secs(tick)).await;
        }
    });
}
