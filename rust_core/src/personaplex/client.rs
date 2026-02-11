//! Moshi WebSocket Client
//!
//! Handles real-time communication with the Moshi/Personaplex server
//! via WebSocket protocol with Opus-encoded audio streaming.

use super::models::MoshiMessage;
use futures_util::{SinkExt, StreamExt};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use tokio::net::TcpStream;
use tokio::sync::{mpsc, Mutex};
use tokio::time::{timeout, Duration, Instant};
use tokio_tungstenite::{connect_async, tungstenite::protocol::Message, MaybeTlsStream, WebSocketStream};
use tracing::{debug, error, info, warn};

/// Configuration for Moshi WebSocket client
#[derive(Debug, Clone)]
pub struct MoshiConfig {
    /// Server host
    pub host: String,
    /// Server port
    pub port: u16,
    /// Connection timeout (seconds)
    pub timeout_secs: u64,
    /// Reconnect attempts
    pub max_reconnects: usize,
}

impl Default for MoshiConfig {
    fn default() -> Self {
        Self {
            host: "localhost".to_string(),
            port: 8998,
            timeout_secs: 30,
            max_reconnects: 5,
        }
    }
}

impl MoshiConfig {
    /// Build WebSocket URL
    pub fn websocket_url(&self) -> String {
        format!("ws://{}:{}/api/chat", self.host, self.port)
    }
}

/// WebSocket client for Moshi server
pub struct MoshiClient {
    config: MoshiConfig,
    connected: Arc<AtomicBool>,
    ws_stream: Arc<Mutex<Option<WebSocketStream<MaybeTlsStream<TcpStream>>>>>,
    tx: mpsc::Sender<MoshiMessage>,
    rx: mpsc::Receiver<MoshiMessage>,
    last_ping: Arc<Mutex<Instant>>,
    reconnect_count: Arc<Mutex<usize>>,
}

impl MoshiClient {
    /// Create a new Moshi client (does not connect yet)
    pub async fn new(config: MoshiConfig) -> anyhow::Result<Self> {
        info!("Creating Moshi client: {}", config.websocket_url());

        let (tx, _) = mpsc::channel::<MoshiMessage>(100);
        let (_, rx) = mpsc::channel::<MoshiMessage>(100);

        Ok(Self {
            config,
            connected: Arc::new(AtomicBool::new(false)),
            ws_stream: Arc::new(Mutex::new(None)),
            tx,
            rx,
            last_ping: Arc::new(Mutex::new(Instant::now())),
            reconnect_count: Arc::new(Mutex::new(0)),
        })
    }

    /// Connect to the Moshi server
    pub async fn connect(&mut self) -> anyhow::Result<()> {
        if self.is_connected() {
            warn!("Already connected to Moshi server");
            return Ok(());
        }

        info!("Connecting to Moshi server: {}", self.config.websocket_url());

        // Attempt connection with retries
        for attempt in 1..=self.config.max_reconnects {
            match self.try_connect().await {
                Ok(()) => {
                    info!("Moshi client connected successfully");
                    self.connected.store(true, Ordering::SeqCst);
                    *self.reconnect_count.lock().await = 0;
                    
                    // Start background tasks
                    self.start_message_handler().await;
                    self.start_ping_handler().await;
                    
                    return Ok(());
                }
                Err(e) => {
                    warn!("Connection attempt {} failed: {}", attempt, e);
                    if attempt < self.config.max_reconnects {
                        tokio::time::sleep(Duration::from_secs(2u64.pow(attempt as u32).min(30))).await;
                    }
                }
            }
        }

        anyhow::bail!("Failed to connect after {} attempts", self.config.max_reconnects)
    }

    /// Try a single connection attempt
    async fn try_connect(&self) -> anyhow::Result<()> {
        let url = self.config.websocket_url();
        
        let (ws_stream, _) = timeout(
            Duration::from_secs(self.config.timeout_secs),
            connect_async(&url)
        ).await??;

        *self.ws_stream.lock().await = Some(ws_stream);
        Ok(())
    }

