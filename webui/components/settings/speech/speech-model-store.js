// Speech Model Store - Dedicated configuration for speech/TTS/STT
import { createStore } from "/js/AlpineStore.js";

const model = {
  // Speech Model Settings
  speech_model_provider: "moonshot",
  speech_model_name: "kimi-k2.5",
  
  // TTS Settings
  tts_enabled: true,
  tts_auto_play: true,  // Auto-play TTS after mic input
  tts_kokoro: true,     // Use Kokoro TTS (fast, high quality)
  
  // STT Settings  
  stt_enabled: true,
  stt_model: "tiny",    // Whisper model size (tiny = fastest)
  stt_language: "en",
  
  // Track if mic was used (for auto-TTS)
  mic_was_used: false,
  
  async loadSettings() {
    try {
      const response = await fetchApi("/settings_get", { method: "POST" });
      const data = await response.json();
      const settings = data?.settings || {};
      
      // Load speech-specific settings
      this.speech_model_provider = settings.speech_model_provider || "moonshot";
      this.speech_model_name = settings.speech_model_name || "kimi-k2.5";
      this.tts_enabled = settings.tts_enabled !== false;  // Default true
      this.tts_auto_play = settings.tts_auto_play !== false;  // Default true
      this.stt_enabled = settings.stt_enabled !== false;  // Default true
      
      console.log("[Speech Model] Settings loaded:", this.speech_model_name);
    } catch (error) {
      console.error("[Speech Model] Failed to load settings:", error);
    }
  },
  
  async saveSettings() {
    try {
      const response = await fetchApi("/settings_set", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          settings: {
            speech_model_provider: this.speech_model_provider,
            speech_model_name: this.speech_model_name,
            tts_enabled: this.tts_enabled,
            tts_auto_play: this.tts_auto_play,
            stt_enabled: this.stt_enabled,
            // Also update the main chat model to match speech model
            chat_model_provider: this.speech_model_provider,
            chat_model_name: this.speech_model_name
          }
        })
      });
      
      const data = await response.json();
      console.log("[Speech Model] Settings saved:", data);
      return data;
    } catch (error) {
      console.error("[Speech Model] Failed to save settings:", error);
      throw error;
    }
  },
  
  // Mark that mic was used (triggers auto-TTS)
  markMicUsed() {
    this.mic_was_used = true;
    // Bridge to customSpeech store so auto-TTS socket listener works
    const cs = window.Alpine?.store("customSpeech");
    if (cs) cs.mic_was_used = true;
    console.log("[Speech Model] Mic marked as used - will auto-play TTS");
  },

  // Clear mic used flag
  clearMicUsed() {
    this.mic_was_used = false;
    const cs = window.Alpine?.store("customSpeech");
    if (cs) cs.mic_was_used = false;
  },
  
  // Check if auto-TTS should play — speech toggle alone is enough
  shouldAutoPlay() {
    return this.tts_enabled && this.tts_auto_play;
  }
};

export const store = createStore("speechModel", model);

// Initialize
document.addEventListener("alpine:init", () => {
  console.log("[Speech Model] Store initialized");
  store.loadSettings();
});

document.addEventListener("settings-updated", () => {
  store.loadSettings();
});
