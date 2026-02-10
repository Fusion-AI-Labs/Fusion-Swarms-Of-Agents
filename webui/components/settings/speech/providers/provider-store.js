/**
 * Speech Provider Store — shared state for all 29 provider frontends.
 * Fetches from /api/speech/providers/* endpoints.
 * Uses plain fetch (speech routes don't require CSRF).
 */
import { createStore } from "/js/AlpineStore.js";

const API_BASE = "/api/speech/providers";

// Safe fetch — uses fetchApi if available, falls back to plain fetch
function safeFetch(url, opts) {
  const fn = globalThis.fetchApi || fetch;
  return fn(url, opts);
}

const model = {
  providers: { tts: {}, stt: {} },
  health: {},       // provider_id → { ok, message, latency_ms }
  loading: {},      // provider_id → bool
  testAudio: null,  // current Audio element for test playback
  testPlaying: "",  // provider_id currently playing

  async init() {
    console.log("%c[ProviderStore] Initializing...", "color: #0af");
    await this.fetchProviders();
  },

  async fetchProviders() {
    try {
      const resp = await safeFetch(`${API_BASE}`, { method: "GET" });
      const data = await resp.json();
      this.providers = data;
      console.log(`[ProviderStore] Loaded TTS: ${Object.keys(data.tts || {}).length}, STT: ${Object.keys(data.stt || {}).length}`);
    } catch (e) {
      console.error("[ProviderStore] Failed to fetch providers:", e);
    }
  },

  async checkHealth(providerId) {
    this.loading[providerId] = true;
    console.log(`[ProviderStore] Health check: ${providerId}...`);
    try {
      const resp = await safeFetch(`${API_BASE}/${providerId}/health`, { method: "GET" });
      const data = await resp.json();
      this.health[providerId] = data;
      console.log(`[ProviderStore] Health ${providerId}:`, data);
      return data;
    } catch (e) {
      this.health[providerId] = { ok: false, message: e.message };
      console.error(`[ProviderStore] Health ${providerId} FAILED:`, e);
      return this.health[providerId];
    } finally {
      this.loading[providerId] = false;
    }
  },

  async testTTS(providerId, text, voice = "default") {
    this.testPlaying = providerId;
    console.log(`%c[ProviderStore] Testing TTS: ${providerId}, voice=${voice}, text="${text.substring(0, 40)}..."`, "color: #f80; font-weight: bold");
    try {
      const resp = await safeFetch(`${API_BASE}/${providerId}/synthesize/json`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, voice, format: "wav" }),
      });
      const data = await resp.json();
      console.log(`[ProviderStore] TTS ${providerId} response:`, {
        success: data.success,
        size: data.size_bytes,
        latency: data.latency_ms,
        format: data.format,
      });

      if (data.success && data.audio) {
        await this.playTestAudio(data.audio);
        console.log(`%c[ProviderStore] TTS ${providerId} PLAYED SUCCESSFULLY`, "color: #0f0; font-weight: bold");
      } else {
        console.error(`[ProviderStore] TTS ${providerId} no audio:`, data.error);
        throw new Error(data.error || "No audio returned");
      }
    } catch (e) {
      console.error(`[ProviderStore] TTS ${providerId} FAILED:`, e);
      throw e;
    } finally {
      this.testPlaying = "";
    }
  },

  async testSTT(providerId, audioBase64, format = "wav") {
    console.log(`%c[ProviderStore] Testing STT: ${providerId}`, "color: #08f; font-weight: bold");
    try {
      const resp = await safeFetch(`${API_BASE}/${providerId}/transcribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio: audioBase64, format }),
      });
      const data = await resp.json();
      console.log(`[ProviderStore] STT ${providerId} result:`, data);
      return data;
    } catch (e) {
      console.error(`[ProviderStore] STT ${providerId} FAILED:`, e);
      throw e;
    }
  },

  async getVoices(providerId) {
    try {
      const resp = await safeFetch(`${API_BASE}/${providerId}/voices`, { method: "GET" });
      return await resp.json();
    } catch (e) {
      console.warn(`[ProviderStore] Voices ${providerId}:`, e.message);
      return [];
    }
  },

  // Streaming STT support for Personaplex and other real-time providers
  streamingControllers: {}, // provider_id -> AbortController

  async startStreamingSTT(providerId, language = "en", options = {}) {
    console.log(`%c[ProviderStore] Starting streaming STT: ${providerId}`, "color: #f0f; font-weight: bold");
    
    // Stop any existing stream
    this.stopStreamingSTT(providerId);
    
    const controller = new AbortController();
    this.streamingControllers[providerId] = controller;
    
    try {
      // Send stream initiation request
      const resp = await safeFetch(`${API_BASE}/${providerId}/transcribe/stream/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ language, ...options }),
        signal: controller.signal,
      });
      
      const data = await resp.json();
      console.log(`[ProviderStore] Streaming STT ${providerId} started:`, data);
      return data;
    } catch (e) {
      if (e.name !== 'AbortError') {
        console.error(`[ProviderStore] Streaming STT ${providerId} start FAILED:`, e);
      }
      throw e;
    }
  },

  async sendStreamingAudio(providerId, audioChunk, isFinal = false) {
    try {
      const resp = await safeFetch(`${API_BASE}/${providerId}/transcribe/stream/chunk`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio: audioChunk, is_final: isFinal }),
      });
      return await resp.json();
    } catch (e) {
      console.error(`[ProviderStore] Streaming audio ${providerId} FAILED:`, e);
      throw e;
    }
  },

  stopStreamingSTT(providerId) {
    console.log(`[ProviderStore] Stopping streaming STT: ${providerId}`);
    
    if (this.streamingControllers[providerId]) {
      this.streamingControllers[providerId].abort();
      delete this.streamingControllers[providerId];
    }
    
    // Notify backend to stop
    safeFetch(`${API_BASE}/${providerId}/transcribe/stream/stop`, {
      method: "POST",
    }).catch(() => {}); // Ignore errors
  },

  playTestAudio(base64Audio) {
    return new Promise((resolve, reject) => {
      if (this.testAudio) {
        this.testAudio.pause();
        this.testAudio = null;
      }
      const binaryString = atob(base64Audio);
      const bytes = new Uint8Array(binaryString.length);
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
      }
      const blob = new Blob([bytes], { type: 'audio/wav' });
      const url = URL.createObjectURL(blob);

      const audio = new Audio(url);
      audio.onended = () => { this.testAudio = null; URL.revokeObjectURL(url); resolve(); };
      audio.onerror = (e) => { this.testAudio = null; URL.revokeObjectURL(url); reject(e); };
      this.testAudio = audio;
      audio.play().catch((e) => { URL.revokeObjectURL(url); reject(e); });
    });
  },

  stopTestAudio() {
    if (this.testAudio) {
      this.testAudio.pause();
      this.testAudio = null;
      this.testPlaying = "";
    }
  },

  isHealthy(id) { return this.health[id]?.ok === true; },
  healthMsg(id) { return this.health[id]?.message || "Not checked"; },
  healthLatency(id) { return this.health[id]?.latency_ms || 0; },
};

export const store = createStore("speechProviders", model);

document.addEventListener("alpine:init", () => {
  console.log("[ProviderStore] Alpine init");
  store.init();
});