    /// Start background message handler
    async fn start_message_handler(&self) {
        let ws_stream = Arc::clone(&self.ws_stream);
        let connected = Arc::clone(&self.connected);
        let tx = self.tx.clone();

        tokio::spawn(async move {
            loop {
                let msg = {
                    let mut stream = ws_stream.lock().await;
                    if let Some(ref mut s) = *stream {
                        s.next().await
                    } else {
                        break;
                    }
                };

                match msg {
                    Some(Ok(Message::Text(text))) => {
                        debug!("Received text message: {}", text);
                        // Parse and handle message
                        if let Ok(moshi_msg) = serde_json::from_str::<MoshiMessage>(&text) {
                            let _ = tx.send(moshi_msg).await;
                        }
                    }
                    Some(Ok(Message::Binary(data))) => {
                        debug!("Received binary message: {} bytes", data.len());
                        // Handle Opus audio data
                    }
                    Some(Ok(Message::Ping(data))) => {
                        // Auto-pong handled by tungstenite
                        debug!("Received ping");
                    }
                    Some(Ok(Message::Pong(_))) => {
                        debug!("Received pong");
                    }
                    Some(Ok(Message::Close(_))) => {
                        info!("Connection closed by server");
                        connected.store(false, Ordering::SeqCst);
                        break;
                    }
                    Some(Ok(Message::Frame(_))) => {
                        // Raw frame - ignore
                        debug!("Received raw frame");
                    }
                    Some(Err(e)) => {
                        error!("WebSocket error: {}", e);
                        connected.store(false, Ordering::SeqCst);
                        break;
                    }
                    None => {
                        info!("WebSocket stream ended");
                        connected.store(false, Ordering::SeqCst);
                        break;
                    }
                }
            }
        });
    }

    /// Start ping handler to keep connection alive
    async fn start_ping_handler(&self) {
        let ws_stream = Arc::clone(&self.ws_stream);
        let connected = Arc::clone(&self.connected);
        let last_ping = Arc::clone(&self.last_ping);

        tokio::spawn(async move {
            let mut interval = tokio::time::interval(Duration::from_secs(30));
            
            loop {
                interval.tick().await;
                
                if !connected.load(Ordering::SeqCst) {
                    break;
                }

                let mut stream = ws_stream.lock().await;
                if let Some(ref mut s) = *stream {
                    if let Err(e) = s.send(Message::Ping(vec![])).await {
                        error!("Failed to send ping: {}", e);
                        connected.store(false, Ordering::SeqCst);
                        break;
                    }
                    *last_ping.lock().await = Instant::now();
                }
            }
        });
    }

    /// Disconnect from the server
    pub async fn disconnect(&mut self) -> anyhow::Result<()> {
        if !self.is_connected() {
            return Ok(());
        }

        info!("Disconnecting from Moshi server");
        self.connected.store(false, Ordering::SeqCst);

        // Send close frame
        let mut stream = self.ws_stream.lock().await;
        if let Some(ref mut s) = *stream {
            let _ = s.send(Message::Close(None)).await;
        }
        *stream = None;

        info!("Disconnected from Moshi server");
        Ok(())
    }

    /// Check if connected
    pub fn is_connected(&self) -> bool {
        self.connected.load(Ordering::SeqCst)
    }

    /// Send a message to the server
    pub async fn send(&self, message: MoshiMessage) -> anyhow::Result<()> {
        if !self.is_connected() {
            anyhow::bail!("Not connected to Moshi server");
        }

        let json = serde_json::to_string(&message)?;
        
        let mut stream = self.ws_stream.lock().await;
        if let Some(ref mut s) = *stream {
            s.send(Message::Text(json)).await?;
            Ok(())
        } else {
            anyhow::bail!("WebSocket stream not available")
        }
    }

    /// Send audio data (Opus encoded)
    pub async fn send_audio(&self, opus_data: &[u8]) -> anyhow::Result<()> {
        if !self.is_connected() {
            anyhow::bail!("Not connected to Moshi server");
        }

        let mut stream = self.ws_stream.lock().await;
        if let Some(ref mut s) = *stream {
            s.send(Message::Binary(opus_data.to_vec())).await?;
            Ok(())
        } else {
            anyhow::bail!("WebSocket stream not available")
        }
    }

    /// Receive a message from the server (non-blocking)
    pub async fn try_receive(&mut self) -> Option<MoshiMessage> {
        self.rx.try_recv().ok()
    }

    /// Get connection latency (estimated from last ping)
    pub async fn latency_ms(&self) -> f32 {
        let last_ping = *self.last_ping.lock().await;
        let elapsed = last_ping.elapsed().as_millis() as f32;
        // This is a rough estimate; real RTT would require tracking
        elapsed.min(1000.0)
    }
}

impl Drop for MoshiClient {
    fn drop(&mut self) {
        // Cannot use async in drop, so we just mark as disconnected
        self.connected.store(false, Ordering::SeqCst);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_moshi_config_default() {
        let config = MoshiConfig::default();
        assert_eq!(config.host, "localhost");
        assert_eq!(config.port, 8998);
        assert_eq!(config.websocket_url(), "ws://localhost:8998/api/chat");
    }

    #[test]
    fn test_moshi_config_custom() {
        let config = MoshiConfig {
            host: "192.168.1.100".to_string(),
            port: 9000,
            ..Default::default()
        };
        assert_eq!(config.websocket_url(), "ws://192.168.1.100:9000/api/chat");
    }

    #[tokio::test]
    async fn test_moshi_client_creation() {
        let config = MoshiConfig::default();
        let client = MoshiClient::new(config).await;
        assert!(client.is_ok());
    }
}
