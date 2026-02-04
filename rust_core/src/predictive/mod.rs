//! Predictive Analytics Module
//!
//! Time-series forecasting, trend detection, anomaly scoring,
//! regression modeling, and confidence interval estimation.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

// ─── Data Types ───────────────────────────────────────────

/// A single data point in a time series
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DataPoint {
    pub timestamp: DateTime<Utc>,
    pub value: f64,
    pub label: Option<String>,
}

/// Time series container
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TimeSeries {
    pub id: String,
    pub name: String,
    pub unit: String,
    pub points: Vec<DataPoint>,
}

/// Forecast configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ForecastConfig {
    pub horizon: usize,          // number of future steps to predict
    pub method: ForecastMethod,
    pub confidence_level: f64,   // 0.0–1.0, typically 0.95
    pub seasonality: Option<usize>, // seasonal period length
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ForecastMethod {
    MovingAverage,
    ExponentialSmoothing,
    LinearRegression,
    SeasonalDecomposition,
}

/// A single forecast point
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ForecastPoint {
    pub step: usize,
    pub predicted: f64,
    pub lower_bound: f64,
    pub upper_bound: f64,
}

/// Full forecast result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Forecast {
    pub id: String,
    pub series_name: String,
    pub method: ForecastMethod,
    pub points: Vec<ForecastPoint>,
    pub mae: f64,                // mean absolute error on training data
    pub trend: Trend,
    pub created_at: DateTime<Utc>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Trend {
    Rising,
    Falling,
    Stable,
    Volatile,
}

/// Anomaly detection result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Anomaly {
    pub index: usize,
    pub timestamp: DateTime<Utc>,
    pub value: f64,
    pub expected: f64,
    pub deviation: f64,
    pub z_score: f64,
    pub severity: AnomalySeverity,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum AnomalySeverity {
    Low,
    Medium,
    High,
    Critical,
}

/// Linear regression result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RegressionResult {
    pub slope: f64,
    pub intercept: f64,
    pub r_squared: f64,
    pub residuals: Vec<f64>,
}

// ─── Functions ────────────────────────────────────────────

/// Create a new time series
pub fn create_series(name: &str, unit: &str) -> TimeSeries {
    TimeSeries {
        id: Uuid::new_v4().to_string(),
        name: name.to_string(),
        unit: unit.to_string(),
        points: Vec::new(),
    }
}

/// Simple moving average forecast
pub fn forecast_moving_avg(series: &TimeSeries, config: &ForecastConfig) -> Forecast {
    let values: Vec<f64> = series.points.iter().map(|p| p.value).collect();
    let n = values.len();
    let window = config.seasonality.unwrap_or(5).min(n).max(1);

    // Calculate moving average of the last `window` points
    let recent: &[f64] = &values[n.saturating_sub(window)..];
    let avg = recent.iter().sum::<f64>() / recent.len() as f64;

    // Estimate standard deviation for confidence bands
    let variance = recent.iter().map(|v| (v - avg).powi(2)).sum::<f64>() / recent.len() as f64;
    let std_dev = variance.sqrt();
    let z = if config.confidence_level >= 0.99 { 2.576 }
            else if config.confidence_level >= 0.95 { 1.96 }
            else { 1.645 };

    let mut forecast_points = Vec::new();
    for step in 1..=config.horizon {
        forecast_points.push(ForecastPoint {
            step,
            predicted: avg,
            lower_bound: avg - z * std_dev * (step as f64).sqrt(),
            upper_bound: avg + z * std_dev * (step as f64).sqrt(),
        });
    }

    // MAE on training data (in-sample)
    let mae = if n > window {
        let mut errors = 0.0;
        let mut count = 0;
        for i in window..n {
            let ma = values[i - window..i].iter().sum::<f64>() / window as f64;
            errors += (values[i] - ma).abs();
            count += 1;
        }
        if count > 0 { errors / count as f64 } else { 0.0 }
    } else {
        0.0
    };

    let trend = detect_trend(&values);

    Forecast {
        id: Uuid::new_v4().to_string(),
        series_name: series.name.clone(),
        method: ForecastMethod::MovingAverage,
        points: forecast_points,
        mae,
        trend,
        created_at: Utc::now(),
    }
}

