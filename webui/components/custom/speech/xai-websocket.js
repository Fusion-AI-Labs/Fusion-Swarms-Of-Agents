// xAI Grok Voice Agent WebSocket Client
// Real-time voice conversations with Grok models

export class XAIVoiceAgent {
  constructor(apiKey, onAudioDelta, onTranscript, onError) {
    this.apiKey = apiKey;
    this.ws = null;
    this.onAudioDelta = onAudioDelta;
    this.onTranscript = onTranscript;
    this.onError = onError;
    this.connected = false;
    this.audioQueue = [];
    this.currentResponseId = null;
  }

  async connect(voice = "Ara") {
    return new Promise((resolve, reject) => {
      try {
        const wsUrl = "wss://api.x.ai/v1/realtime";
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
          console.log("[xAI] WebSocket connected");
          
          // Authenticate and configure session
          const sessionConfig = {
            type: "session.update",
            session: {
              voice: voice,
              instructions: "You are a helpful AI assistant. Keep responses concise for voice interaction.",
              turn_detection: { type: "server_vad" },
              audio: {
                input: { format: { type: "audio/pcm", rate: 24000 } },
                output: { format: { type: "audio/pcm", rate: 24000 } }
              }
            }
          };
          
          // Send auth header equivalent via first message
          this.ws.send(JSON.stringify({
            type: "session.update",
            session: {
              ...sessionConfig.session,
              api_key: this.apiKey
            }
          }));
        };

        this.ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          this.handleMessage(data);
        };

        this.ws.onerror = (error) => {
          console.error("[xAI] WebSocket error:", error);
          this.onError?.(error);
          reject(error);
        };

        this.ws.onclose = () => {
          console.log("[xAI] WebSocket closed");
          this.connected = false;
        };

        // Wait for session.updated before resolving
        const checkInterval = setInterval(() => {
          if (this.connected) {
            clearInterval(checkInterval);
            resolve();
          }
        }, 100);

        setTimeout(() => {
          clearInterval(checkInterval);
          if (!this.connected) {
            reject(new Error("Connection timeout"));
          }
        }, 10000);

      } catch (e) {
        reject(e);
      }
    });
  }

  handleMessage(data) {
    switch (data.type) {
      case "session.updated":
        console.log("[xAI] Session configured:", data.session?.voice);
        this.connected = true;
        break;

      case "response.output_audio.delta":
        // Received audio delta - play it
        if (data.delta) {
          this.onAudioDelta?.(data.delta, data.response_id);
        }
        break;

      case "response.output_audio_transcript.delta":
        // Received transcript delta
        if (data.delta) {
          this.onTranscript?.(data.delta, false);
        }
        break;

      case "response.output_audio_transcript.done":
        // Transcript complete
        this.onTranscript?.("", true);
        break;

      case "response.done":
        console.log("[xAI] Response complete");
        this.currentResponseId = null;
        break;

      case "input_audio_buffer.speech_started":
        console.log("[xAI] Speech detected");
        break;

      case "input_audio_buffer.speech_stopped":
        console.log("[xAI] Speech ended");
        break;

      case "conversation.item.input_audio_transcription.completed":
        console.log("[xAI] User said:", data.transcript);
        break;

      case "error":
        console.error("[xAI] Error:", data.error);
        this.onError?.(data.error);
        break;
    }
  }

  // Send audio data (base64 PCM)
  sendAudio(audioBase64) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.error("[xAI] WebSocket not connected");
      return;
    }

    this.ws.send(JSON.stringify({
      type: "input_audio_buffer.append",
      audio: audioBase64
    }));
  }

  // Send text message
  sendText(text) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.error("[xAI] WebSocket not connected");
      return;
    }

    // Create conversation item
    this.ws.send(JSON.stringify({
      type: "conversation.item.create",
      item: {
        type: "message",
        role: "user",
        content: [{ type: "input_text", text: text }]
      }
    }));

    // Request response
    this.ws.send(JSON.stringify({
      type: "response.create",
      response: {
        modalities: ["text", "audio"]
      }
    }));
  }

  // Commit audio buffer (for manual VAD mode)
  commitAudio() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    
    this.ws.send(JSON.stringify({
      type: "input_audio_buffer.commit"
    }));

    // Request response
    this.ws.send(JSON.stringify({
      type: "response.create",
      response: {
        modalities: ["text", "audio"]
      }
    }));
  }

  // Clear audio buffer
  clearAudio() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    
    this.ws.send(JSON.stringify({
      type: "input_audio_buffer.clear"
    }));
  }

  // Close connection
  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.connected = false;
  }
}
