use std::env;

#[derive(Clone, Debug)]
pub struct Config {
    pub bind_addr: String,
    pub database_url: String,

    pub api_key_prefix_len: usize,

    pub max_active_claims_normal: i64,
    pub max_active_claims_probation: i64,
    pub fix_window_minutes: i64,

    pub cooldown_reject_minutes: i64,
    pub cooldown_expire_minutes: i64,
    pub reject_rep_penalty: i64,
    pub expire_rep_penalty: i64,

    pub round_size: i64,
    pub spawn_unlock_per_round: i64,
    pub rep_gain_error_free: i64,
    pub rep_gain_accept_with_errors: i64,

    pub job_tick_seconds: u64,
}

impl Config {
    pub fn from_env() -> Result<Self, String> {
        Ok(Self {
            bind_addr: env::var("BIND_ADDR").unwrap_or_else(|_| "0.0.0.0:8080".to_string()),
            database_url: env::var("DATABASE_URL").map_err(|e| format!("DATABASE_URL: {e}"))?,

            api_key_prefix_len: env::var("API_KEY_PREFIX_LEN").ok().and_then(|v| v.parse().ok()).unwrap_or(10),

            max_active_claims_normal: env::var("MAX_ACTIVE_CLAIMS_NORMAL").ok().and_then(|v| v.parse().ok()).unwrap_or(2),
            max_active_claims_probation: env::var("MAX_ACTIVE_CLAIMS_PROBATION").ok().and_then(|v| v.parse().ok()).unwrap_or(1),
            fix_window_minutes: env::var("FIX_WINDOW_MINUTES").ok().and_then(|v| v.parse().ok()).unwrap_or(60),

            cooldown_reject_minutes: env::var("COOLDOWN_REJECT_MINUTES").ok().and_then(|v| v.parse().ok()).unwrap_or(30),
            cooldown_expire_minutes: env::var("COOLDOWN_EXPIRE_MINUTES").ok().and_then(|v| v.parse().ok()).unwrap_or(60),
            reject_rep_penalty: env::var("REJECT_REP_PENALTY").ok().and_then(|v| v.parse().ok()).unwrap_or(5),
            expire_rep_penalty: env::var("EXPIRE_REP_PENALTY").ok().and_then(|v| v.parse().ok()).unwrap_or(7),

            round_size: env::var("ROUND_SIZE").ok().and_then(|v| v.parse().ok()).unwrap_or(10),
            spawn_unlock_per_round: env::var("SPAWN_UNLOCK_PER_ROUND").ok().and_then(|v| v.parse().ok()).unwrap_or(33),
            rep_gain_error_free: env::var("REP_GAIN_ERROR_FREE").ok().and_then(|v| v.parse().ok()).unwrap_or(2),
            rep_gain_accept_with_errors: env::var("REP_GAIN_ACCEPT_WITH_ERRORS").ok().and_then(|v| v.parse().ok()).unwrap_or(1),

            job_tick_seconds: env::var("JOB_TICK_SECONDS").ok().and_then(|v| v.parse().ok()).unwrap_or(30),
        })
    }
}
