//! Real-time Optimization Streaming
//!
//! Provides WebSocket and Server-Sent Events (SSE) endpoints
//! for live optimization updates and progress monitoring.

#[allow(unused_imports)]
use futures::stream::Stream;
use serde::{Deserialize, Serialize};
use std::pin::Pin;
use std::task::{Context, Poll};
use std::time::Duration;
use tokio::sync::broadcast;
use tokio::time::interval;

/// Stream event types
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type", content = "data")]
pub enum OptimizationEvent {
    /// Optimization started
    Started {
        optimization_id: String,
        timestamp: String,
        parameters: serde_json::Value,
    },
    
    /// Progress update during optimization
    Progress {
        optimization_id: String,
        iteration: usize,
        total_iterations: usize,
        current_energy: f64,
        best_energy: f64,
        temperature: f64,
        assignments_found: usize,
    },
    
    /// Intermediate result
    IntermediateResult {
        optimization_id: String,
        assignments: Vec<AssignmentView>,
        energy: f64,
        is_improving: bool,
    },
    
    /// Optimization completed
    Completed {
        optimization_id: String,
        final_energy: f64,
        total_assignments: usize,
        execution_time_ms: u64,
        cached: bool,
    },
    
    /// Error occurred
    Error {
        optimization_id: String,
        error_message: String,
    },
    
    /// Heartbeat to keep connection alive
    Heartbeat {
        timestamp: String,
    },
}

/// Simplified assignment view for streaming
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssignmentView {
    pub agent_id: String,
    pub task_id: String,
    pub score: f64,
}

/// Event broadcaster for optimization updates
pub struct OptimizationBroadcaster {
    sender: broadcast::Sender<OptimizationEvent>,
}

impl OptimizationBroadcaster {
    pub fn new(capacity: usize) -> Self {
        let (sender, _) = broadcast::channel(capacity);
        Self { sender }
    }

    pub fn subscribe(&self) -> broadcast::Receiver<OptimizationEvent> {
        self.sender.subscribe()
    }

    pub fn broadcast(&self, event: OptimizationEvent) -> Result<usize, broadcast::error::SendError<OptimizationEvent>> {
        self.sender.send(event)
    }
}

impl Default for OptimizationBroadcaster {
    fn default() -> Self {
        Self::new(100)
    }
}

/// SSE stream that yields optimization events
pub struct OptimizationStream {
    receiver: broadcast::Receiver<OptimizationEvent>,
    heartbeat: tokio::time::Interval,
    optimization_id: String,
}

impl OptimizationStream {
    pub fn new(
        receiver: broadcast::Receiver<OptimizationEvent>,
        optimization_id: String,
    ) -> Self {
        Self {
            receiver,
            heartbeat: interval(Duration::from_secs(30)),
            optimization_id,
        }
    }
}

impl Stream for OptimizationStream {
    type Item = Result<OptimizationEvent, broadcast::error::RecvError>;

    fn poll_next(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Self::Item>> {
        // Check for heartbeat
        match self.heartbeat.poll_tick(cx) {
            Poll::Ready(_) => {
                return Poll::Ready(Some(Ok(OptimizationEvent::Heartbeat {
                    timestamp: chrono::Utc::now().to_rfc3339(),
                })));
            }
            Poll::Pending => {}
        }

        // Check for actual events
        match self.receiver.try_recv() {
            Ok(event) => Poll::Ready(Some(Ok(event))),
            Err(broadcast::error::TryRecvError::Empty) => {
                cx.waker().wake_by_ref();
                Poll::Pending
            }
            Err(broadcast::error::TryRecvError::Closed) => Poll::Ready(None),
            Err(broadcast::error::TryRecvError::Lagged(n)) => {
                // Client lagged, send a notification
                Poll::Ready(Some(Ok(OptimizationEvent::Error {
                    optimization_id: self.optimization_id.clone(),
                    error_message: format!("Lagged behind by {} events", n),
                })))
            }
        }
    }
}

/// Progress tracker for active optimizations
pub struct ProgressTracker {
    broadcaster: OptimizationBroadcaster,
}

impl ProgressTracker {
    pub fn new() -> Self {
        Self {
            broadcaster: OptimizationBroadcaster::new(1000),
        }
    }

    pub fn broadcaster(&self) -> &OptimizationBroadcaster {
        &self.broadcaster
    }

    /// Start tracking a new optimization
    pub fn start_optimization(
        &self,
        optimization_id: String,
        parameters: serde_json::Value,
    ) {
        let _ = self.broadcaster.broadcast(OptimizationEvent::Started {
            optimization_id,
            timestamp: chrono::Utc::now().to_rfc3339(),
            parameters,
        });
    }

