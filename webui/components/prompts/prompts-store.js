import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  templates: [],
  activeTab: "registry",
  selectedTemplate: null,
  loading: false,
  error: null,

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
      const res = await fetchApi("/api/prompts");
      if (res && res.ok) {
        const data = await res.json();
        this.templates = Array.isArray(data) ? data : (data.templates || []);
      }
    } catch (e) {
      // Graceful failure -- keep existing templates
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  selectTemplate(template) {
    this.selectedTemplate = template ? { ...template } : null;
    if (template) {
      this.activeTab = "editor";
    }
  },

  get templateCount() {
    return this.templates.length;
  },
};

export const store = createStore("promptsStore", model);
