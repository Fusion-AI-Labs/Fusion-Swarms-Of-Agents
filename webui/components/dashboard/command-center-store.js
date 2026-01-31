import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // Widget data
  health: { status: "unknown", uptime: 0, version: "" },
  activeAgents: 0,
  providers: [],
  channels: [],
  voiceStatus: { wake_word: {}, stt: {}, tts: {} },
  recentActivity: [],
  budget: { daily_spent: 0, daily_limit: 0, monthly_spent: 0, monthly_limit: 0 },
  activeWorkflows: 0,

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
        this._fetch("/health"),
        this._fetch("/api/subagents"),
        this._fetch("/api/providers/status"),
        this._fetch("/api/gateway/channels"),
        this._fetch("/api/voice/status"),
        this._fetch("/api/tiers/budget"),
      ]);

      if (results[0].status === "fulfilled") this.health = results[0].value;
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.activeAgents = Array.isArray(data) ? data.length : (data.count || 0);
      }
      if (results[2].status === "fulfilled") {
        const data = results[2].value;
        this.providers = data.providers || [];
      }
      if (results[3].status === "fulfilled") {
        const data = results[3].value;
        this.channels = data.channels || [];
      }
      if (results[4].status === "fulfilled") this.voiceStatus = results[4].value;
      if (results[5].status === "fulfilled") this.budget = results[5].value;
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

  get budgetPercent() {
    if (!this.budget.daily_limit) return 0;
    return Math.min(100, Math.round((this.budget.daily_spent / this.budget.daily_limit) * 100));
  },

  get budgetLevel() {
    const pct = this.budgetPercent;
    if (pct < 60) return "ok";
    if (pct < 85) return "warn";
    return "danger";
  },

  get healthStatus() {
    if (!this.health || this.health.status === "unknown") return "offline";
    return this.health.status === "ok" ? "online" : "error";
  },

  get onlineProviderCount() {
    return this.providers.filter(p => p.status === "active" || p.status === "online").length;
  },

  get onlineChannelCount() {
    return this.channels.filter(c => c.connected || c.enabled).length;
  },
};

export const store = createStore("commandCenter", model);