/// Fit linear regression to a series
pub fn fit_linear_regression(series: &TimeSeries) -> RegressionResult {
    let n = series.points.len() as f64;
    if n < 2.0 {
        return RegressionResult { slope: 0.0, intercept: 0.0, r_squared: 0.0, residuals: vec![] };
    }

    let xs: Vec<f64> = (0..series.points.len()).map(|i| i as f64).collect();
    let ys: Vec<f64> = series.points.iter().map(|p| p.value).collect();

    let x_mean = xs.iter().sum::<f64>() / n;
    let y_mean = ys.iter().sum::<f64>() / n;

    let mut ss_xy = 0.0;
    let mut ss_xx = 0.0;
    let mut ss_yy = 0.0;

    for i in 0..xs.len() {
        let dx = xs[i] - x_mean;
        let dy = ys[i] - y_mean;
        ss_xy += dx * dy;
        ss_xx += dx * dx;
        ss_yy += dy * dy;
    }

    let slope = if ss_xx > 0.0 { ss_xy / ss_xx } else { 0.0 };
    let intercept = y_mean - slope * x_mean;
    let r_squared = if ss_yy > 0.0 { (ss_xy * ss_xy) / (ss_xx * ss_yy) } else { 0.0 };

    let residuals: Vec<f64> = xs.iter().zip(ys.iter())
        .map(|(x, y)| y - (slope * x + intercept))
        .collect();

    RegressionResult { slope, intercept, r_squared, residuals }
}

/// Detect anomalies using z-score method
pub fn detect_anomalies(series: &TimeSeries, threshold: f64) -> Vec<Anomaly> {
    let values: Vec<f64> = series.points.iter().map(|p| p.value).collect();
    let n = values.len();
    if n < 3 { return Vec::new(); }

    let mean = values.iter().sum::<f64>() / n as f64;
    let variance = values.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / n as f64;
    let std_dev = variance.sqrt();

    if std_dev < f64::EPSILON { return Vec::new(); }

    let mut anomalies = Vec::new();
    for (i, point) in series.points.iter().enumerate() {
        let z_score = (point.value - mean) / std_dev;
        if z_score.abs() > threshold {
            let severity = if z_score.abs() > 4.0 { AnomalySeverity::Critical }
                          else if z_score.abs() > 3.0 { AnomalySeverity::High }
                          else if z_score.abs() > 2.5 { AnomalySeverity::Medium }
                          else { AnomalySeverity::Low };

            anomalies.push(Anomaly {
                index: i,
                timestamp: point.timestamp,
                value: point.value,
                expected: mean,
                deviation: point.value - mean,
                z_score,
                severity,
            });
        }
    }
    anomalies
}

/// Detect overall trend direction from a value slice
pub fn detect_trend(values: &[f64]) -> Trend {
    if values.len() < 3 { return Trend::Stable; }

    let n = values.len() as f64;
    let x_mean = (n - 1.0) / 2.0;
    let y_mean = values.iter().sum::<f64>() / n;

    let mut ss_xy = 0.0;
    let mut ss_xx = 0.0;
    for (i, v) in values.iter().enumerate() {
        let dx = i as f64 - x_mean;
        ss_xy += dx * (v - y_mean);
        ss_xx += dx * dx;
    }

    let slope = if ss_xx > 0.0 { ss_xy / ss_xx } else { 0.0 };
    let relative_slope = slope / y_mean.abs().max(1.0);

    // Check volatility (coefficient of variation)
    let variance = values.iter().map(|v| (v - y_mean).powi(2)).sum::<f64>() / n;
    let cv = variance.sqrt() / y_mean.abs().max(1.0);

    if cv > 0.5 && relative_slope.abs() < 0.1 {
        Trend::Volatile
    } else if relative_slope > 0.02 {
        Trend::Rising
    } else if relative_slope < -0.02 {
        Trend::Falling
    } else {
        Trend::Stable
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn make_series(values: &[f64]) -> TimeSeries {
        let mut ts = create_series("test", "units");
        for (i, v) in values.iter().enumerate() {
            ts.points.push(DataPoint {
                timestamp: Utc::now(),
                value: *v,
                label: Some(format!("t{}", i)),
            });
        }
        ts
    }

    #[test]
    fn test_moving_avg_forecast() {
        let series = make_series(&[10.0, 12.0, 11.0, 13.0, 14.0, 12.0, 15.0]);
        let config = ForecastConfig {
            horizon: 3,
            method: ForecastMethod::MovingAverage,
            confidence_level: 0.95,
            seasonality: Some(3),
        };
        let result = forecast_moving_avg(&series, &config);
        assert_eq!(result.points.len(), 3);
        assert!(result.points[0].predicted > 0.0);
    }

    #[test]
    fn test_linear_regression() {
        let series = make_series(&[1.0, 2.0, 3.0, 4.0, 5.0]);
        let result = fit_linear_regression(&series);
        assert!((result.slope - 1.0).abs() < 0.01);
        assert!(result.r_squared > 0.99);
    }

    #[test]
    fn test_anomaly_detection() {
        let series = make_series(&[10.0, 10.5, 9.8, 10.2, 50.0, 10.1, 9.9]);
        let anomalies = detect_anomalies(&series, 2.0);
        assert!(!anomalies.is_empty());
        assert_eq!(anomalies[0].index, 4);
    }

    #[test]
    fn test_detect_trend_rising() {
        assert_eq!(detect_trend(&[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]), Trend::Rising);
    }
}
