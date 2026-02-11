//! Predictive Workload Optimization
//!
//! Uses historical patterns to predict future workloads and
//! pre-optimize parameters for expected conditions.

use chrono::{DateTime, Utc, Datelike, Timelike};
use serde::{Deserialize, Serialize};
use sqlx::PgPool;
use std::collections::HashMap;

/// Workload pattern for a specific time window
#[derive(Debug, Clone, Serialize, Deserialize, sqlx::FromRow)]
pub struct WorkloadPattern {
    pub hour_of_day: i32,
    pub day_of_week: i32,
    pub avg_agent_queries: f64,
    pub avg_task_count: f64,
    pub avg_optimization_requests: f64,
    pub recommended_temp: f64,
    pub recommended_iterations: i32,
    pub recommended_parallelism: i32,
    pub prediction_accuracy: Option<f64>,
    pub samples_count: i32,
    pub last_updated: DateTime<Utc>,
}

/// Predicted workload for upcoming period
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PredictedWorkload {
    pub timestamp: DateTime<Utc>,
    pub hour_of_day: i32,
    pub day_of_week: i32,
    pub predicted_agent_queries: f64,
    pub predicted_task_count: f64,
    pub predicted_optimizations: f64,
    pub confidence: f64,
    pub recommended_params: RecommendedParams,
}

/// Recommended optimization parameters
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RecommendedParams {
    pub temperature: f64,
    pub iterations: usize,
    pub parallel_instances: usize,
    pub cache_ttl_seconds: u64,
    pub precompute_scenarios: Vec<usize>,
}

/// Predictive optimizer
pub struct PredictiveOptimizer {
    pool: PgPool,
}

