import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  servers: [],
  tools: [],
  activeTab: "servers",
  selectedServer: null,
  loading: true,
  error: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 15000);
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
        this._fetch("/api/mcp/servers"),
        this._fetch("/api/mcp/tools"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.servers = data.servers || [];
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.tools = data.tools || [];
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

  selectServer(server) {
    this.selectedServer = server;
  },

  async pingServer(serverName) {
    try {
      const res = await fetchApi("/api/mcp/ping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ server: serverName }),
      });
      if (!res || !res.ok) throw new Error("Ping failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async addServer(config) {
    try {
      const res = await fetchApi("/api/mcp/servers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Add server failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async removeServer(serverName) {
    try {
      const res = await fetchApi("/api/mcp/servers/" + encodeURIComponent(serverName), {
        method: "DELETE",
      });
      if (!res || !res.ok) throw new Error("Remove server failed");
      if (this.selectedServer && this.selectedServer.name === serverName) {
        this.selectedServer = null;
      }
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveGlobalConfig(config) {
    try {
      const res = await fetchApi("/api/mcp/config", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Save config failed");
    } catch (e) {
      this.error = e.message;
    }
  },

  get connectedCount() {
    return this.servers.filter(s => s.status === "connected" || s.status === "online").length;
  },

  get totalCount() {
    return this.servers.length;
  },
};

export const store = createStore("mcpStore", model);
