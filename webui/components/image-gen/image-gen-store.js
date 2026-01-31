import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  images: [],
  activeTab: "generate",
  prompt: "",
  negativePrompt: "",
  model: "dall-e-3",
  size: "1024x1024",
  steps: 30,
  guidance: 7.5,
  generating: false,
  loading: false,
  error: null,

  // Settings defaults
  defaults: {
    model: "dall-e-3",
    size: "1024x1024",
    steps: 30,
    guidance: 7.5,
    outputDir: "./generated_images",
    autoSave: true,
    nsfwFilter: true,
  },

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 30000);
  },

  destroy() {
    if (this._refreshTimer) {
      clearInterval(this._refreshTimer);
      this._refreshTimer = null;
    }
    this._initialized = false;
  },

  async refresh() {
    this.loading = true;
    this.error = null;

    try {
      const res = await this._fetch("/api/image-gen/gallery");
      const data = res;
      this.images = Array.isArray(data) ? data : data.images || [];
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url);
    if (!res || !res.ok) throw new Error(`${url} failed`);
    return res.json();
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  async generate() {
    if (!this.prompt.trim()) return;
    this.generating = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/image-gen/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt: this.prompt,
          negative_prompt: this.negativePrompt,
          model: this.model,
          size: this.size,
          steps: this.steps,
          guidance: this.guidance,
        }),
      });
      if (!res || !res.ok) throw new Error("Image generation failed");
      const data = await res.json();
      if (data) {
        this.images.unshift(data);
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.generating = false;
    }
  },

  async deleteImage(imageId) {
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi(`/api/image-gen/gallery/${imageId}`, {
        method: "DELETE",
      });
      if (!res || !res.ok) throw new Error("Delete failed");
      this.images = this.images.filter(img => (img.id || img.name) !== imageId);
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async saveSettings(settings) {
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/image-gen/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      if (!res || !res.ok) throw new Error("Settings save failed");
      this.defaults = { ...this.defaults, ...settings };
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  get imageCount() {
    return this.images.length;
  },

  get availableModels() {
    return ["dall-e-3", "stable-diffusion", "midjourney"];
  },
};

export const store = createStore("imageGenStore", model);
