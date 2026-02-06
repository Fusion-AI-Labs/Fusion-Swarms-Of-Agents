// Deepgram STT Client - Completely Isolated
// WebSocket streaming transcription

export class DeepgramSTTClient {
  constructor(apiKey, model = "nova-2") {
    this.apiKey = apiKey;
    this.model = model; // nova-2, nova, enhanced, base
    this.ws = null;
    this.connected = false;
    this.onTranscript = null;
    this.onError = null;
  }

  async connect(onTranscript, onError) {
    this.onTranscript = onTranscript;
    this.onError = onError;

    return new Promise((resolve, reject) => {
      try {
        // Deepgram WebSocket endpoint
        const wsUrl = `wss://api.deepgram.com/v1/listen?model=${this.model}&language=en-US&smart_format=true&interim_results=true`;
        
        this.ws = new WebSocket(wsUrl, ["token", this.apiKey]);
        
        this.ws.onopen = () => {
          console.log("[Deepgram] STT WebSocket connected");
          this.connected = true;
          resolve();
        };

        this.ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          this.handleMessage(data);
        };

        this.ws.onerror = (error) => {
          console.error("[Deepgram] WebSocket error:", error);
          this.onError?.(error);
          reject(error);
        };

        this.ws.onclose = () => {
          console.log("[Deepgram] WebSocket closed");
          this.connected = false;
        };

      } catch (e) {
        reject(e);
      }
    });
  }

  handleMessage(data) {
    // Handle transcript results
    if (data.channel?.alternatives?.[0]?.transcript) {
      const transcript = data.channel.alternatives[0].transcript;
      const isFinal = data.is_final;
      
      if (transcript) {
        this.onTranscript?.(transcript, isFinal);
      }
    }
  }

  // Send audio data (Int16Array PCM)
  sendAudio(audioData) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(audioData);
    }
  }

  // Close connection
  disconnect() {
    if (this.ws) {
      // Send close stream message
      this.ws.send(JSON.stringify({ type: "CloseStream" }));
      this.ws.close();
      this.ws = null;
    }
    this.connected = false;
  }

  // Check if connected
  isConnected() {
    return this.connected && this.ws?.readyState === WebSocket.OPEN;
  }
}