impl PredictiveOptimizer {
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }

    /// Get current workload pattern from database
    pub async fn get_current_pattern(&self) -> anyhow::Result<WorkloadPattern> {
        let now = Utc::now();
        let hour = now.hour() as i32;
        let day = now.weekday().num_days_from_monday() as i32;

        let pattern = sqlx::query_as::<_, WorkloadPattern>(
            "SELECT hour_of_day, day_of_week, avg_agent_queries, avg_task_count,
                    avg_optimization_requests, recommended_temp, recommended_iterations,
                    recommended_parallelism, prediction_accuracy, samples_count, last_updated
             FROM workload_patterns
             WHERE hour_of_day = $1 AND day_of_week = $2"
        )
        .bind(hour)
        .bind(day)
        .fetch_one(&self.pool)
        .await?;

        Ok(pattern)
    }

    /// Predict workload for the next hour
    pub async fn predict_next_hour(&self) -> anyhow::Result<PredictedWorkload> {
        let pattern = self.get_current_pattern().await?;
        let next_hour = Utc::now() + chrono::Duration::hours(1);
        
        // Simple prediction based on current pattern
        // In production, this would use ML models
        let confidence = if pattern.samples_count > 10 {
            pattern.prediction_accuracy.unwrap_or(0.5)
        } else {
            0.3 // Low confidence with few samples
        };

        let params = self.calculate_optimal_params(&pattern);

        Ok(PredictedWorkload {
            timestamp: next_hour,
            hour_of_day: next_hour.hour() as i32,
            day_of_week: next_hour.weekday().num_days_from_monday() as i32,
            predicted_agent_queries: pattern.avg_agent_queries * 1.1, // Slight growth
            predicted_task_count: pattern.avg_task_count * 1.05,
            predicted_optimizations: pattern.avg_optimization_requests * 1.1,
            confidence,
            recommended_params: params,
        })
    }

    /// Calculate optimal parameters based on workload pattern
    fn calculate_optimal_params(&self, pattern: &WorkloadPattern) -> RecommendedParams {
        let load_factor = (pattern.avg_agent_queries + pattern.avg_task_count as f64) / 1000.0;
        
        // Higher load = more iterations for better quality
        let iterations = (500.0 + load_factor * 1500.0).min(5000.0) as usize;
        
        // Higher load = lower temperature for faster convergence
        let temperature = (1.5 - load_factor * 0.5).max(0.5);
        
        // Parallel instances based on expected workload
        let parallelism = (4.0 + load_factor * 12.0).min(32.0) as usize;
        
        // Cache TTL based on workload volatility
        let cache_ttl = if pattern.samples_count < 5 {
            60 // Short TTL for uncertain patterns
        } else {
            300 // Standard 5-minute TTL
        };

        // Precompute scenarios based on typical request patterns
        let precompute = if load_factor > 0.5 {
            vec![5, 10, 20, 50, 100] // Heavy load: more scenarios
        } else {
            vec![5, 10, 20] // Light load: fewer scenarios
        };

        RecommendedParams {
            temperature,
            iterations,
            parallel_instances: parallelism,
            cache_ttl_seconds: cache_ttl as u64,
            precompute_scenarios: precompute,
        }
    }

    /// Update workload pattern with new observation
    pub async fn update_pattern(
        &self,
        agent_queries: i32,
        task_count: i32,
        optimization_requests: i32,
    ) -> anyhow::Result<()> {
        let now = Utc::now();
        let hour = now.hour() as i32;
        let day = now.weekday().num_days_from_monday() as i32;

        // Use exponential moving average for updates
        sqlx::query(
            "INSERT INTO workload_patterns 
             (hour_of_day, day_of_week, avg_agent_queries, avg_task_count, 
              avg_optimization_requests, samples_count, last_updated)
             VALUES ($1, $2, $3, $4, $5, 1, NOW())
             ON CONFLICT (hour_of_day, day_of_week) DO UPDATE SET
             avg_agent_queries = (workload_patterns.avg_agent_queries * workload_patterns.samples_count + EXCLUDED.avg_agent_queries) 
                                  / (workload_patterns.samples_count + 1),
             avg_task_count = (workload_patterns.avg_task_count * workload_patterns.samples_count + EXCLUDED.avg_task_count) 
                             / (workload_patterns.samples_count + 1),
             avg_optimization_requests = (workload_patterns.avg_optimization_requests * workload_patterns.samples_count + EXCLUDED.avg_optimization_requests) 
                                        / (workload_patterns.samples_count + 1),
             samples_count = workload_patterns.samples_count + 1,
             last_updated = NOW()"
        )
        .bind(hour)
        .bind(day)
        .bind(agent_queries as f64)
        .bind(task_count as f64)
        .bind(optimization_requests as f64)
        .execute(&self.pool)
        .await?;

        Ok(())
    }

    /// Get hourly forecast for the next 24 hours
    pub async fn get_daily_forecast(&self) -> anyhow::Result<Vec<PredictedWorkload>> {
        let mut forecast = Vec::with_capacity(24);
        let now = Utc::now();

        for hour_offset in 0..24 {
            let target_time = now + chrono::Duration::hours(hour_offset);
            let hour = target_time.hour() as i32;
            let day = target_time.weekday().num_days_from_monday() as i32;

            let pattern = sqlx::query_as::<_, WorkloadPattern>(
                "SELECT hour_of_day, day_of_week, avg_agent_queries, avg_task_count,
                        avg_optimization_requests, recommended_temp, recommended_iterations,
                        recommended_parallelism, prediction_accuracy, samples_count, last_updated
                 FROM workload_patterns
                 WHERE hour_of_day = $1 AND day_of_week = $2"
            )
            .bind(hour)
            .bind(day)
            .fetch_optional(&self.pool)
            .await?;

            if let Some(p) = pattern {
                let confidence = if p.samples_count > 20 {
                    0.9
                } else if p.samples_count > 5 {
                    0.7
                } else {
                    0.4
                };

                forecast.push(PredictedWorkload {
                    timestamp: target_time,
                    hour_of_day: hour,
                    day_of_week: day,
                    predicted_agent_queries: p.avg_agent_queries,
                    predicted_task_count: p.avg_task_count,
                    predicted_optimizations: p.avg_optimization_requests,
                    confidence,
                    recommended_params: self.calculate_optimal_params(&p),
                });
            }
        }

        Ok(forecast)
    }

    /// Record actual performance for accuracy tracking
    pub async fn record_accuracy(
        &self,
        predicted_queries: f64,
        actual_queries: i32,
    ) -> anyhow::Result<()> {
        let now = Utc::now();
        let hour = now.hour() as i32;
        let day = now.weekday().num_days_from_monday() as i32;

        // Calculate accuracy (1.0 = perfect prediction)
        let error = (predicted_queries - actual_queries as f64).abs() / actual_queries.max(1) as f64;
        let accuracy = (1.0 - error).max(0.0).min(1.0);

        sqlx::query(
            "UPDATE workload_patterns
             SET prediction_accuracy = CASE 
                 WHEN prediction_accuracy IS NULL THEN $1
                 ELSE (prediction_accuracy * 0.9 + $1 * 0.1)  -- EMA update
             END
             WHERE hour_of_day = $2 AND day_of_week = $3"
        )
        .bind(accuracy)
        .bind(hour)
        .bind(day)
        .execute(&self.pool)
        .await?;

        Ok(())
    }

    /// Detect anomalous workload patterns
    pub async fn detect_anomalies(&self) -> anyhow::Result<Vec<String>> {
        let pattern = self.get_current_pattern().await?;
        let mut anomalies = Vec::new();

        // Check for significant deviation from historical average
        if pattern.avg_agent_queries > pattern.avg_agent_queries * 2.0 {
            anomalies.push(format!(
                "High query volume detected: {:.0}x normal",
                pattern.avg_agent_queries / pattern.avg_agent_queries.max(1.0)
            ));
        }

        if pattern.avg_task_count > pattern.avg_task_count * 3.0 {
            anomalies.push(format!(
                "Task surge detected: {:.0}x normal",
                pattern.avg_task_count / pattern.avg_task_count.max(1.0)
            ));
        }

        if pattern.samples_count < 3 {
            anomalies.push("Insufficient historical data for prediction".to_string());
        }

        Ok(anomalies)
    }
}

