import { createStore } from "/js/AlpineStore.js";

const API = globalThis.fetchApi || globalThis.fetch;

const stitchStoreModel = {
  _initialized: false,
  _refreshTimer: null,

  // State
  activeTab: "overview",
  loading: true,
  error: null,

  // Data
  status: {},
  config: {},
  screens: {},
  screensCount: 0,
  queueFiles: [],
  queueCount: 0,
  designSystem: "",
  designSystemExists: false,
  sitemap: "",
  sitemapExists: false,
  log: "",
  logExists: false,
  baton: "",
  batonExists: false,

  // Generate form
  generateForm: {
    page_name: "",
    prompt: "",
    device: "DESKTOP",
  },
  generating: false,
  generateResult: null,

  // Editor state
  editingDesign: false,
  editingSitemap: false,
  editingBaton: false,
  editDesignDraft: "",
  editSitemapDraft: "",
  editBatonDraft: "",

  // Lifecycle
  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 20000);
  },

  destroy() {
    if (this._refreshTimer) clearInterval(this._refreshTimer);
    this._refreshTimer = null;
    this._initialized = false;
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  // Data loading
  async refresh() {
    try {
      const results = await Promise.allSettled([
        this._fetch("/api/stitch/status"),
        this._fetch("/api/stitch/config"),
        this._fetch("/api/stitch/screens"),
        this._fetch("/api/stitch/queue"),
        this._fetch("/api/stitch/log?tail=50"),
        this._fetch("/api/stitch/baton"),
      ]);

      if (results[0].status === "fulfilled") this.status = results[0].value;
      if (results[1].status === "fulfilled") this.config = results[1].value.config || {};
      if (results[2].status === "fulfilled") {
        this.screens = results[2].value.screens || {};
        this.screensCount = results[2].value.count || 0;
      }
      if (results[3].status === "fulfilled") {
        this.queueFiles = results[3].value.files || [];
        this.queueCount = results[3].value.count || 0;
      }
      if (results[4].status === "fulfilled") {
        this.log = results[4].value.content || "";
        this.logExists = results[4].value.exists || false;
      }
      if (results[5].status === "fulfilled") {
        this.baton = results[5].value.content || "";
        this.batonExists = results[5].value.exists || false;
      }

      this.loading = false;
      this.error = null;
    } catch (e) {
      this.error = e.message || "Failed to fetch Stitch data";
      this.loading = false;
    }
  },

  async _fetch(url) {
    const fn = globalThis.fetchApi || globalThis.fetch;
    const res = await fn(url);
    if (!res.ok) throw new Error(`${url}: ${res.status}`);
    return res.json();
  },

  // Design system
  async loadDesignSystem() {
    try {
      const data = await this._fetch("/api/stitch/design-system");
      this.designSystem = data.content || "";
      this.designSystemExists = data.exists || false;
      this.editDesignDraft = this.designSystem;
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveDesignSystem() {
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn("/api/stitch/design-system", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: this.editDesignDraft }),
      });
      this.designSystem = this.editDesignDraft;
      this.editingDesign = false;
    } catch (e) {
      this.error = e.message;
    }
  },

  // Sitemap
  async loadSitemap() {
    try {
      const data = await this._fetch("/api/stitch/sitemap");
      this.sitemap = data.content || "";
      this.sitemapExists = data.exists || false;
      this.editSitemapDraft = this.sitemap;
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveSitemap() {
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn("/api/stitch/sitemap", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: this.editSitemapDraft }),
      });
      this.sitemap = this.editSitemapDraft;
      this.editingSitemap = false;
    } catch (e) {
      this.error = e.message;
    }
  },

  // Baton (next-prompt.md)
  async saveBaton() {
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn("/api/stitch/baton", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: this.editBatonDraft }),
      });
      this.baton = this.editBatonDraft;
      this.editingBaton = false;
    } catch (e) {
      this.error = e.message;
    }
  },

  // Generate screen
  async generate() {
    if (this.generating) return;
    const { page_name, prompt, device } = this.generateForm;
    if (!page_name || !prompt) {
      this.error = "Page name and prompt are required";
      return;
    }
    this.generating = true;
    this.generateResult = null;
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const res = await fn("/api/stitch/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ page_name, prompt, device }),
      });
      const data = await res.json();
      this.generateResult = data;
      if (res.ok) {
        this.generateForm.page_name = "";
        this.generateForm.prompt = "";
        await this.refresh();
      }
    } catch (e) {
      this.generateResult = { error: e.message };
    } finally {
      this.generating = false;
    }
  },

  // Delete screen
  async deleteScreen(pageName) {
    if (!confirm(`Delete screen "${pageName}" and its artifacts?`)) return;
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn(`/api/stitch/screens/${encodeURIComponent(pageName)}`, { method: "DELETE" });
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // Promote screen
  async promoteScreen(pageName, targetPath) {
    if (!targetPath) {
      this.error = "Target path is required";
      return;
    }
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const res = await fn("/api/stitch/promote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ page_name: pageName, target_path: targetPath }),
      });
      const data = await res.json();
      if (!res.ok) {
        this.error = data.error || "Promote failed";
      } else {
        await this.refresh();
      }
    } catch (e) {
      this.error = e.message;
    }
  },

  // Delete queue file
  async deleteQueueFile(filename) {
    if (!confirm(`Delete queue file "${filename}"?`)) return;
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn(`/api/stitch/queue/${encodeURIComponent(filename)}`, { method: "DELETE" });
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // Clear log
  async clearLog() {
    if (!confirm("Clear the Stitch generation log?")) return;
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      await fn("/api/stitch/log", { method: "DELETE" });
      this.log = "";
    } catch (e) {
      this.error = e.message;
    }
  },

  // Computed
  get mcpConnected() {
    return this.status?.mcp_connected || false;
  },
  get projectName() {
    return this.config?.projectName || this.config?.project_name || "Not Set";
  },
  get screensList() {
    return Object.entries(this.screens).map(([key, val]) => ({ key, ...val }));
  },
};

export const store = createStore("stitchStore", stitchStoreModel);