    /// Update progress
    pub fn update_progress(
        &self,
        optimization_id: String,
        iteration: usize,
        total_iterations: usize,
        current_energy: f64,
        best_energy: f64,
        temperature: f64,
        assignments_found: usize,
    ) {
        let _ = self.broadcaster.broadcast(OptimizationEvent::Progress {
            optimization_id,
            iteration,
            total_iterations,
            current_energy,
            best_energy,
            temperature,
            assignments_found,
        });
    }

    /// Report intermediate result
    pub fn intermediate_result(
        &self,
        optimization_id: String,
        assignments: Vec<AssignmentView>,
        energy: f64,
        is_improving: bool,
    ) {
        let _ = self.broadcaster.broadcast(OptimizationEvent::IntermediateResult {
            optimization_id,
            assignments,
            energy,
            is_improving,
        });
    }

    /// Complete optimization
    pub fn complete(
        &self,
        optimization_id: String,
        final_energy: f64,
        total_assignments: usize,
        execution_time_ms: u64,
        cached: bool,
    ) {
        let _ = self.broadcaster.broadcast(OptimizationEvent::Completed {
            optimization_id,
            final_energy,
            total_assignments,
            execution_time_ms,
            cached,
        });
    }

    /// Report error
    pub fn error(&self, optimization_id: String, error_message: String) {
        let _ = self.broadcaster.broadcast(OptimizationEvent::Error {
            optimization_id,
            error_message,
        });
    }
}

impl Default for ProgressTracker {
    fn default() -> Self {
        Self::new()
    }
}

/// WebSocket message types for bidirectional communication
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "action")]
pub enum WebSocketCommand {
    /// Start a new optimization
    #[serde(rename = "start")]
    Start {
        request_id: String,
        params: serde_json::Value,
    },
    
    /// Cancel running optimization
    #[serde(rename = "cancel")]
    Cancel {
        optimization_id: String,
    },
    /// Get current status
    #[serde(rename = "status")]
    Status,
    
    /// Subscribe to specific optimization
    #[serde(rename = "subscribe")]
    Subscribe {
        optimization_id: String,
    },
}

/// WebSocket response
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WebSocketResponse {
    pub request_id: String,
    pub success: bool,
    pub message: String,
    pub data: Option<serde_json::Value>,
}

/// Real-time metrics for dashboard
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct RealTimeMetrics {
    pub active_optimizations: usize,
    pub queued_optimizations: usize,
    pub completed_today: usize,
    pub average_execution_time_ms: f64,
    pub cache_hit_rate: f64,
    pub current_load: f64,
}

/// Metrics collector for real-time dashboard
pub struct MetricsCollector {
    metrics: std::sync::Arc<tokio::sync::RwLock<RealTimeMetrics>>,
}

impl MetricsCollector {
    pub fn new() -> Self {
        Self {
            metrics: std::sync::Arc::new(tokio::sync::RwLock::new(RealTimeMetrics::default())),
        }
    }

    pub async fn get_metrics(&self) -> RealTimeMetrics {
        self.metrics.read().await.clone()
    }

    pub async fn update<F>(&self, f: F)
    where
        F: FnOnce(&mut RealTimeMetrics),
    {
        let mut metrics = self.metrics.write().await;
        f(&mut metrics);
    }

    pub async fn increment_active(&self) {
        self.update(|m| m.active_optimizations += 1).await;
    }

    pub async fn decrement_active(&self) {
        self.update(|m| m.active_optimizations = m.active_optimizations.saturating_sub(1)).await;
    }

    pub async fn record_completion(&self, execution_time_ms: u64) {
        self.update(|m| {
            m.completed_today += 1;
            // Update running average
            let n = m.completed_today as f64;
            m.average_execution_time_ms = 
                (m.average_execution_time_ms * (n - 1.0) + execution_time_ms as f64) / n;
        }).await;
    }
}

impl Default for MetricsCollector {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_broadcaster() {
        let broadcaster = OptimizationBroadcaster::new(10);
        let mut receiver = broadcaster.subscribe();

        let event = OptimizationEvent::Started {
            optimization_id: "test-123".to_string(),
            timestamp: chrono::Utc::now().to_rfc3339(),
            parameters: serde_json::json!({}),
        };

        broadcaster.broadcast(event.clone()).unwrap();
        
        let received = receiver.recv().await.unwrap();
        match (received, event) {
            (OptimizationEvent::Started { optimization_id: id1, .. }, 
             OptimizationEvent::Started { optimization_id: id2, .. }) => {
                assert_eq!(id1, id2);
            }
            _ => panic!("Event mismatch"),
        }
    }
}