/// Optimization history tracker
pub struct OptimizationHistory {
    pool: PgPool,
}

impl OptimizationHistory {
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }

    /// Record an optimization run
    pub async fn record(
        &self,
        opt_type: &str,
        input_params: serde_json::Value,
        result_data: serde_json::Value,
        assignments_count: i32,
        energy_score: Option<f64>,
        execution_time_ms: i32,
        cached: bool,
        partition_id: i32,
    ) -> anyhow::Result<()> {
        sqlx::query(
            "INSERT INTO optimization_history 
             (optimization_type, input_params, result_data, assignments_count,
              energy_score, execution_time_ms, cached, partition_id)
             VALUES ($1, $2, $3, $4, $5, $6, $7, $8)"
        )
        .bind(opt_type)
        .bind(input_params)
        .bind(result_data)
        .bind(assignments_count)
        .bind(energy_score)
        .bind(execution_time_ms)
        .bind(cached)
        .bind(partition_id)
        .execute(&self.pool)
        .await?;

        Ok(())
    }

    /// Get optimization statistics
    pub async fn get_stats(&self, hours: i32) -> anyhow::Result<OptimizationStats> {
        let since = Utc::now() - chrono::Duration::hours(hours as i64);

        let row: OptimizationStats = sqlx::query_as(
            "SELECT 
                COUNT(*) as total_optimizations,
                AVG(execution_time_ms) as avg_execution_time_ms,
                SUM(CASE WHEN cached THEN 1 ELSE 0 END) as cache_hits,
                AVG(energy_score) as avg_energy_score
             FROM optimization_history
             WHERE created_at > $1"
        )
        .bind(since)
        .fetch_one(&self.pool)
        .await?;

        Ok(row)
    }
}

/// Optimization statistics
#[derive(Debug, Clone, sqlx::FromRow)]
pub struct OptimizationStats {
    pub total_optimizations: i64,
    pub avg_execution_time_ms: Option<f64>,
    pub cache_hits: Option<i64>,
    pub avg_energy_score: Option<f64>,
}
