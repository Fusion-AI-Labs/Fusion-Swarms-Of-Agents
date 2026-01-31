import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const providersStoreModel = {
  _initialized: false,
  _refreshTimer: null,

  // State
  providers: [],
  models: [],
  health: [],
  failover: { chains: [], auto_failover: true },
  routerConfig: { preference: "auto", rules: [] },
  activeTab: "providers",
  selectedProvider: null,
  loading: true,
  error: null,

  // Lifecycle
  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 15000);
  },

  destroy() {
    if (this._refreshTimer) clearInterval(this._refreshTimer);
    this._refreshTimer = null;
    this._initialized = false;
  },

  async refresh() {
    try {
      const results = await Promise.allSettled([
        this._fetch("/api/providers/status"),
        this._fetch("/api/providers/list"),
        this._fetch("/api/providers/health"),
        this._fetch("/api/providers/failover"),
        this._fetch("/api/providers/router"),
        this._fetch("/metrics_dashboard"),
      ]);

      if (results[0].status === "fulfilled") this.providers = results[0].value.providers || [];
      if (results[1].status === "fulfilled" && !this.providers.length) this.providers = results[1].value.providers || [];
      if (results[2].status === "fulfilled") this.health = results[2].value.checks || [];
      if (results[3].status === "fulfilled") this.failover = results[3].value;
      if (results[4].status === "fulfilled") this.routerConfig = results[4].value;
      if (results[5].status === "fulfilled") this.models = results[5].value.models || [];

      this.loading = false;
      this.error = null;
    } catch (e) {
      this.error = e.message;
      this.loading = false;
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url, { method: "GET", headers: { "Content-Type": "application/json" } });
    if (!res || !res.ok) throw new Error(`HTTP ${res?.status || 'unknown'}`);
    return await res.json();
  },

  async testProvider(name) {
    try {
      const res = await fetchApi(`/api/providers/${encodeURIComponent(name)}/test`, { method: "POST" });
      if (!res || !res.ok) return { status: "error", error: `HTTP ${res?.status || 'unknown'}` };
      return await res.json();
    } catch (e) {
      return { status: "error", error: e.message };
    }
  },

  // Actions
  setTab(tab) { this.activeTab = tab; },
  selectProvider(name) { this.selectedProvider = name; },

  // Computed
  get connectedProviders() {
    return this.providers.filter(p => p.status === "connected" || p.status === "ok").length;
  },

  get tierGroups() {
    const groups = {};
    for (const p of this.providers) {
      const tier = p.tier || "unknown";
      if (!groups[tier]) groups[tier] = [];
      groups[tier].push(p);
    }
    return groups;
  },

  getTierLabel(tier) {
    const labels = {
      major: "Major Cloud", challenger: "Challenger", speed: "Speed/Infra",
      aggregator: "Aggregator", regional: "Regional", local: "Local",
    };
    return labels[tier] || tier;
  },

  getStatusIcon(status) {
    if (status === "connected" || status === "ok") return "check_circle";
    if (status === "error") return "error";
    return "help";
  },

  getStatusClass(status) {
    if (status === "connected" || status === "ok") return "provider-status-ok";
    if (status === "error") return "provider-status-error";
    return "provider-status-unknown";
  },
};

const store = createStore("providersStore", providersStoreModel);
export { store };
