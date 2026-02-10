// Voice Chat Model Store - Manages Personaplex/Moshi voice model state
import { createStore } from "/js/AlpineStore.js";

const model = {
  // Connection state
  connected: false,
  connecting: false,
  error: null,
  latency: 0,
  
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
    
    // Listen for settings updates
    document.addEventListener('settings-updated', () => {
      this.loadFromSettings();
    });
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
  
  async testConnection() {
    if (this.connecting) return;
    
    this.connecting = true;
    this.error = null;
    
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const start = performance.now();
      
      // Test connection to Moshi server
      const response = await fn(`http://localhost:${this.websocketPort}/health`, {
        method: 'GET',
        signal: AbortSignal.timeout(5000)
      });
      
      this.latency = Math.round(performance.now() - start);
      
      if (response.ok) {
        this.connected = true;
        console.log("[VoiceChatModelStore] Connection successful:", this.latency, "ms");
      } else {
        this.connected = false;
        this.error = `Server returned ${response.status}`;
        console.warn("[VoiceChatModelStore] Connection failed:", response.status);
      }
    } catch (e) {
      this.connected = false;
      this.error = e.message;
      console.error("[VoiceChatModelStore] Connection error:", e);
    } finally {
      this.connecting = false;
    }
  },
  
  get displayName() {
    const names = {
      'moshika': 'Moshika',
      'moshiko': 'Moshiko'
    };
    return names[this.modelName] || this.modelName;
  },
  
  get displayVoice() {
    const voices = {
      'NATF0': 'Natural F0',
      'NATF1': 'Natural F1',
      'NATF2': 'Natural F2',
      'NATF3': 'Natural F3',
      'NATM0': 'Natural M0',
      'NATM1': 'Natural M1',
      'NATM2': 'Natural M2',
      'NATM3': 'Natural M3',
      'VARF0': 'Variety F0',
      'VARF1': 'Variety F1',
      'VARF2': 'Variety F2',
      'VARF3': 'Variety F3',
      'VARF4': 'Variety F4',
      'VARM0': 'Variety M0',
      'VARM1': 'Variety M1',
      'VARM2': 'Variety M2',
      'VARM3': 'Variety M3',
      'VARM4': 'Variety M4'
    };
    return voices[this.voiceId] || this.voiceId;
  },
  
  get statusClass() {
    if (!this.enabled) return 'status-disabled';
    if (this.connected) return 'status-connected';
    return 'status-disconnected';
  },
  
  get statusText() {
    if (!this.enabled) return 'Disabled';
    if (this.connected) return `Connected (${this.latency}ms)`;
    return 'Disconnected';
  }
};

const store = createStore("voiceChatModel", model);

// Initialize on Alpine init
document.addEventListener('alpine:init', () => {
  console.log("[VoiceChatModelStore] Alpine init - creating store");
  store.init();
});

export { store };
