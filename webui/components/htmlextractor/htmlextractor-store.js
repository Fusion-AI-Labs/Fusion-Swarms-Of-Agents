import { createStore } from "/js/AlpineStore.js";

const model = {
  _initialized: false,
  
  // Store state for HTML Extractor
  config: {
    name: "fusion_html_extractor",
    display_name: "Fusion Swarms HTML Extractor",
    default_model: "qwen3-coder:latest",
    fallback_model: "glm-4.7-flash:latest",
    context_window: 128000,
    recommended_max_tokens: 8192,
    recommended_temp: 0.0,
  },

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.loadConfig();
  },

  async loadConfig() {
    try {
      const response = await fetch('/api/extract/html', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ html: '', mode: 'clean' })
      });
      const data = await response.json();
      if (data.success && data.config) {
        this.config = data.config;
      }
    } catch (e) {
      console.error('[HTML Extractor] Failed to load config:', e);
    }
  },

  getConfig() {
    return this.config;
  },

  isAvailable() {
    return this.config && this.config.name === "fusion_html_extractor";
  }
};

export const store = createStore("htmlExtractor", model);
