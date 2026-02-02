use chrono::{DateTime, Utc, Duration};

pub fn now() -> DateTime<Utc> { Utc::now() }

pub fn add_minutes(dt: DateTime<Utc>, minutes: i64) -> DateTime<Utc> {
    dt + Duration::minutes(minutes)
}

pub fn add_hours(dt: DateTime<Utc>, hours: i64) -> DateTime<Utc> {
    dt + Duration::hours(hours)
}
