import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,
  _browserTimer: null,

  // State
  tools: [],
  browserState: { url: "", screenshot: null, tabs: [], console: [] },
  fileWatcher: { paths: [], recentEvents: [] },
  gitCheckpoints: { branch: "", checkpoints: [], diff: "" },
  activeTab: "browser",

  loading: true,
  error: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._browserTimer = setInterval(() => this._refreshBrowser(), 10000);
    this._refreshTimer = setInterval(() => this._refreshRest(), 30000);
  },

  destroy() {
    if (this._refreshTimer) {
      clearInterval(this._refreshTimer);
      this._refreshTimer = null;
    }
    if (this._browserTimer) {
      clearInterval(this._browserTimer);
      this._browserTimer = null;
    }
    this._initialized = false;
  },

  async refresh() {
    this.loading = true;
    this.error = null;
    try {
      await Promise.all([this._refreshBrowser(), this._refreshRest()]);
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _refreshBrowser() {
    try {
      const res = await this._fetch("/api/browser/state");
      this.browserState = res || this.browserState;
    } catch (_) { /* browser may not be active */ }
  },

  async _refreshRest() {
    try {
      const results = await Promise.allSettled([
        this._fetch("/api/tools/list"),
        this._fetch("/api/tools/file-watcher"),
        this._fetch("/api/tools/git/checkpoints"),
      ]);

      if (results[0].status === "fulfilled") {
        this.tools = Array.isArray(results[0].value) ? results[0].value : (results[0].value.tools || []);
      }
      if (results[1].status === "fulfilled") {
        this.fileWatcher = results[1].value || this.fileWatcher;
      }
      if (results[2].status === "fulfilled") {
        this.gitCheckpoints = results[2].value || this.gitCheckpoints;
      }
    } catch (e) {
      this.error = e.message;
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url);
    if (!res || !res.ok) throw new Error(`${url} failed`);
    return res.json();
  },

  // Actions
  setTab(tab) {
    this.activeTab = tab;
  },

  async executeTool(name, params) {
    try {
      const res = await fetchApi("/api/tools/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, params }),
      });
      if (!res || !res.ok) throw new Error("Tool execution failed");
      return await res.json();
    } catch (e) {
      this.error = `Tool execution error: ${e.message}`;
      return { error: e.message };
    }
  },

  async navigateTo(url) {
    try {
      await fetchApi("/api/browser/navigate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      await this._refreshBrowser();
    } catch (e) {
      this.error = `Navigation error: ${e.message}`;
    }
  },

  async refreshBrowser() {
    try {
      await fetchApi("/api/browser/refresh", { method: "POST" });
      await this._refreshBrowser();
    } catch (e) {
      this.error = `Browser refresh error: ${e.message}`;
    }
  },

  async selectTab(tabId) {
    try {
      await fetchApi("/api/browser/tab", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tabId }),
      });
      await this._refreshBrowser();
    } catch (e) {
      this.error = `Tab switch error: ${e.message}`;
    }
  },

  async toggleFileWatcher(path) {
    try {
      await fetchApi("/api/tools/file-watcher/toggle", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path }),
      });
      await this._refreshRest();
    } catch (e) {
      this.error = `File watcher error: ${e.message}`;
    }
  },

  // Computed
  get toolCount() {
    return this.tools.length;
  },

  get browserActive() {
    return !!(this.browserState.url || (this.browserState.tabs && this.browserState.tabs.length > 0));
  },
};

export const store = createStore("toolsStore", model);
