import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  components: [],
  themes: [],
  activeTab: "preview",
  selectedComponent: null,
  previewHtml: "",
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
      const results = await Promise.allSettled([
        this._fetch("/api/ui-gen/components"),
        this._fetch("/api/ui-gen/themes"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.components = Array.isArray(data) ? data : data.components || [];
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.themes = Array.isArray(data) ? data : data.themes || [];
      }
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

  selectComponent(component) {
    this.selectedComponent = component;
    this.previewHtml = component?.html || "";
  },

  async generatePreview() {
    if (!this.selectedComponent) return;
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/ui-gen/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ component: this.selectedComponent.id || this.selectedComponent.name }),
      });
      if (!res || !res.ok) throw new Error("Preview generation failed");
      const data = await res.json();
      this.previewHtml = data.html || "";
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async exportFigma(format, scale, includeTokens) {
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/ui-gen/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format, scale, includeTokens }),
      });
      if (!res || !res.ok) throw new Error("Export failed");
      return await res.json();
    } catch (e) {
      this.error = e.message;
      return null;
    } finally {
      this.loading = false;
    }
  },

  async saveTheme(theme) {
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/ui-gen/themes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(theme),
      });
      if (!res || !res.ok) throw new Error("Theme save failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  get componentCount() {
    return this.components.length;
  },

  get themeCount() {
    return this.themes.length;
  },
};

export const store = createStore("uiGenStore", model);
