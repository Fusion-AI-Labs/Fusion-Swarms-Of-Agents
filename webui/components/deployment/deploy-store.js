import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  deployments: [],
  environments: [],
  deployLogs: [],
  activeTab: "overview",
  selectedDeployment: null,
  loading: true,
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
        this._fetch("/api/deploy/status"),
        this._fetch("/api/deploy/environments"),
        this._fetch("/api/deploy/logs"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.deployments = data.deployments || [];
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.environments = data.environments || [];
      }
      if (results[2].status === "fulfilled") {
        const data = results[2].value;
        this.deployLogs = data.logs || [];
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

  selectDeployment(dep) {
    this.selectedDeployment = dep;
  },

  async deploy(name, environment) {
    try {
      const res = await fetchApi("/api/deploy/trigger", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, environment }),
      });
      if (!res || !res.ok) throw new Error("Deploy failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async rollback(deploymentId) {
    try {
      const res = await fetchApi("/api/deploy/rollback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ deploymentId }),
      });
      if (!res || !res.ok) throw new Error("Rollback failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  get activeCount() {
    return this.deployments.filter(d => d.status === "running" || d.status === "active").length;
  },
};

export const store = createStore("deployStore", model);
