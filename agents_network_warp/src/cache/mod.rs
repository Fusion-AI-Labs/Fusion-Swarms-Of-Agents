//! Redis caching module for optimization results with metrics

pub mod metrics;

use metrics::AtomicCacheMetrics;
use redis::AsyncCommands;
use serde::{de::DeserializeOwned, Serialize};
use std::sync::Arc;

pub struct Cache {
    client: redis::Client,
    metrics: Arc<AtomicCacheMetrics>,
}

impl Cache {
    pub async fn new(redis_url: &str) -> anyhow::Result<Self> {
        let client = redis::Client::open(redis_url)?;
        Ok(Self {
            client,
            metrics: Arc::new(AtomicCacheMetrics::new()),
        })
    }

    pub fn metrics(&self) -> Arc<AtomicCacheMetrics> {
        Arc::clone(&self.metrics)
    }

    pub async fn get<T: DeserializeOwned>(&self, key: &str) -> anyhow::Result<Option<T>> {
        let mut conn = self.client.get_multiplexed_async_connection().await?;
        let data: Option<String> = conn.get(key).await?;
        
        match data {
            Some(json_str) => {
                match serde_json::from_str(&json_str) {
                    Ok(value) => {
                        self.metrics.record_hit();
                        Ok(Some(value))
                    }
                    Err(e) => {
                        self.metrics.record_error();
                        Err(e.into())
                    }
                }
            }
            None => {
                self.metrics.record_miss();
                Ok(None)
            }
        }
    }

    pub async fn set<T: Serialize>(&self, key: &str, value: &T, ttl_secs: u64) -> anyhow::Result<()> {
        let mut conn = self.client.get_multiplexed_async_connection().await?;
        let json_str = serde_json::to_string(value)?;
        conn.set_ex::<_, _, ()>(key, json_str, ttl_secs).await?;
        self.metrics.record_set();
        Ok(())
    }

    pub async fn delete(&self, key: &str) -> anyhow::Result<()> {
        let mut conn = self.client.get_multiplexed_async_connection().await?;
        conn.del::<_, ()>(key).await?;
        self.metrics.record_delete();
        Ok(())
    }

    /// Generate cache key for agent-task optimization
    pub fn optimization_key(partition_id: i32, agent_count: usize, task_count: usize) -> String {
        format!("quantum:optimization:p{}:a{}:t{}", partition_id, agent_count, task_count)
    }
}
