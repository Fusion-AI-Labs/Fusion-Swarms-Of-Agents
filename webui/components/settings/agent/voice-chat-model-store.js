// Voice Chat Model Store - Manages Moshi realtime voice server and audio
import { createStore } from "/js/AlpineStore.js";

const model = {
  // Connection state
  connected: false,
  connecting: false,
  serverRunning: false,
  wsReady: false,
  error: null,
  latency: 0,
  statusMessage: '',
  serverPid: null,
  uptime: 0,

  // Audio state
  audioActive: false,
  micPermission: false,

  // WebSocket + Audio internals (not reactive)
  _ws: null,
  _audioContext: null,
  _mediaStream: null,
  _scriptProcessor: null,
  _opusEncoder: null,

  // Model info (mirrors settings)
  provider: '',
  modelName: '',
  voiceId: '',
  persona: '',
  websocketPort: 8998,
  enabled: false,

  init() {
    console.log("[VoiceChatModelStore] Initializing...");
    this.loadFromSettings();

    document.addEventListener('settings-updated', () => {
      this.loadFromSettings();
    });

    // Poll server status every 5 seconds when enabled
    setInterval(() => {
      if (this.enabled && (this.serverRunning || this.connected)) {
        this._pollStatus();
      }
    }, 5000);
  },

  loadFromSettings() {
    const settings = window.Alpine?.store('settingsStore')?.settings;
    if (settings) {
      this.provider = settings.voice_chat_model_provider || 'moshi';
      this.modelName = settings.voice_chat_model_name || 'moshika';
      this.voiceId = settings.voice_chat_voice_id || 'NATF2';
      this.persona = settings.voice_chat_persona || 'default';
      this.websocketPort = settings.voice_chat_websocket_port || 8998;
      this.enabled = settings.voice_chat_enabled || false;
      console.log("[VoiceChatModelStore] Loaded settings:", this.modelName, this.voiceId);
    }
  },

  // ─── Server Status Polling ──────────────────────────────────────────

  async _pollStatus() {
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const response = await fn('/api/voice/realtime/status', {
        method: 'GET',
        signal: AbortSignal.timeout(3000)
      });

      if (response.ok) {
        const data = await response.json();
        this.serverRunning = data.running || false;
        this.wsReady = data.ws_ready || false;
        this.serverPid = data.pid || null;
        this.uptime = data.uptime_secs || 0;

        // If server died while we think we're connected, update state
        if (this.connected && !this.serverRunning) {
          this.connected = false;
          this.audioActive = false;
          this._cleanupAudio();
          this.statusMessage = 'Server stopped unexpectedly';
        }
      }
    } catch (e) {
      // Silently fail for status polls
    }
  },

  // ─── Test Connection ────────────────────────────────────────────────

  async testConnection() {
    if (this.connecting) return;

    this.connecting = true;
    this.error = null;
    this.statusMessage = 'Checking server status...';

    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const start = performance.now();

      const response = await fn('/api/voice/realtime/status', {
        method: 'GET',
        signal: AbortSignal.timeout(5000)
      });

      this.latency = Math.round(performance.now() - start);

      if (response.ok) {
        const data = await response.json();
        this.serverRunning = data.running || false;
        this.wsReady = data.ws_ready || false;
        this.serverPid = data.pid || null;

        if (data.ws_ready) {
          this.statusMessage = `Server ready (${this.latency}ms, PID ${data.pid})`;
          console.log("[VoiceChatModelStore] Server is ready:", data);
        } else if (data.running) {
          this.statusMessage = `Server running but loading model (PID ${data.pid})`;
        } else {
          this.statusMessage = 'Server not running — click Connect to start';
        }
      } else {
        this.statusMessage = `API returned ${response.status}`;
        this.error = `Status check failed: ${response.status}`;
      }
    } catch (e) {
      this.error = e.message;
      this.statusMessage = 'Cannot reach Fusion API';
      console.error("[VoiceChatModelStore] Test error:", e);
    } finally {
      this.connecting = false;
    }
  },

  // ─── Connect (Start Server + Open Audio) ────────────────────────────

  async connect() {
    if (this.connecting || this.connected) return;

    this.connecting = true;
    this.error = null;
    this.statusMessage = 'Starting Moshi server (loading model ~30-60s)...';

    try {
      const fn = globalThis.fetchApi || globalThis.fetch;

      // Step 1: Ask backend to start the Moshi server
      const response = await fn('/api/voice/realtime/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          port: this.websocketPort,
          device: 'cuda'
        }),
        signal: AbortSignal.timeout(150000)  // 2.5 min for model loading
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        this.error = data.error || 'Failed to start server';
        this.statusMessage = `Server start failed: ${data.error || 'unknown error'}`;
        if (data.output) {
          console.error("[VoiceChatModelStore] Server output:", data.output);
        }
        this.connecting = false;
        return;
      }

      this.serverRunning = true;
      this.serverPid = data.pid;
      this.statusMessage = 'Server ready — connecting audio...';
      console.log("[VoiceChatModelStore] Server started:", data);

      // Step 2: Open WebSocket to Moshi server for audio
      const wsUrl = data.ws_url || `ws://localhost:${this.websocketPort}/api/chat`;
      await this._connectWebSocket(wsUrl);

    } catch (e) {
      this.error = e.message;
      this.statusMessage = `Connection failed: ${e.message}`;
      console.error("[VoiceChatModelStore] Connect error:", e);
    } finally {
      this.connecting = false;
    }
  },

  // ─── WebSocket + Audio Pipeline ─────────────────────────────────────

  async _connectWebSocket(wsUrl) {
    return new Promise((resolve, reject) => {
      this.statusMessage = `Connecting WebSocket to ${wsUrl}...`;

      const ws = new WebSocket(wsUrl);
      ws.binaryType = 'arraybuffer';
      this._ws = ws;

      const timeout = setTimeout(() => {
        ws.close();
        reject(new Error('WebSocket connection timeout'));
      }, 10000);

      ws.onopen = () => {
        console.log("[VoiceChatModelStore] WebSocket opened");
        this.statusMessage = 'Waiting for handshake...';
      };

      ws.onmessage = async (event) => {
        if (event.data instanceof ArrayBuffer) {
          const bytes = new Uint8Array(event.data);

          if (bytes[0] === 0x00) {
            // Handshake received — connection is ready
            clearTimeout(timeout);
            this.connected = true;
            this.wsReady = true;
            this.statusMessage = 'Connected — starting audio...';
            console.log("[VoiceChatModelStore] Handshake received, connected!");

            // Start audio capture
            await this._startAudio();
            resolve();
          } else if (bytes[0] === 0x01) {
            // Opus audio data from Moshi — decode and play
            this._playAudioResponse(bytes.slice(1));
          } else if (bytes[0] === 0x02) {
            // Text token from Moshi
            const text = new TextDecoder().decode(bytes.slice(1));
            console.log("[VoiceChatModelStore] Text:", text);
          }
        }
      };

      ws.onerror = (err) => {
        clearTimeout(timeout);
        console.error("[VoiceChatModelStore] WebSocket error:", err);
        this.error = 'WebSocket error';
        this.statusMessage = 'WebSocket error';
        reject(new Error('WebSocket error'));
      };

      ws.onclose = (event) => {
        clearTimeout(timeout);
        console.log("[VoiceChatModelStore] WebSocket closed:", event.code, event.reason);
        this.connected = false;
        this.wsReady = false;
        this.audioActive = false;
        this._cleanupAudio();

        if (this.statusMessage !== 'Disconnected') {
          this.statusMessage = 'WebSocket closed';
        }
      };
    });
  },

  async _startAudio() {
    try {
      // Request microphone permission
      this._mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: 24000,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });
      this.micPermission = true;

      // Create AudioContext at 24kHz (Moshi's native sample rate)
      this._audioContext = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 24000
      });

      const source = this._audioContext.createMediaStreamSource(this._mediaStream);

      // Use ScriptProcessorNode to capture raw PCM and encode to Opus
      // Buffer size of 1920 = one Moshi frame at 24kHz/12.5Hz
      const bufferSize = 1920;
      this._scriptProcessor = this._audioContext.createScriptProcessor(
        bufferSize > 4096 ? 4096 : 2048, 1, 1
      );

      // Accumulate samples to form complete Moshi frames
      let sampleBuffer = new Float32Array(0);

      this._scriptProcessor.onaudioprocess = (e) => {
        if (!this.connected || !this._ws || this._ws.readyState !== WebSocket.OPEN) return;

        const inputData = e.inputBuffer.getChannelData(0);

        // Append to buffer
        const newBuffer = new Float32Array(sampleBuffer.length + inputData.length);
        newBuffer.set(sampleBuffer);
        newBuffer.set(inputData, sampleBuffer.length);
        sampleBuffer = newBuffer;

        // Send complete frames (1920 samples = 80ms)
        while (sampleBuffer.length >= bufferSize) {
          const frame = sampleBuffer.slice(0, bufferSize);
          sampleBuffer = sampleBuffer.slice(bufferSize);

          // Convert Float32 PCM to Int16 PCM
          const pcm16 = new Int16Array(frame.length);
          for (let i = 0; i < frame.length; i++) {
            const s = Math.max(-1, Math.min(1, frame[i]));
            pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
          }

          // Encode as Opus using the browser's built-in support or raw PCM
          // Moshi expects: byte 0x01 + Opus-encoded audio
          // For now, send raw PCM with the audio marker byte
          const payload = new Uint8Array(1 + pcm16.buffer.byteLength);
          payload[0] = 0x01;
          payload.set(new Uint8Array(pcm16.buffer), 1);

          this._ws.send(payload.buffer);
        }
      };

      source.connect(this._scriptProcessor);
      this._scriptProcessor.connect(this._audioContext.destination);

      this.audioActive = true;
      this.statusMessage = 'Connected — speak to start conversation';
      console.log("[VoiceChatModelStore] Audio capture started (24kHz mono)");

    } catch (e) {
      console.error("[VoiceChatModelStore] Audio start error:", e);
      this.error = `Microphone error: ${e.message}`;
      this.statusMessage = 'Connected (no mic — check permissions)';
    }
  },

  _playAudioResponse(opusData) {
    if (!this._audioContext) return;

    try {
      // The response is Opus-encoded audio from Moshi
      // For now, try decoding as raw PCM if Opus decoding is not available
      // TODO: Add proper Opus decoding via Web Audio API or opus-decoder library

      // Attempt to decode the Opus data
      const audioBuffer = this._audioContext.createBuffer(1, 1920, 24000);
      const channelData = audioBuffer.getChannelData(0);

      // Simple PCM playback if data looks like raw PCM
      if (opusData.length >= 3840) {
        const pcm16 = new Int16Array(opusData.buffer, opusData.byteOffset, opusData.byteLength / 2);
        for (let i = 0; i < Math.min(pcm16.length, 1920); i++) {
          channelData[i] = pcm16[i] / 32768.0;
        }
      }

      const source = this._audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(this._audioContext.destination);
      source.start();
    } catch (e) {
      // Audio playback errors are non-fatal
      console.debug("[VoiceChatModelStore] Audio playback issue:", e.message);
    }
  },

  _cleanupAudio() {
    if (this._scriptProcessor) {
      try { this._scriptProcessor.disconnect(); } catch (e) { }
      this._scriptProcessor = null;
    }
    if (this._mediaStream) {
      this._mediaStream.getTracks().forEach(t => t.stop());
      this._mediaStream = null;
    }
    if (this._audioContext && this._audioContext.state !== 'closed') {
      try { this._audioContext.close(); } catch (e) { }
      this._audioContext = null;
    }
    this.audioActive = false;
    this.micPermission = false;
  },

  // ─── Disconnect ─────────────────────────────────────────────────────

  async disconnect() {
    this.statusMessage = 'Disconnecting...';

    // Close WebSocket
    if (this._ws) {
      try { this._ws.close(); } catch (e) { }
      this._ws = null;
    }

    // Cleanup audio
    this._cleanupAudio();

    // Stop server
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const response = await fn('/api/voice/realtime/stop', { method: 'POST' });
      const data = await response.json();
      console.log("[VoiceChatModelStore] Server stop:", data.message);
    } catch (e) {
      console.error("[VoiceChatModelStore] Stop error:", e);
    }

    this.connected = false;
    this.serverRunning = false;
    this.wsReady = false;
    this.serverPid = null;
    this.statusMessage = 'Disconnected';
    console.log("[VoiceChatModelStore] Fully disconnected");
  },

  // ─── Computed properties ────────────────────────────────────────────

  get displayName() {
    const names = { 'moshika': 'Moshika', 'moshiko': 'Moshiko' };
    return names[this.modelName] || this.modelName;
  },

  get displayVoice() {
    const voices = {
      'NATF0': 'Natural F0', 'NATF1': 'Natural F1', 'NATF2': 'Natural F2', 'NATF3': 'Natural F3',
      'NATM0': 'Natural M0', 'NATM1': 'Natural M1', 'NATM2': 'Natural M2', 'NATM3': 'Natural M3',
      'VARF0': 'Variety F0', 'VARF1': 'Variety F1', 'VARF2': 'Variety F2',
      'VARF3': 'Variety F3', 'VARF4': 'Variety F4',
      'VARM0': 'Variety M0', 'VARM1': 'Variety M1', 'VARM2': 'Variety M2',
      'VARM3': 'Variety M3', 'VARM4': 'Variety M4'
    };
    return voices[this.voiceId] || this.voiceId;
  },

  get statusClass() {
    if (!this.enabled) return 'status-disabled';
    if (this.connected) return 'status-connected';
    if (this.serverRunning) return 'status-loading';
    return 'status-disconnected';
  },

  get statusText() {
    if (!this.enabled) return 'Disabled';
    if (this.statusMessage) return this.statusMessage;
    if (this.connected) return `Connected (${this.latency}ms)`;
    if (this.serverRunning) return 'Server running';
    return 'Disconnected';
  }
};

const store = createStore("voiceChatModel", model);

document.addEventListener('alpine:init', () => {
  console.log("[VoiceChatModelStore] Alpine init - creating store");
  store.init();
});

export { store };
